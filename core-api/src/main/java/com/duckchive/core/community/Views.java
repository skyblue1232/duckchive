package com.duckchive.core.community;

import java.time.OffsetDateTime;
import java.util.List;
import java.util.Map;

import com.fasterxml.jackson.annotation.JsonInclude;

/**
 * 커뮤니티 응답 형태. JSON 키는 snake_case (spring.jackson.property-naming-strategy) — FastAPI 시절 응답과 같다.
 * 프론트는 바꾸지 않아도 된다 (docs/api-spec.md 의 글 객체).
 */
public final class Views {

	private Views() {
	}

	public record Author(String id, String nickname, boolean anonymous, boolean isMe) {
	}

	public record Counts(long likes, long saves, long comments, long joins, long done) {
	}

	public record Me(boolean liked, boolean saved, String joined) {
	}

	public record Participant(String nickname, String status) {
	}

	public record PostView(long id, String boardId, String boardName, String type, String title, String body,
			Map<String, Object> payload, Author author, OffsetDateTime createdAt, OffsetDateTime updatedAt, int views,
			Counts counts, int score, boolean hot, Me me, List<Map<String, Object>> courses,
			@JsonInclude(JsonInclude.Include.NON_NULL) List<Participant> participants,
			@JsonInclude(JsonInclude.Include.NON_NULL) Integer rank) {

		public PostView withParticipants(List<Participant> p) {
			return new PostView(id, boardId, boardName, type, title, body, payload, author, createdAt, updatedAt, views,
					counts, score, hot, me, courses, p, rank);
		}

		public PostView withRank(int r) {
			return new PostView(id, boardId, boardName, type, title, body, payload, author, createdAt, updatedAt, views,
					counts, score, hot, me, courses, participants, r);
		}

	}

	public record PostPage(List<PostView> posts, Map<String, Object> next) {
	}

	public record CommentAuthor(String id, String nickname, boolean anonymous, boolean isMe, boolean isPostAuthor) {
	}

	public record CommentView(long id, Long parentId, boolean deleted, String body, CommentAuthor author,
			OffsetDateTime createdAt, @JsonInclude(JsonInclude.Include.NON_NULL) List<CommentView> replies) {

		/** 실시간 방송용: 받는 쪽에서 '내 것' 여부를 알 수 없으므로 is_me 를 뺀다. */
		public CommentView asPublic() {
			CommentAuthor a = new CommentAuthor(author.id(), author.nickname(), author.anonymous(), false,
					author.isPostAuthor());
			return new CommentView(id, parentId, deleted, body, a, createdAt, replies);
		}

	}

	public record Latest(long id, String title, OffsetDateTime createdAt) {
	}

	public record BoardView(String id, String name, String postType, String icon, String tone, String description, int sort,
			List<Latest> latest, long total) {
	}

	public record UserRank(int rank, String id, String nickname, String bio, int score, long posts, long likes,
			long challengesDone, boolean isMe) {
	}

	public record ProfileStats(long posts, long comments, long challengesDone) {
	}

	public record Profile(String id, String nickname, String bio, OffsetDateTime joinedAt, ProfileStats stats, int score,
			Integer rank, boolean isMe) {
	}

}
