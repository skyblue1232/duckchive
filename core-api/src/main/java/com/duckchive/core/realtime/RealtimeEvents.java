package com.duckchive.core.realtime;

/**
 * 도메인 서비스가 트랜잭션 안에서 발행하는 이벤트. {@link RealtimeRelay} 가 커밋된 뒤에만 WebSocket 으로 보낸다
 * — 롤백된 글·댓글이 화면에 먼저 보이는 일을 막는다.
 */
public final class RealtimeEvents {

	private RealtimeEvents() {
	}

	/** 공감·담기·챌린지·댓글 수가 바뀜 → 글 방 구독자에게 post:counts */
	public record PostCountsChanged(long postId) {
	}

	/** 내 글/댓글에 반응이 생김 → 대상 사용자에게 notify (자기 자신에게는 보내지 않음) */
	public record Notify(String target, String actor, String kind, long postId, String postTitle, String text) {
	}

	public record CommentAdded(long postId, long commentId) {
	}

	public record CommentDeleted(long postId, long commentId) {
	}

	public record MessageSent(long messageId, String from, String to) {
	}

	public record MessagesRead(String reader, String peer) {
	}

}
