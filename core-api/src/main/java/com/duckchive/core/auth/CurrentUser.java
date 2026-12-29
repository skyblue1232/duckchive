package com.duckchive.core.auth;

import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;

import com.duckchive.core.common.ApiException;

/** 컨트롤러에서 로그인 사용자 id 를 꺼내는 도우미. 인증 자체는 {@link JwtAuthenticationFilter} 가 한다. */
public final class CurrentUser {

	private CurrentUser() {
	}

	/** 로그인했으면 user_id, 아니면 null. */
	public static String idOrNull() {
		Authentication a = SecurityContextHolder.getContext().getAuthentication();
		if (a != null && a.isAuthenticated() && a.getPrincipal() instanceof String uid && uid.startsWith("u-")) {
			return uid;
		}
		return null;
	}

	public static String require() {
		String uid = idOrNull();
		if (uid == null) {
			throw ApiException.unauthorized("로그인이 필요해요.");
		}
		return uid;
	}

}
