package com.duckchive.core.config;

import org.springframework.context.annotation.Configuration;
import org.springframework.web.socket.config.annotation.EnableWebSocket;
import org.springframework.web.socket.config.annotation.WebSocketConfigurer;
import org.springframework.web.socket.config.annotation.WebSocketHandlerRegistry;

import com.duckchive.core.realtime.RealtimeWebSocketHandler;

@Configuration(proxyBeanMethods = false)
@EnableWebSocket
public class WebSocketConfig implements WebSocketConfigurer {

	private final RealtimeWebSocketHandler handler;

	public WebSocketConfig(RealtimeWebSocketHandler handler) {
		this.handler = handler;
	}

	/**
	 * 인증은 쿠키가 아니라 쿼리스트링 토큰이라, 다른 사이트에서 연결해도 내 권한으로 붙을 수 없다(CSWSH 위험 없음).
	 * 그래서 출처는 열어 둔다 — 휴대폰으로 같은 와이파이 IP 접속(dev 서버 host:true)도 되게.
	 */
	@Override
	public void registerWebSocketHandlers(WebSocketHandlerRegistry registry) {
		registry.addHandler(handler, "/api/ws").setAllowedOriginPatterns("*");
	}

}
