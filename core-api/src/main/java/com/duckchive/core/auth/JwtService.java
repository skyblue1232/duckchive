package com.duckchive.core.auth;

import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.Date;
import java.util.Optional;

import javax.crypto.SecretKey;

import io.jsonwebtoken.JwtException;
import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.security.Keys;

import org.springframework.stereotype.Component;

import com.duckchive.core.config.AppProperties;

/**
 * 로그인 토큰 (JWT HS256). AI 서버(FastAPI)도 같은 키로 서명만 검증한다 — 서버끼리 세션 저장소를 나누지 않는 무상태 방식.
 * <p>claims: sub=user_id, iss=duckchive, iat, exp
 */
@Component
public class JwtService {

	static final String ISSUER = "duckchive";

	private final SecretKey key;
	private final long ttlHours;

	public JwtService(AppProperties props) {
		byte[] secret = props.auth().secretKey().getBytes(StandardCharsets.UTF_8);
		if (secret.length < 32) {
			// 약한 키로 뜨는 것보다 시작을 막는 편이 안전하다
			throw new IllegalStateException("SECRET_KEY 는 32바이트 이상이어야 합니다");
		}
		this.key = Keys.hmacShaKeyFor(secret);
		this.ttlHours = props.auth().tokenTtlHours();
	}

	public String issue(String userId) {
		Instant now = Instant.now();
		return Jwts.builder()
			.subject(userId)
			.issuer(ISSUER)
			.issuedAt(Date.from(now))
			.expiration(Date.from(now.plus(ttlHours, ChronoUnit.HOURS)))
			.signWith(key, Jwts.SIG.HS256)
			.compact();
	}

	/** 서명·만료·발급자가 맞으면 user_id. */
	public Optional<String> verify(String token) {
		if (token == null || token.isBlank()) {
			return Optional.empty();
		}
		try {
			String sub = Jwts.parser()
				.verifyWith(key)
				.requireIssuer(ISSUER)
				.build()
				.parseSignedClaims(token)
				.getPayload()
				.getSubject();
			return Optional.ofNullable(sub);
		}
		catch (JwtException | IllegalArgumentException e) {
			return Optional.empty();
		}
	}

}
