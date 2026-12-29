package com.duckchive.core.course;

import java.net.http.HttpClient;
import java.time.Duration;
import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import org.springframework.core.ParameterizedTypeReference;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

import com.duckchive.core.common.RequestIdFilter;
import com.duckchive.core.config.AppProperties;

/**
 * AI 서버 내부 API: {@code GET /internal/courses?ids=a,b,c} → {@code {"courses": [미니 박스…]}}.
 * <p>한 화면에 필요한 코스를 한 번에 묶어 부른다(글 20개 × 코스 N개를 따로 부르지 않음).
 * 내부 토큰과 요청 ID 를 헤더로 넘긴다.
 * <p>resilience-enabled=false 면 읽기 타임아웃을 걸지 않는다 — 장애 실험에서 '보호 장치 없는 호출'의 비교군.
 */
@Component
public class HttpCourseSource implements CourseSource {

	private final RestClient client;

	public HttpCourseSource(AppProperties props) {
		AppProperties.Agent a = props.agent();
		HttpClient http = HttpClient.newBuilder()
			.connectTimeout(Duration.ofMillis(a.resilienceEnabled() ? a.connectTimeoutMs() : 10_000))
			.build();
		JdkClientHttpRequestFactory factory = new JdkClientHttpRequestFactory(http);
		if (a.resilienceEnabled()) {
			factory.setReadTimeout(Duration.ofMillis(a.readTimeoutMs()));
		}
		this.client = RestClient.builder()
			.baseUrl(a.baseUrl())
			.requestFactory(factory)
			.defaultHeader("X-Internal-Token", a.internalToken())
			.build();
	}

	@Override
	public Map<String, Map<String, Object>> fetch(Collection<String> ids) {
		if (ids.isEmpty()) {
			return Map.of();
		}
		try {
			CoursesResponse res = client.get()
				.uri(u -> u.path("/internal/courses").queryParam("ids", String.join(",", ids)).build())
				.headers(h -> {
					String rid = RequestIdFilter.current();
					if (rid != null) {
						h.set(RequestIdFilter.HEADER, rid);
					}
				})
				.retrieve()
				.body(new ParameterizedTypeReference<>() {
				});
			Map<String, Map<String, Object>> out = new LinkedHashMap<>();
			if (res != null && res.courses() != null) {
				for (Map<String, Object> c : res.courses()) {
					out.put(String.valueOf(c.get("id")), c);
				}
			}
			return out;
		}
		catch (RestClientException e) {
			throw new CourseSourceException("agent api call failed", e);
		}
	}

	record CoursesResponse(List<Map<String, Object>> courses) {
	}

}
