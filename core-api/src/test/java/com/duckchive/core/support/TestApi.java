package com.duckchive.core.support;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.Map;

import tools.jackson.databind.JsonNode;
import tools.jackson.databind.ObjectMapper;
import tools.jackson.databind.json.JsonMapper;

/** 진짜 HTTP 로 서버를 부르는 작은 클라이언트 (프론트가 부르는 것과 같은 경로·JSON). */
public class TestApi {

	public static final ObjectMapper JSON = JsonMapper.builder().build();
	private static final HttpClient HTTP = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(5)).build();

	private final String base;
	private final String token;

	public TestApi(String base, String token) {
		this.base = base;
		this.token = token;
	}

	public TestApi as(String token) {
		return new TestApi(base, token);
	}

	public String token() {
		return token;
	}

	public record Res(int status, JsonNode body) {

		public JsonNode json() {
			return body;
		}

		public String detail() {
			return body == null ? null : body.path("detail").asString(null);
		}

	}

	public Res get(String path) {
		return send("GET", path, null);
	}

	public Res post(String path, Object body) {
		return send("POST", path, body == null ? Map.of() : body);
	}

	public Res patch(String path, Object body) {
		return send("PATCH", path, body);
	}

	public Res delete(String path) {
		return send("DELETE", path, null);
	}

	public Res send(String method, String path, Object body) {
		try {
			HttpRequest.Builder b = HttpRequest.newBuilder(URI.create(base + path)).timeout(Duration.ofSeconds(30));
			b.header("Content-Type", "application/json");
			if (token != null) {
				b.header("Authorization", "Bearer " + token);
			}
			HttpRequest.BodyPublisher pub = body == null ? HttpRequest.BodyPublishers.noBody()
					: HttpRequest.BodyPublishers.ofString(JSON.writeValueAsString(body), StandardCharsets.UTF_8);
			HttpResponse<String> r = HTTP.send(b.method(method, pub).build(), HttpResponse.BodyHandlers.ofString());
			JsonNode node = r.body() == null || r.body().isBlank() ? null : JSON.readTree(r.body());
			return new Res(r.statusCode(), node);
		}
		catch (java.io.IOException e) {
			throw new RuntimeException(e);
		}
		catch (InterruptedException e) {
			Thread.currentThread().interrupt();
			throw new RuntimeException(e);
		}
	}

}
