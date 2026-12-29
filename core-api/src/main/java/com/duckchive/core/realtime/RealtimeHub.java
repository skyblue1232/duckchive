package com.duckchive.core.realtime;

import java.io.IOException;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;

import tools.jackson.databind.ObjectMapper;

import io.micrometer.core.instrument.Counter;
import io.micrometer.core.instrument.Gauge;
import io.micrometer.core.instrument.MeterRegistry;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import org.springframework.stereotype.Component;
import org.springframework.web.socket.TextMessage;
import org.springframework.web.socket.WebSocketSession;

/**
 * WebSocket 연결 관리. 한 사용자가 여러 탭/기기로 접속할 수 있어 user_id → 세션 집합으로 둔다.
 * 글 상세 화면은 {@code sub} 로 글 방(room)에 들어가 새 댓글·반응 수를 바로 받는다.
 *
 * <p>세션은 {@code ConcurrentWebSocketSessionDecorator} 로 감싸 넣는다(핸들러에서) — 여러 스레드가 동시에 보내도 안전하고,
 * 느린 소켓은 보내기 시간·버퍼 한도를 넘으면 끊겨서 다른 사람 전송을 막지 않는다.
 *
 * <p>지금은 서버 한 대 안의 연결만 안다. 서버를 여러 대로 늘리면 {@link #toUser}/{@link #toRoom} 앞에
 * Redis Pub/Sub 같은 브로커를 두어 모든 인스턴스에 퍼뜨려야 한다 (docs/ops/README.md '다음 단계').
 */
@Component
public class RealtimeHub {

	private static final Logger log = LoggerFactory.getLogger(RealtimeHub.class);

	private final Map<String, Set<WebSocketSession>> users = new ConcurrentHashMap<>();
	private final Map<Long, Set<WebSocketSession>> rooms = new ConcurrentHashMap<>();
	private final Map<String, String> sessionUser = new ConcurrentHashMap<>();
	private final Map<String, Set<Long>> sessionRooms = new ConcurrentHashMap<>();
	private final ObjectMapper json;
	private final Counter sent;
	private final Counter dropped;

	public RealtimeHub(ObjectMapper json, MeterRegistry meters) {
		this.json = json;
		Gauge.builder("duckchive.realtime.sessions", sessionUser, Map::size).register(meters);
		Gauge.builder("duckchive.realtime.users", users, Map::size).register(meters);
		this.sent = Counter.builder("duckchive.realtime.sent").register(meters);
		this.dropped = Counter.builder("duckchive.realtime.dropped").register(meters);
	}

	/** @return 이 사용자의 첫 연결이면 true (접속 상태 알림용) */
	public boolean add(String key, WebSocketSession s) {
		sessionUser.put(s.getId(), key);
		Set<WebSocketSession> set = users.computeIfAbsent(key, k -> ConcurrentHashMap.newKeySet());
		synchronized (set) {
			boolean first = set.isEmpty();
			set.add(s);
			return first;
		}
	}

	/** @return 이 사용자의 마지막 연결이 끊겼으면 true */
	public boolean remove(WebSocketSession s) {
		String key = sessionUser.remove(s.getId());
		Set<Long> joined = sessionRooms.remove(s.getId());
		if (joined != null) {
			for (Long pid : joined) {
				Set<WebSocketSession> room = rooms.get(pid);
				if (room != null) {
					room.remove(s);
					rooms.computeIfPresent(pid, (k, v) -> v.isEmpty() ? null : v);
				}
			}
		}
		if (key == null) {
			return false;
		}
		Set<WebSocketSession> set = users.get(key);
		if (set == null) {
			return false;
		}
		synchronized (set) {
			set.remove(s);
			if (set.isEmpty()) {
				users.remove(key, set);
				return true;
			}
		}
		return false;
	}

	public void join(WebSocketSession s, long postId) {
		rooms.computeIfAbsent(postId, k -> ConcurrentHashMap.newKeySet()).add(s);
		sessionRooms.computeIfAbsent(s.getId(), k -> ConcurrentHashMap.newKeySet()).add(postId);
	}

	public void leave(WebSocketSession s, long postId) {
		Set<WebSocketSession> room = rooms.get(postId);
		if (room != null) {
			room.remove(s);
		}
		Set<Long> mine = sessionRooms.get(s.getId());
		if (mine != null) {
			mine.remove(postId);
		}
	}

	public boolean online(String uid) {
		Set<WebSocketSession> set = users.get(uid);
		return set != null && !set.isEmpty();
	}

	public void toUser(String uid, Object event) {
		Set<WebSocketSession> set = users.get(uid);
		if (set != null) {
			sendAll(set, event);
		}
	}

	public void toRoom(long postId, Object event) {
		Set<WebSocketSession> set = rooms.get(postId);
		if (set != null) {
			sendAll(set, event);
		}
	}

	public void send(WebSocketSession s, Object event) {
		sendAll(Set.of(s), event);
	}

	public int sessionCount() {
		return sessionUser.size();
	}

	private void sendAll(Set<WebSocketSession> sessions, Object event) {
		if (sessions.isEmpty()) {
			return;
		}
		TextMessage msg = new TextMessage(json.writeValueAsString(event));
		for (WebSocketSession s : sessions.toArray(WebSocketSession[]::new)) {
			try {
				if (s.isOpen()) {
					s.sendMessage(msg);
					sent.increment();
				}
				else {
					remove(s);
				}
			}
			catch (IOException | RuntimeException e) {
				// 끊긴/느린 소켓 하나가 전체 전송을 막지 않게 정리하고 넘어간다
				dropped.increment();
				log.info("drop socket {}: {}", s.getId(), e.getMessage());
				remove(s);
			}
		}
	}

}
