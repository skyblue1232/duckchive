package com.duckchive.core.realtime;

import java.util.LinkedHashMap;
import java.util.Map;

import tools.jackson.core.JacksonException;
import tools.jackson.databind.JsonNode;
import tools.jackson.databind.ObjectMapper;

import org.springframework.stereotype.Component;
import org.springframework.web.socket.CloseStatus;
import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketSession;
import org.springframework.web.socket.handler.ConcurrentWebSocketSessionDecorator;
import org.springframework.web.socket.handler.TextWebSocketHandler;
import org.springframework.web.util.UriComponentsBuilder;

import com.duckchive.core.auth.JwtService;
import com.duckchive.core.auth.UserRepository;
import com.duckchive.core.config.AppProperties;
import com.duckchive.core.message.MessageService;

/**
 * {@code ws://<host>/api/ws?token=<JWT>} — 프로토콜은 FastAPI 시절과 같다 (docs/api-spec.md).
 * <ul>
 * <li>서버 → 클라: hello · dm:new · dm:read · dm:unread · dm:typing · presence · comment:new · comment:deleted · post:counts · notify · pong</li>
 * <li>클라 → 서버: sub{post_id} · unsub{post_id} · typing{to} · ping</li>
 * </ul>
 * 쪽지·알림은 로그인 사용자만. 글 방 구독은 MEMBER_ONLY=false 일 때만 게스트에게도 허용한다.
 */
@Component
public class RealtimeWebSocketHandler extends TextWebSocketHandler {

	private static final String ATTR_UID = "uid";
	private static final String ATTR_WRAPPED = "wrapped";
	/** 느린 클라이언트 보호: 한 세션에 보내기가 5초 넘게 막히거나 버퍼가 256KB 를 넘으면 끊는다 */
	private static final int SEND_TIME_LIMIT_MS = 5_000;
	private static final int BUFFER_LIMIT = 256 * 1024;

	private final RealtimeHub hub;
	private final JwtService jwt;
	private final UserRepository users;
	private final MessageService messages;
	private final ObjectMapper json;
	private final boolean memberOnly;

	public RealtimeWebSocketHandler(RealtimeHub hub, JwtService jwt, UserRepository users, MessageService messages,
			ObjectMapper json, AppProperties props) {
		this.hub = hub;
		this.jwt = jwt;
		this.users = users;
		this.messages = messages;
		this.json = json;
		this.memberOnly = props.auth().memberOnly();
	}

	@Override
	public void afterConnectionEstablished(WebSocketSession raw) {
		String token = raw.getUri() == null ? null
				: UriComponentsBuilder.fromUri(raw.getUri()).build().getQueryParams().getFirst("token");
		String uid = jwt.verify(token).filter(users::existsById).orElse(null);
		WebSocketSession s = new ConcurrentWebSocketSessionDecorator(raw, SEND_TIME_LIMIT_MS, BUFFER_LIMIT);
		raw.getAttributes().put(ATTR_WRAPPED, s);
		if (uid != null) {
			raw.getAttributes().put(ATTR_UID, uid);
		}
		boolean first = hub.add(uid != null ? uid : "guest:" + raw.getId(), s);
		Map<String, Object> hello = new LinkedHashMap<>();
		hello.put("type", "hello");
		hello.put("user_id", uid);
		hello.put("unread", uid != null ? messages.unreadCount(uid) : 0);
		hub.send(s, hello);
		if (uid != null && first) {
			presence(uid, true);
		}
	}

	@Override
	protected void handleTextMessage(WebSocketSession raw, TextMessage message) {
		WebSocketSession s = wrapped(raw);
		String uid = (String) raw.getAttributes().get(ATTR_UID);
		JsonNode msg;
		try {
			msg = json.readTree(message.getPayload());
		}
		catch (JacksonException e) {
			return; // 잘못된 메시지는 무시 (연결은 유지)
		}
		String type = msg.path("type").asString("");
		switch (type) {
			case "sub" -> {
				if (msg.path("post_id").isIntegralNumber() && (uid != null || !memberOnly)) {
					hub.join(s, msg.path("post_id").asLong());
				}
			}
			case "unsub" -> {
				if (msg.path("post_id").isIntegralNumber()) {
					hub.leave(s, msg.path("post_id").asLong());
				}
			}
			case "typing" -> {
				if (uid != null && msg.path("to").isString()) {
					hub.toUser(msg.path("to").asString(), Map.of("type", "dm:typing", "from", uid));
				}
			}
			case "ping" -> hub.send(s, Map.of("type", "pong"));
			default -> {
			}
		}
	}

	@Override
	public void afterConnectionClosed(WebSocketSession raw, CloseStatus status) {
		String uid = (String) raw.getAttributes().get(ATTR_UID);
		boolean last = hub.remove(wrapped(raw));
		if (uid != null && last) {
			presence(uid, false);
		}
	}

	@Override
	public void handleTransportError(WebSocketSession raw, Throwable exception) {
		hub.remove(wrapped(raw));
	}

	/** 나와 쪽지를 주고받은 상대에게만 접속 상태를 알린다. */
	private void presence(String uid, boolean online) {
		Map<String, Object> ev = new LinkedHashMap<>();
		ev.put("type", "presence");
		ev.put("user_id", uid);
		ev.put("online", online);
		for (String peer : messages.peers(uid)) {
			hub.toUser(peer, ev);
		}
	}

	private static WebSocketSession wrapped(WebSocketSession raw) {
		Object w = raw.getAttributes().get(ATTR_WRAPPED);
		return w instanceof WebSocketSession ws ? ws : raw;
	}

}
