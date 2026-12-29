package com.duckchive.core.realtime;

import java.util.LinkedHashMap;
import java.util.Map;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import org.springframework.stereotype.Component;
import org.springframework.transaction.event.TransactionPhase;
import org.springframework.transaction.event.TransactionalEventListener;

import com.duckchive.core.auth.UserRepository;
import com.duckchive.core.community.CommentQueryService;
import com.duckchive.core.community.PostQueryService;
import com.duckchive.core.community.Views.Counts;
import com.duckchive.core.message.Message.MessageView;
import com.duckchive.core.message.MessageService;
import com.duckchive.core.realtime.RealtimeEvents.CommentAdded;
import com.duckchive.core.realtime.RealtimeEvents.CommentDeleted;
import com.duckchive.core.realtime.RealtimeEvents.MessageSent;
import com.duckchive.core.realtime.RealtimeEvents.MessagesRead;
import com.duckchive.core.realtime.RealtimeEvents.Notify;
import com.duckchive.core.realtime.RealtimeEvents.PostCountsChanged;

/**
 * 도메인 이벤트 → WebSocket. 모두 AFTER_COMMIT — 커밋된 내용만 내보낸다.
 * 실시간 전송이 실패해도 이미 커밋된 요청은 성공으로 끝난다 (알림은 '최선 노력').
 */
@Component
public class RealtimeRelay {

	private static final Logger log = LoggerFactory.getLogger(RealtimeRelay.class);

	private final RealtimeHub hub;
	private final PostQueryService posts;
	private final CommentQueryService comments;
	private final MessageService messages;
	private final UserRepository users;

	public RealtimeRelay(RealtimeHub hub, PostQueryService posts, CommentQueryService comments, MessageService messages,
			UserRepository users) {
		this.hub = hub;
		this.posts = posts;
		this.comments = comments;
		this.messages = messages;
		this.users = users;
	}

	@TransactionalEventListener(phase = TransactionPhase.AFTER_COMMIT)
	public void onCounts(PostCountsChanged e) {
		safely(() -> {
			Counts c = posts.counts(e.postId());
			int views = posts.views(e.postId());
			Map<String, Object> ev = new LinkedHashMap<>();
			ev.put("type", "post:counts");
			ev.put("post_id", e.postId());
			ev.put("counts", c);
			ev.put("score", (int) (c.likes() * 3 + c.saves() * 4 + c.comments() * 2 + c.joins() * 3 + c.done() * 5) + views / 10);
			hub.toRoom(e.postId(), ev);
		});
	}

	@TransactionalEventListener(phase = TransactionPhase.AFTER_COMMIT)
	public void onNotify(Notify e) {
		if (e.target() == null || e.target().equals(e.actor())) {
			return;
		}
		safely(() -> {
			Map<String, Object> ev = new LinkedHashMap<>();
			ev.put("type", "notify");
			ev.put("kind", e.kind());
			ev.put("post_id", e.postId());
			ev.put("post_title", e.postTitle());
			ev.put("text", e.text());
			hub.toUser(e.target(), ev);
		});
	}

	@TransactionalEventListener(phase = TransactionPhase.AFTER_COMMIT)
	public void onComment(CommentAdded e) {
		safely(() -> hub.toRoom(e.postId(), Map.of("type", "comment:new", "post_id", e.postId(), "comment",
				comments.one(e.postId(), e.commentId(), null).asPublic())));
	}

	@TransactionalEventListener(phase = TransactionPhase.AFTER_COMMIT)
	public void onCommentDeleted(CommentDeleted e) {
		safely(() -> hub.toRoom(e.postId(),
				Map.of("type", "comment:deleted", "post_id", e.postId(), "comment_id", e.commentId())));
	}

	@TransactionalEventListener(phase = TransactionPhase.AFTER_COMMIT)
	public void onMessage(MessageSent e) {
		safely(() -> {
			MessageView m = messages.get(e.messageId(), e.from());
			String nickname = users.findById(e.from()).map(u -> u.getNickname()).orElse("");
			Map<String, Object> from = Map.of("id", e.from(), "nickname", nickname);
			Map<String, Object> toReceiver = new LinkedHashMap<>();
			toReceiver.put("type", "dm:new");
			toReceiver.put("message", m.forReceiver());
			toReceiver.put("from", from);
			toReceiver.put("unread", messages.unreadCount(e.to()));
			hub.toUser(e.to(), toReceiver);
			hub.toUser(e.from(), Map.of("type", "dm:new", "message", m, "from", from));
		});
	}

	@TransactionalEventListener(phase = TransactionPhase.AFTER_COMMIT)
	public void onRead(MessagesRead e) {
		safely(() -> {
			hub.toUser(e.peer(), Map.of("type", "dm:read", "peer_id", e.reader()));
			hub.toUser(e.reader(), Map.of("type", "dm:unread", "unread", messages.unreadCount(e.reader())));
		});
	}

	private void safely(Runnable r) {
		try {
			r.run();
		}
		catch (RuntimeException ex) {
			log.warn("realtime relay failed: {}", ex.toString());
		}
	}

}
