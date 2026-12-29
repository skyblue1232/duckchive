package com.duckchive.core.course;

import java.time.Duration;
import java.util.ArrayList;
import java.util.Collection;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.function.Supplier;

import com.github.benmanes.caffeine.cache.Cache;
import com.github.benmanes.caffeine.cache.Caffeine;
import io.github.resilience4j.circuitbreaker.CallNotPermittedException;
import io.github.resilience4j.circuitbreaker.CircuitBreaker;
import io.github.resilience4j.circuitbreaker.CircuitBreakerConfig;
import io.github.resilience4j.circuitbreaker.CircuitBreakerRegistry;
import io.github.resilience4j.micrometer.tagged.TaggedCircuitBreakerMetrics;
import io.micrometer.core.instrument.Counter;
import io.micrometer.core.instrument.MeterRegistry;
import io.micrometer.core.instrument.binder.cache.CaffeineCacheMetrics;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import org.springframework.stereotype.Component;

import com.duckchive.core.common.ApiException;
import com.duckchive.core.config.AppProperties;
import com.duckchive.core.course.CourseSource.CourseSourceException;

/**
 * 코스 미니 박스 조회 — AI 서버 장애가 커뮤니티 장애로 번지지 않게 하는 경계.
 *
 * <pre>
 *  요청 ─▶ ① 캐시(Caffeine, TTL) ─ hit ─▶ 응답
 *              │ miss (모아서 한 번에)
 *              ▼
 *          ② 서킷브레이커 ─ OPEN ─┐  (실패율·느린 호출이 기준을 넘으면 잠깐 호출 자체를 멈춤)
 *              │ CLOSED            │
 *              ▼                   ▼
 *          ③ HTTP (연결 0.3s · 읽기 0.8s 타임아웃)   ④ 대체 응답: 오래된 캐시 → 없으면 '불러오지 못함' 자리표시
 * </pre>
 *
 * 읽기(목록·상세)는 ④ 로 버티고, 쓰기(코스 첨부·담기)는 확인이 안 되면 503 으로 거절한다(잘못된 데이터를 막는 쪽).
 */
@Component
public class CourseCatalog {

	private static final Logger log = LoggerFactory.getLogger(CourseCatalog.class);

	private final CourseSource source;
	private final boolean resilient;
	private final boolean cacheEnabled;
	private final Cache<String, Map<String, Object>> fresh;
	private final Cache<String, Map<String, Object>> stale;
	private final CircuitBreaker breaker;
	private final Counter hit;
	private final Counter miss;
	private final Counter fallback;
	private final Counter remoteCalls;

	public CourseCatalog(CourseSource source, AppProperties props, MeterRegistry meters) {
		AppProperties.Agent a = props.agent();
		this.source = source;
		this.resilient = a.resilienceEnabled();
		this.cacheEnabled = a.cacheEnabled();
		this.fresh = Caffeine.newBuilder()
			.expireAfterWrite(Duration.ofSeconds(Math.max(1, a.cacheTtlSeconds())))
			.maximumSize(10_000)
			.recordStats()
			.build();
		this.stale = Caffeine.newBuilder().expireAfterWrite(Duration.ofHours(24)).maximumSize(10_000).build();
		CaffeineCacheMetrics.monitor(meters, fresh, "course_mini");

		CircuitBreakerConfig cfg = CircuitBreakerConfig.custom()
			.slidingWindowType(CircuitBreakerConfig.SlidingWindowType.COUNT_BASED)
			.slidingWindowSize(20)
			.minimumNumberOfCalls(5)
			.failureRateThreshold(50)
			.slowCallDurationThreshold(Duration.ofMillis(Math.max(100, a.readTimeoutMs() / 2)))
			.slowCallRateThreshold(80)
			.waitDurationInOpenState(Duration.ofSeconds(5))
			.permittedNumberOfCallsInHalfOpenState(2)
			.automaticTransitionFromOpenToHalfOpenEnabled(true)
			.recordExceptions(CourseSourceException.class)
			.build();
		CircuitBreakerRegistry registry = CircuitBreakerRegistry.of(cfg);
		this.breaker = registry.circuitBreaker("agent_courses");
		this.breaker.getEventPublisher()
			.onStateTransition(e -> log.warn("agent_courses circuit {}", e.getStateTransition()));
		TaggedCircuitBreakerMetrics.ofCircuitBreakerRegistry(registry).bindTo(meters);

		this.hit = Counter.builder("duckchive.course.lookup").tag("result", "hit").register(meters);
		this.miss = Counter.builder("duckchive.course.lookup").tag("result", "miss").register(meters);
		this.fallback = Counter.builder("duckchive.course.lookup").tag("result", "fallback").register(meters);
		this.remoteCalls = Counter.builder("duckchive.course.remote.calls").register(meters);
	}

	/**
	 * 화면 표시용. 실패해도 예외를 던지지 않는다 — 오래된 캐시나 '불러오지 못함' 자리표시로 채운다.
	 * AI 서버에서 지워진 코스는 결과에서 빠진다(예전 JOIN 과 같은 동작).
	 */
	public Map<String, Map<String, Object>> minis(Collection<String> ids) {
		Map<String, Map<String, Object>> out = new HashMap<>();
		List<String> missing = new ArrayList<>();
		for (String id : new LinkedHashSet<>(ids)) {
			Map<String, Object> c = cacheEnabled ? fresh.getIfPresent(id) : null;
			if (c != null) {
				out.put(id, c);
				hit.increment();
			}
			else {
				missing.add(id);
			}
		}
		if (missing.isEmpty()) {
			return out;
		}
		miss.increment(missing.size());
		try {
			out.putAll(load(missing));
		}
		catch (CourseSourceException | CallNotPermittedException e) {
			fallback.increment(missing.size());
			for (String id : missing) {
				Map<String, Object> old = stale.getIfPresent(id);
				out.put(id, old != null ? old : placeholder(id));
			}
		}
		return out;
	}

	/** 쓰기 검증용. 하나라도 없으면 404, AI 서버를 확인할 수 없으면 503. */
	public void requireExisting(Collection<String> ids, String notFoundMessage) {
		if (ids.isEmpty()) {
			return;
		}
		Map<String, Map<String, Object>> found;
		try {
			List<String> missing = new ArrayList<>();
			found = new HashMap<>();
			for (String id : ids) {
				Map<String, Object> c = cacheEnabled ? fresh.getIfPresent(id) : null;
				if (c != null) {
					found.put(id, c);
				}
				else {
					missing.add(id);
				}
			}
			found.putAll(load(missing));
		}
		catch (CourseSourceException | CallNotPermittedException e) {
			throw ApiException.unavailable("코스 정보를 확인하지 못했어요. 잠시 후 다시 시도해 주세요.");
		}
		if (!found.keySet().containsAll(ids)) {
			throw ApiException.notFound(notFoundMessage);
		}
	}

	public CircuitBreaker.State circuitState() {
		return breaker.getState();
	}

	/** 테스트·운영 도구용: 캐시 비우기. */
	public void evictAll() {
		fresh.invalidateAll();
		stale.invalidateAll();
	}

	public void resetBreaker() {
		breaker.reset();
	}

	private Map<String, Map<String, Object>> load(List<String> ids) {
		if (ids.isEmpty()) {
			return Map.of();
		}
		Supplier<Map<String, Map<String, Object>>> call = () -> {
			remoteCalls.increment();
			return source.fetch(ids);
		};
		Map<String, Map<String, Object>> got = resilient ? breaker.executeSupplier(call) : call.get();
		for (Map.Entry<String, Map<String, Object>> e : got.entrySet()) {
			Map<String, Object> copy = java.util.Collections.unmodifiableMap(new LinkedHashMap<>(e.getValue()));  // 값에 null 이 있을 수 있어 Map.copyOf 는 못 씀
			if (cacheEnabled) {
				fresh.put(e.getKey(), copy);
			}
			stale.put(e.getKey(), copy);
		}
		return got;
	}

	private static Map<String, Object> placeholder(String id) {
		Map<String, Object> p = new LinkedHashMap<>();
		p.put("id", id);
		p.put("title", "코스 정보를 잠시 불러오지 못했어요");
		p.put("category", null);
		p.put("category_label", "");
		p.put("subcategory", null);
		p.put("subcategory_label", "");
		p.put("duration_label", "");
		p.put("artist", "");
		p.put("mission_count", 0);
		p.put("places", List.of());
		p.put("place_count", 0);
		p.put("total_min", 0);
		p.put("creator", "");
		p.put("sample", false);
		p.put("unavailable", true);
		return p;
	}

}
