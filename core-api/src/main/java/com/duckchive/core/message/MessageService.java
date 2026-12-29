package com.duckchive.core.message;

import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Predicate;

import org.springframework.context.ApplicationEventPublisher;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.duckchive.core.common.ApiException;
import com.duckchive.core.common.Times;
import com.duckchive.core.message.Message.MessageView;
import com.duckchive.core.realtime.RealtimeEvents.MessageSent;
import com.duckchive.core.realtime.RealtimeEvents.MessagesRead;

/**
 * 쪽지(1:1 메시지). 대화방 목록은 '상대별 마지막 쪽지 + 안 읽은 수' 를 한 번의 쿼리로 만든다.
 */
@Service
public class MessageService {

	private static final String THREADS_SQL = """
			WITH mine AS (
			  SELECT receiver_id AS peer, id, 0 AS unread FROM messages WHERE sender_id = :me
			  UNION ALL
			  SELECT sender_id AS peer, id, CASE WHEN read_at IS NULL THEN 1 ELSE 0 END AS unread FROM messages WHERE receiver_id = :me
			), agg AS (SELECT peer, MAX(id) AS mid, SUM(unread) AS unread FROM mine GROUP BY peer)
			SELECT agg.peer, agg.unread, u.nickname, m.id, m.sender_id, m.body, m.created_at
			FROM agg JOIN messages m ON m.id = agg.mid JOIN users u ON u.id = agg.peer
			ORDER BY m.id DESC""";

	private final MessageRepository messages;
	private final JdbcClient jdbc;
	private final ApplicationEventPublisher events;

	public MessageService(MessageRepository messages, JdbcClient jdbc, ApplicationEventPublisher events) {
		this.messages = messages;
		this.jdbc = jdbc;
		this.events = events;
	}

	@Transactional
	public MessageView send(String me, String to, String rawBody) {
		String body = rawBody.strip();
		if (body.isEmpty()) {
			throw ApiException.badRequest("쪽지 내용을 적어 주세요.");
		}
		if (to.equals(me)) {
			throw ApiException.badRequest("나에게는 쪽지를 보낼 수 없어요.");
		}
		if (jdbc.sql("SELECT COUNT(*) FROM users WHERE id = :u").param("u", to).query(Long.class).single() == 0) {
			throw ApiException.notFound("받는 사람을 찾을 수 없어요.");
		}
		Message m = messages.save(new Message(me, to, body.length() > 500 ? body.substring(0, 500) : body, Times.now()));
		events.publishEvent(new MessageSent(m.getId(), me, to));
		return m.view(me);
	}

	@Transactional(readOnly = true)
	public MessageView get(long id, String me) {
		return messages.findById(id).map(m -> m.view(me)).orElseThrow(() -> ApiException.notFound("쪽지를 찾을 수 없어요."));
	}

	/** 상대 목록 (접속 상태 표시는 호출하는 쪽이 넘긴 online 판정으로). */
	@Transactional(readOnly = true)
	public List<Map<String, Object>> threads(String me, Predicate<String> online) {
		return jdbc.sql(THREADS_SQL).param("me", me).query((rs, n) -> {
			String peer = rs.getString("peer");
			Map<String, Object> p = new LinkedHashMap<>();
			p.put("id", peer);
			p.put("nickname", rs.getString("nickname"));
			p.put("online", online.test(peer));
			Map<String, Object> last = new LinkedHashMap<>();
			last.put("id", rs.getLong("id"));
			last.put("body", rs.getString("body"));
			last.put("created_at", ts(rs));
			last.put("mine", rs.getString("sender_id").equals(me));
			Map<String, Object> t = new LinkedHashMap<>();
			t.put("peer", p);
			t.put("last", last);
			t.put("unread", rs.getLong("unread"));
			return t;
		}).list();
	}

	public List<String> peers(String me) {
		return jdbc.sql("""
				SELECT receiver_id FROM messages WHERE sender_id = :me
				UNION SELECT sender_id FROM messages WHERE receiver_id = :me""")
			.param("me", me)
			.query(String.class)
			.list();
	}

	/** 최근 쪽지부터 limit 개(오래된 순으로 정렬해 반환). 열면 상대가 보낸 쪽지를 읽음 처리한다. */
	@Transactional
	public Map<String, Object> thread(String me, String peer, Long before, int limit) {
		int lim = Math.max(1, Math.min(limit, 100));
		Map<String, Object> peerInfo = jdbc.sql("SELECT id, nickname FROM users WHERE id = :u")
			.param("u", peer)
			.query((rs, n) -> {
				Map<String, Object> m = new LinkedHashMap<>();
				m.put("id", rs.getString("id"));
				m.put("nickname", rs.getString("nickname"));
				return m;
			})
			.optional()
			.orElseThrow(() -> ApiException.notFound("상대를 찾을 수 없어요."));
		String cond = before != null ? "AND id < :before" : "";
		List<MessageView> rows = new ArrayList<>(jdbc.sql("""
				SELECT * FROM (
				  SELECT * FROM messages WHERE sender_id = :me AND receiver_id = :peer %1$s
				  UNION ALL
				  SELECT * FROM messages WHERE sender_id = :peer AND receiver_id = :me %1$s
				) t ORDER BY id DESC LIMIT :limit""".formatted(cond))
			.param("me", me)
			.param("peer", peer)
			.param("before", before == null ? 0L : before)
			.param("limit", lim + 1)
			.query((rs, n) -> new MessageView(rs.getLong("id"), rs.getString("sender_id"), rs.getString("receiver_id"),
					rs.getString("body"), tsCol(rs, "created_at"), tsCol(rs, "read_at"), rs.getString("sender_id").equals(me)))
			.list());
		int read = markReadInternal(me, peer);
		boolean more = rows.size() > lim;
		List<MessageView> page = new ArrayList<>(rows.subList(0, Math.min(lim, rows.size())));
		Collections.reverse(page);
		Map<String, Object> out = new LinkedHashMap<>();
		out.put("peer", peerInfo);
		out.put("messages", page);
		out.put("has_more", more);
		out.put("marked_read", read);
		return out;
	}

	@Transactional
	public int markRead(String me, String peer) {
		return markReadInternal(me, peer);
	}

	private int markReadInternal(String me, String peer) {
		int n = jdbc.sql("UPDATE messages SET read_at = :t WHERE receiver_id = :me AND sender_id = :peer AND read_at IS NULL")
			.param("t", Times.now())
			.param("me", me)
			.param("peer", peer)
			.update();
		if (n > 0) {
			events.publishEvent(new MessagesRead(me, peer));
		}
		return n;
	}

	@Transactional(readOnly = true)
	public long unreadCount(String me) {
		return jdbc.sql("SELECT COUNT(*) FROM messages WHERE receiver_id = :me AND read_at IS NULL")
			.param("me", me)
			.query(Long.class)
			.single();
	}

	private static java.time.OffsetDateTime ts(ResultSet rs) throws SQLException {
		return tsCol(rs, "created_at");
	}

	private static java.time.OffsetDateTime tsCol(ResultSet rs, String col) throws SQLException {
		java.time.OffsetDateTime t = rs.getObject(col, java.time.OffsetDateTime.class);
		return t == null ? null : t.withOffsetSameInstant(java.time.ZoneOffset.UTC);
	}

}
