package com.duckchive.core.config;

import java.util.List;

import org.springframework.boot.context.properties.ConfigurationProperties;

/** application.yml 의 duckchive.* (모든 값은 환경변수로 덮어쓴다). */
@ConfigurationProperties("duckchive")
public record AppProperties(Auth auth, Agent agent, Seed seed, List<String> corsOrigins) {

	/**
	 * @param secretKey  JWT HS256 서명 키. AI 서버와 같은 값, 32바이트 이상
	 * @param memberOnly true 면 커뮤니티 읽기도 회원만 (게스트는 게시판 이름·글 수만)
	 */
	public record Auth(String secretKey, int tokenTtlHours, boolean memberOnly) {
	}

	/**
	 * AI 서버(FastAPI) 내부 API 호출 설정.
	 * @param resilienceEnabled false 면 타임아웃·서킷브레이커 없이 호출 (장애 실험의 비교군)
	 */
	public record Agent(String baseUrl, String internalToken, int connectTimeoutMs, int readTimeoutMs,
			boolean resilienceEnabled, int cacheTtlSeconds, boolean cacheEnabled) {
	}

	public record Seed(boolean enabled, String location) {
	}

}
