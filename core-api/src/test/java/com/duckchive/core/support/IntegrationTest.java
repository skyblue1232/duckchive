package com.duckchive.core.support;

import java.io.IOException;
import java.util.Map;
import java.util.UUID;

import io.zonky.test.db.postgres.embedded.EmbeddedPostgres;
import org.junit.jupiter.api.BeforeEach;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.context.annotation.Primary;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;

import com.duckchive.core.course.CourseCatalog;
import com.duckchive.core.course.CourseSource;

/**
 * 통합 테스트 공통: 진짜 PostgreSQL(임베디드, 테스트 JVM 당 1개) + 실제 HTTP 포트 + 가짜 AI 서버.
 * 시작할 때 시연용 시드(FastAPI 에서 뽑은 JSON)가 들어간다 — 시드 회원 비밀번호는 'duckduck'(레거시 PBKDF2).
 */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT, properties = {
		"duckchive.seed.enabled=true", "duckchive.auth.member-only=true", "logging.level.com.duckchive=WARN" })
@Import(IntegrationTest.FakeAgent.class)
public abstract class IntegrationTest {

	private static final EmbeddedPostgres PG;

	static {
		try {
			PG = EmbeddedPostgres.builder().setServerConfig("max_connections", "300").start();
		}
		catch (IOException e) {
			throw new IllegalStateException("embedded postgres", e);
		}
		Runtime.getRuntime().addShutdownHook(new Thread(() -> {
			try {
				PG.close();
			}
			catch (IOException ignored) {
			}
		}));
	}

	@DynamicPropertySource
	static void db(DynamicPropertyRegistry r) {
		r.add("spring.datasource.url", () -> PG.getJdbcUrl("postgres", "postgres"));
		r.add("spring.datasource.username", () -> "postgres");
		r.add("spring.datasource.password", () -> "postgres");
		r.add("spring.datasource.hikari.maximum-pool-size", () -> "30");
	}

	@TestConfiguration
	public static class FakeAgent {

		@Bean
		@Primary
		FakeCourseSource fakeCourseSource() {
			return new FakeCourseSource();
		}

	}

	@LocalServerPort
	protected int port;

	@Autowired
	protected FakeCourseSource agent;

	@Autowired
	protected CourseCatalog catalog;

	protected TestApi guest;

	@BeforeEach
	void resetAgent() {
		agent.failing.set(false);
		catalog.resetBreaker();
		guest = new TestApi("http://localhost:" + port, null);
	}

	protected String base() {
		return "http://localhost:" + port;
	}

	/** 새 회원 가입 → 그 회원으로 부르는 클라이언트. 아이디는 테스트끼리 겹치지 않게 무작위. */
	protected TestApi signup() {
		String suffix = UUID.randomUUID().toString().replace("-", "").substring(0, 8);
		TestApi.Res r = guest.post("/api/auth/signup", Map.of("username", "t_" + suffix, "password", "password123",
				"nickname", "덕" + suffix.substring(0, 6)));
		if (r.status() != 201) {
			throw new AssertionError("signup " + r.status() + " " + r.body());
		}
		return guest.as(r.json().path("token").asString());
	}

	protected String userId(TestApi api) {
		return api.get("/api/auth/me").json().path("user").path("id").asString();
	}

	protected TestApi login(String username) {
		TestApi.Res r = guest.post("/api/auth/login", Map.of("username", username, "password", "duckduck"));
		if (r.status() != 200) {
			throw new AssertionError("login " + r.status() + " " + r.body());
		}
		return guest.as(r.json().path("token").asString());
	}

}
