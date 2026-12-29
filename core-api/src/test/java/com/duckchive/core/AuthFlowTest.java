package com.duckchive.core;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.Map;

import org.junit.jupiter.api.Test;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.jdbc.core.simple.JdbcClient;

import com.duckchive.core.support.IntegrationTest;
import com.duckchive.core.support.TestApi;

class AuthFlowTest extends IntegrationTest {

	@Autowired
	JdbcClient jdbc;

	@Test
	void signupLoginMeAndErrors() {
		TestApi.Res r = guest.post("/api/auth/signup", Map.of("username", "newduck1", "password", "password123", "nickname", "새덕후1"));
		assertThat(r.status()).isEqualTo(201);
		assertThat(r.body().toString()).doesNotContain("password");
		TestApi me = guest.as(r.json().path("token").asString());
		assertThat(me.get("/api/auth/me").json().path("user").path("nickname").asString()).isEqualTo("새덕후1");

		assertThat(guest.post("/api/auth/signup", Map.of("username", "newduck1", "password", "password123", "nickname", "x"))
			.status()).isEqualTo(409);
		assertThat(guest.post("/api/auth/signup", Map.of("username", "NO SPACE!", "password", "password123", "nickname", "y"))
			.status()).isEqualTo(400);
		TestApi.Res bad = guest.post("/api/auth/login", Map.of("username", "newduck1", "password", "wrongpass"));
		assertThat(bad.status()).isEqualTo(401);
		assertThat(bad.detail()).contains("아이디 또는 비밀번호");
		assertThat(guest.get("/api/auth/me").status()).isEqualTo(401);
		assertThat(guest.as("u-x.1.forged").get("/api/auth/me").status()).isEqualTo(401);
		assertThat(guest.post("/api/auth/login", Map.of("username", "newduck1", "password", "password123")).status())
			.isEqualTo(200);
	}

	@Test
	void validationErrorsAre422LikeFastApi() {
		TestApi.Res r = guest.post("/api/auth/signup", Map.of("username", "abc", "password", "short", "nickname", ""));
		assertThat(r.status()).isEqualTo(422);
	}

	/** FastAPI 에서 옮겨 온 회원(PBKDF2)은 비밀번호 그대로 로그인되고, 그 순간 BCrypt 로 바뀐다. */
	@Test
	void migratedUserLogsInWithOldPasswordAndHashIsUpgraded() {
		String before = jdbc.sql("SELECT password_hash FROM users WHERE username = 'hangang_sunset'").query(String.class).single();
		if (before.startsWith("{pbkdf2-legacy}")) {
			TestApi api = login("hangang_sunset");
			assertThat(userId(api)).isEqualTo("u-hangang");
			String after = jdbc.sql("SELECT password_hash FROM users WHERE username = 'hangang_sunset'").query(String.class).single();
			assertThat(after).startsWith("{bcrypt}");
		}
		// 바뀐 뒤에도 같은 비밀번호로 로그인된다
		assertThat(userId(login("hangang_sunset"))).isEqualTo("u-hangang");
	}

	@Test
	void profileUpdate() {
		TestApi a = signup();
		TestApi.Res r = a.patch("/api/auth/me", Map.of("bio", "  안녕  "));
		assertThat(r.json().path("user").path("bio").asString()).isEqualTo("안녕");
		assertThat(a.patch("/api/auth/me", Map.of("nickname", "토마덕")).status()).isEqualTo(409); // 시드 회원 닉네임
	}

}
