package com.duckchive.core.course;

import static org.assertj.core.api.Assertions.assertThat;

import java.io.IOException;
import java.io.OutputStream;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicLong;

import com.sun.net.httpserver.HttpServer;
import io.github.resilience4j.circuitbreaker.CircuitBreaker;
import io.micrometer.core.instrument.simple.SimpleMeterRegistry;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import com.duckchive.core.config.AppProperties;
import com.duckchive.core.support.TestApi;

/**
 * AI 서버가 '느려지는' 장애(가장 위험한 종류 — 연결은 되는데 응답이 안 옴)에서 코스 조회가 어떻게 버티는지.
 * 진짜 HTTP 서버(JDK HttpServer)를 띄워 응답을 일부러 늦춘다.
 *
 * <p>보호 장치(타임아웃 + 서킷브레이커 + 대체 응답)가 있으면 호출당 대기 시간이 타임아웃으로 묶이고,
 * 실패가 쌓이면 서킷이 열려 아예 기다리지 않는다. 없으면 요청마다 장애 시간만큼 붙잡힌다
 * — 톰캣 스레드가 이렇게 묶이면 커뮤니티 전체가 멈춘다.
 * 결과는 build/ops-results/resilience.json (docs/ops 차트).
 */
class CourseCatalogResilienceTest {

	static final int DELAY_MS = 2_000;
	static final Map<String, Object> RESULTS = new LinkedHashMap<>();

	HttpServer server;
	final AtomicLong delay = new AtomicLong(0);
	final AtomicInteger hits = new AtomicInteger();

	@BeforeEach
	void start() throws IOException {
		server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
		server.setExecutor(Executors.newCachedThreadPool());
		server.createContext("/internal/courses", ex -> {
			hits.incrementAndGet();
			try {
				Thread.sleep(delay.get());
			}
			catch (InterruptedException e) {
				Thread.currentThread().interrupt();
			}
			String q = ex.getRequestURI().getQuery();
			String ids = q == null ? "" : java.net.URLDecoder.decode(q.replace("ids=", ""), StandardCharsets.UTF_8);
			StringBuilder sb = new StringBuilder("{\"courses\":[");
			String[] parts = ids.split(",");
			for (int i = 0; i < parts.length; i++) {
				sb.append(i > 0 ? "," : "").append("{\"id\":\"").append(parts[i]).append("\",\"title\":\"t\"}");
			}
			byte[] body = sb.append("]}").toString().getBytes(StandardCharsets.UTF_8);
			ex.getResponseHeaders().add("Content-Type", "application/json");
			try {
				ex.sendResponseHeaders(200, body.length);
				try (OutputStream os = ex.getResponseBody()) {
					os.write(body);
				}
			}
			catch (IOException ignored) {
				// 클라이언트가 타임아웃으로 먼저 끊은 경우
			}
		});
		server.start();
	}

	@AfterEach
	void stop() {
		server.stop(0);
	}

	private CourseCatalog catalog(boolean resilient) {
		AppProperties props = new AppProperties(new AppProperties.Auth("x".repeat(40), 1, true),
				new AppProperties.Agent("http://127.0.0.1:" + server.getAddress().getPort(), "tok", 300, 800, resilient, 300,
						false),
				new AppProperties.Seed(false, ""), List.of());
		return new CourseCatalog(new HttpCourseSource(props), props, new SimpleMeterRegistry());
	}

	/** 장애 중 연속 요청 n번의 응답 시간(ms)과 그때 서킷 상태. */
	private List<Map<String, Object>> run(CourseCatalog c, int n) {
		return run(c, n, "course-" + System.nanoTime() + "-");
	}

	/** id 는 매번 새로 — 이전에 받아 둔 값(오래된 캐시)으로 대신 응답하는 경로와 섞이지 않게. */
	private List<Map<String, Object>> run(CourseCatalog c, int n, String prefix) {
		List<Map<String, Object>> out = new ArrayList<>();
		for (int i = 0; i < n; i++) {
			long t0 = System.nanoTime();
			Map<String, Map<String, Object>> got = c.minis(List.of(prefix + i));
			long ms = (System.nanoTime() - t0) / 1_000_000;
			Map<String, Object> row = new LinkedHashMap<>();
			row.put("i", i + 1);
			row.put("ms", ms);
			row.put("state", c.circuitState().name());
			row.put("fallback", Boolean.TRUE.equals(got.get(prefix + i).get("unavailable")));
			out.add(row);
		}
		return out;
	}

	@Test
	void withTimeoutAndCircuitBreakerSlowAgentDoesNotHoldRequests() throws Exception {
		CourseCatalog c = catalog(true);
		assertThat(run(c, 1).getFirst().get("fallback")).isEqualTo(false); // 정상일 때는 실제 값

		delay.set(DELAY_MS);
		int before = hits.get();
		List<Map<String, Object>> calls = run(c, 20);
		int reached = hits.get() - before;
		RESULTS.put("protected", Map.of("delay_ms", DELAY_MS, "calls", calls, "agent_hits", reached));

		assertThat(calls).allSatisfy(r -> assertThat((long) r.get("ms")).isLessThan(1_500));
		assertThat(calls).allSatisfy(r -> assertThat(r.get("fallback")).isEqualTo(true));
		assertThat(c.circuitState()).isEqualTo(CircuitBreaker.State.OPEN);
		// 서킷이 열린 뒤에는 AI 서버를 더 두드리지 않는다 (장애 난 서버에 부하를 더하지 않음)
		assertThat(reached).isLessThan(10);

		// 복구: AI 서버가 정상으로 돌아오면 OPEN → HALF_OPEN → CLOSED 로 저절로 돌아온다
		delay.set(0);
		long t0 = System.currentTimeMillis();
		List<Map<String, Object>> recovery = new ArrayList<>();
		while (c.circuitState() != CircuitBreaker.State.CLOSED && System.currentTimeMillis() - t0 < 15_000) {
			Thread.sleep(500);
			Map<String, Object> r = run(c, 1).getFirst();
			r.put("t_ms", System.currentTimeMillis() - t0);
			recovery.add(r);
		}
		RESULTS.put("recovery", recovery);
		assertThat(c.circuitState()).isEqualTo(CircuitBreaker.State.CLOSED);
		assertThat(c.minis(List.of("course-ok")).get("course-ok").get("unavailable")).isNull();
	}

	@Test
	void withoutProtectionEveryRequestWaitsForTheSlowAgent() {
		CourseCatalog c = catalog(false);
		delay.set(DELAY_MS);
		List<Map<String, Object>> calls = run(c, 5);
		RESULTS.put("unprotected", Map.of("delay_ms", DELAY_MS, "calls", calls));
		assertThat(calls).allSatisfy(r -> assertThat((long) r.get("ms")).isGreaterThanOrEqualTo(DELAY_MS - 50));
	}

	@AfterAll
	static void writeResults() throws Exception {
		Path out = Path.of("build", "ops-results", "resilience.json");
		Files.createDirectories(out.getParent());
		Files.writeString(out, TestApi.JSON.writerWithDefaultPrettyPrinter().writeValueAsString(RESULTS));
	}

}
