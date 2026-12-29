package com.duckchive.core.community;

import java.time.OffsetDateTime;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.duckchive.core.common.ApiException;
import com.duckchive.core.community.Views.CommentAuthor;
import com.duckchive.core.community.Views.CommentView;

/**
 * 댓글 목록 (에타식 익명 번호). 부모 댓글 아래에 답글(replies)을 붙인다.
 * 익명 번호는 글 안에서 처음 쓴 순서대로 고정되고, 글쓴이는 '익명(글쓴이)'.
 */
@Service
@Transactional(readOnly = true)
public class CommentQueryService {

	private final JdbcClient jdbc;

	public CommentQueryService(JdbcClient jdbc) {
		this.jdbc = jdbc;
	}

	private record Row(long id, Long parentId, String userId, String nickname, String body, boolean anonymous,
			boolean deleted, OffsetDateTime createdAt) {
	}

	public List<CommentView> list(long postId, String me) {
		String postAuthor = jdbc.sql("SELECT user_id FROM posts WHERE id = :p")
			.param("p", postId)
			.query(String.class)
			.optional()
			.orElseThrow(() -> ApiException.notFound("글을 찾을 수 없어요."));
		List<Row> rows = jdbc.sql("""
				SELECT cm.id, cm.parent_id, cm.user_id, u.nickname, cm.body, cm.anonymous, cm.deleted, cm.created_at
				FROM comments cm JOIN users u ON u.id = cm.user_id WHERE cm.post_id = :p ORDER BY cm.id""")
			.param("p", postId)
			.query((rs, n) -> new Row(rs.getLong("id"), (Long) rs.getObject("parent_id", Long.class),
					rs.getString("user_id"), rs.getString("nickname"), rs.getString("body"), rs.getBoolean("anonymous"),
					rs.getBoolean("deleted"), PostQueryService.ts(rs, "created_at")))
			.list();

		Map<String, Integer> anonNo = new HashMap<>();
		for (Row r : rows) {
			if (r.anonymous() && !r.userId().equals(postAuthor) && !anonNo.containsKey(r.userId())) {
				anonNo.put(r.userId(), anonNo.size() + 1);
			}
		}
		List<CommentView> tops = new ArrayList<>();
		Map<Long, List<CommentView>> replies = new LinkedHashMap<>();
		Map<Long, Integer> topIndex = new HashMap<>();
		for (Row r : rows) {
			CommentView item = toView(r, me, postAuthor, anonNo);
			if (r.parentId() == null) {
				replies.put(r.id(), new ArrayList<>());
				topIndex.put(r.id(), tops.size());
				tops.add(item);
			}
			else if (replies.containsKey(r.parentId())) {
				replies.get(r.parentId()).add(item);
			}
		}
		List<CommentView> out = new ArrayList<>();
		for (CommentView t : tops) {
			List<CommentView> rs = replies.get(t.id());
			// 답글도 없는 삭제 댓글은 숨긴다
			if (t.deleted() && rs.isEmpty()) {
				continue;
			}
			out.add(new CommentView(t.id(), t.parentId(), t.deleted(), t.body(), t.author(), t.createdAt(), rs));
		}
		return out;
	}

	/** 방금 단 댓글 하나 (목록과 같은 익명 번호 규칙). */
	public CommentView one(long postId, long commentId, String me) {
		for (CommentView t : list(postId, me)) {
			if (t.id() == commentId) {
				return new CommentView(t.id(), t.parentId(), t.deleted(), t.body(), t.author(), t.createdAt(), null);
			}
			for (CommentView r : t.replies()) {
				if (r.id() == commentId) {
					return r;
				}
			}
		}
		throw ApiException.notFound("댓글을 찾을 수 없어요.");
	}

	private static CommentView toView(Row r, String me, String postAuthor, Map<String, Integer> anonNo) {
		if (r.deleted()) {
			return new CommentView(r.id(), r.parentId(), true, "삭제된 댓글이에요.",
					new CommentAuthor(null, "", true, false, false), r.createdAt(), null);
		}
		boolean isPostAuthor = r.userId().equals(postAuthor);
		boolean isMe = r.userId().equals(me);
		CommentAuthor author = r.anonymous()
				? new CommentAuthor(null, isPostAuthor ? "익명(글쓴이)" : "익명" + anonNo.get(r.userId()), true, isMe,
						isPostAuthor)
				: new CommentAuthor(r.userId(), r.nickname(), false, isMe, isPostAuthor);
		return new CommentView(r.id(), r.parentId(), false, r.body(), author, r.createdAt(), null);
	}

}
