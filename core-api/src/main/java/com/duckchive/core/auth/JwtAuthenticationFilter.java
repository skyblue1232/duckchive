package com.duckchive.core.auth;

import java.io.IOException;
import java.util.List;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.filter.OncePerRequestFilter;

/**
 * {@code Authorization: Bearer <JWT>} 를 검증해 SecurityContext 에 user_id 를 넣는다.
 * 토큰이 맞아도 탈퇴 등으로 사용자가 없으면 비로그인으로 본다.
 */
public class JwtAuthenticationFilter extends OncePerRequestFilter {

	private static final List<SimpleGrantedAuthority> USER = List.of(new SimpleGrantedAuthority("ROLE_USER"));

	private final JwtService jwt;
	private final UserRepository users;

	public JwtAuthenticationFilter(JwtService jwt, UserRepository users) {
		this.jwt = jwt;
		this.users = users;
	}

	@Override
	protected void doFilterInternal(HttpServletRequest req, HttpServletResponse res, FilterChain chain)
			throws ServletException, IOException {
		String header = req.getHeader("Authorization");
		if (header != null && header.regionMatches(true, 0, "Bearer ", 0, 7)) {
			jwt.verify(header.substring(7).strip())
				.filter(users::existsById)
				.ifPresent(uid -> SecurityContextHolder.getContext()
					.setAuthentication(UsernamePasswordAuthenticationToken.authenticated(uid, null, USER)));
		}
		chain.doFilter(req, res);
	}

}
