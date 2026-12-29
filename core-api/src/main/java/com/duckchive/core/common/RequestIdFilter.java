package com.duckchive.core.common;

import java.io.IOException;
import java.util.UUID;
import java.util.regex.Pattern;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import org.slf4j.MDC;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

/**
 * 요청마다 X-Request-Id 를 붙인다. 게이트웨이(Nginx)가 준 값이 있으면 그대로 쓰고, 없으면 만든다.
 * 로그(MDC requestId)와 AI 서버 내부 호출 헤더에 같은 값이 실려서, 한 요청을 두 서버 로그에서 이어 볼 수 있다.
 */
@Component
@Order(Ordered.HIGHEST_PRECEDENCE)
public class RequestIdFilter extends OncePerRequestFilter {

	public static final String HEADER = "X-Request-Id";
	public static final String MDC_KEY = "requestId";
	private static final Pattern SAFE = Pattern.compile("^[A-Za-z0-9._-]{1,64}$");

	@Override
	protected void doFilterInternal(HttpServletRequest req, HttpServletResponse res, FilterChain chain)
			throws ServletException, IOException {
		String id = req.getHeader(HEADER);
		if (id == null || !SAFE.matcher(id).matches()) {
			id = UUID.randomUUID().toString().replace("-", "").substring(0, 16);
		}
		MDC.put(MDC_KEY, id);
		res.setHeader(HEADER, id);
		try {
			chain.doFilter(req, res);
		}
		finally {
			MDC.remove(MDC_KEY);
		}
	}

	public static String current() {
		return MDC.get(MDC_KEY);
	}

}
