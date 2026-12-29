package com.duckchive.core.community;

import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;

import tools.jackson.databind.ObjectMapper;

import org.springframework.context.ApplicationEventPublisher;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.duckchive.core.common.ApiException;
import com.duckchive.core.common.Times;
import com.duckchive.core.course.CourseCatalog;
import com.duckchive.core.realtime.RealtimeEvents.CommentAdded;
import com.duckchive.core.realtime.RealtimeEvents.CommentDeleted;
import com.duckchive.core.realtime.RealtimeEvents.Notify;
import com.duckchive.core.realtime.RealtimeEvents.PostCountsChanged;

/**
 * 글·댓글·반응 쓰기. 메서드는 id 나 결과 플래그만 돌려주고, 화면용 응답은 커밋 뒤 {@link PostQueryService} 가 만든다.
 *
 * <p><b>동시성</b>: 반응 테이블은 (post_id, user_id) 가 PK 라 중복 행이 생길 수 없다. 토글은
 * 'DELETE → 지운 게 없으면 INSERT … ON CONFLICT DO NOTHING' 으로 한다. 같은 사람이 두 번 빠르게 눌러도
 * 중복 키 오류(500)가 나지 않고, 여러 사람이 동시에 눌러도 수가 빠지지 않는다 ({@code ConcurrencyTest}).
 */
@Service
public class PostCommandService {

	private final PostRepository posts;
	private final CommentRepository comments;
	private final JdbcClient jdbc;
	private final CourseCatalog catalog;
	private final ObjectMapper json;
	private final ApplicationEventPublisher events;

	public PostCommandService(PostRepository posts, CommentRepository comments, JdbcClient jdbc, CourseCatalog catalog,
			ObjectMapper json, ApplicationEventPublisher events) {
		this.posts = posts;
		this.comments = comments;
		this.jdbc = jdbc;
		this.catalog = catalog;
		this.json = json;
		this.events = events;
	}

	public record PostInfo(long id, String userId, String title, String type) {
	}

	// ---- 작성 / 수정 / 삭제 --------------------------------------------------------

	@Transactional
	public long create(String me, String boardId, String title, String body, Map<String, Object> payload,
			List<String> courseIds, boolean anonymous) {
		Boards.Board b = Boards.find(boardId);
		if (b == null) {
			throw ApiException.notFound("없는 게시판이에요.");
		}
		if ("course".equals(b.postType()) && (courseIds == null || courseIds.isEmpty())) {
			throw ApiException.badRequest("자랑할 코스를 하나 이상 붙여 주세요.");
		}
		Map<String, Object> clean = PayloadCleaner.clean(b.postType(), payload);
		Post post = posts.save(new Post(b.id(), me, b.postType(), title.strip(), body.strip(), json.writeValueAsString(clean),
				anonymous, Times.now()));
		setCourses(post.getId(), courseIds == null ? List.of() : courseIds);
		return post.getId();
	}

	@Transactional
	public void update(long postId, String me, String title, String body, Map<String, Object> payload, List<String> courseIds) {
		Post post = own(postId, me);
		String cleanPayload = payload == null ? null : json.writeValueAsString(PayloadCleaner.clean(post.getType(), payload));
		if (courseIds != null) {
			if ("course".equals(post.getType()) && courseIds.isEmpty()) {
				throw ApiException.badRequest("자랑할 코스를 하나 이상 붙여 주세요.");
			}
			setCourses(postId, courseIds);
		}
		post.edit(title == null ? null : title.strip(), body == null ? null : body.strip(), cleanPayload, Times.now());
	}

	@Transactional
	public void delete(long postId, String me) {
		Post post = own(postId, me);
		// 댓글·공감 등은 ON DELETE CASCADE, 담은 코스의 출처 글은 ON DELETE SET NULL
		posts.delete(post);
	}

	private void setCourses(long postId, List<String> courseIds) {
		List<String> ids = new ArrayList<>(new LinkedHashSet<>(courseIds));
		if (ids.size() > 5) {
			ids = ids.subList(0, 5);
		}
		catalog.requireExisting(ids, "첨부한 코스 중 찾을 수 없는 코스가 있어요.");
		jdbc.sql("DELETE FROM post_courses WHERE post_id = :p").param("p", postId).update();
		for (int i = 0; i < ids.size(); i++) {
			jdbc.sql("INSERT INTO post_courses(post_id, course_id, position) VALUES (:p, :c, :i)")
				.param("p", postId)
				.param("c", ids.get(i))
				.param("i", i)
				.update();
		}
	}

	private Post own(long postId, String me) {
		Post post = posts.findById(postId).orElseThrow(() -> ApiException.notFound("글을 찾을 수 없어요."));
		if (!post.isOwnedBy(me)) {
			throw ApiException.forbidden("내가 쓴 글만 고칠 수 있어요.");
		}
		return post;
	}

	// ---- 조회 수 --------------------------------------------------------------------

	@Transactional
	public void countView(long postId, String me) {
		PostInfo info = info(postId, "글을 찾을 수 없어요. 삭제되었을 수 있어요.");
		if (!info.userId().equals(me)) {
			posts.incrementViews(postId);
		}
	}

	// ---- 반응 -----------------------------------------------------------------------

	/** @return 이번 요청 뒤 공감 상태 (true = 공감함) */
	@Transactional
	public boolean toggleLike(long postId, String me) {
		PostInfo info = info(postId, "글을 찾을 수 없어요.");
		int removed = jdbc.sql("DELETE FROM post_likes WHERE post_id = :p AND user_id = :u")
			.param("p", postId)
			.param("u", me)
			.update();
		boolean liked = removed == 0;
		if (liked) {
			jdbc.sql("INSERT INTO post_likes(post_id, user_id, created_at) VALUES (:p, :u, :t) ON CONFLICT DO NOTHING")
				.param("p", postId)
				.param("u", me)
				.param("t", Times.now())
				.update();
			events.publishEvent(new Notify(info.userId(), me, "like", postId, info.title(), "내 글에 공감이 달렸어요"));
		}
		events.publishEvent(new PostCountsChanged(postId));
		return liked;
	}

	/** 글 담기. 코스가 붙은 글이면 그 코스들을 '내가 담은 코스'에도 넣는다(빼면 같이 뺀다). */
	@Transactional
	public boolean toggleSave(long postId, String me) {
		info(postId, "글을 찾을 수 없어요.");
		List<String> cids = jdbc.sql("SELECT course_id FROM post_courses WHERE post_id = :p ORDER BY position")
			.param("p", postId)
			.query(String.class)
			.list();
		int removed = jdbc.sql("DELETE FROM post_saves WHERE post_id = :p AND user_id = :u")
			.param("p", postId)
			.param("u", me)
			.update();
		boolean saved = removed == 0;
		if (saved) {
			jdbc.sql("INSERT INTO post_saves(post_id, user_id, created_at) VALUES (:p, :u, :t) ON CONFLICT DO NOTHING")
				.param("p", postId)
				.param("u", me)
				.param("t", Times.now())
				.update();
			for (String cid : cids) {
				jdbc.sql("""
						INSERT INTO saved_courses(user_id, course_id, source_post_id, created_at)
						VALUES (:u, :c, :p, :t) ON CONFLICT DO NOTHING""")
					.param("u", me)
					.param("c", cid)
					.param("p", postId)
					.param("t", Times.now())
					.update();
			}
		}
		else {
			jdbc.sql("DELETE FROM saved_courses WHERE user_id = :u AND source_post_id = :p")
				.param("u", me)
				.param("p", postId)
				.update();
		}
		events.publishEvent(new PostCountsChanged(postId));
		return saved;
	}

	/** status: joined | done | null(참여 취소) */
	@Transactional
	public void setChallenge(long postId, String me, String status) {
		PostInfo info = info(postId, "글을 찾을 수 없어요.");
		if (!"challenge".equals(info.type())) {
			throw ApiException.badRequest("챌린지 글에서만 참여할 수 있어요.");
		}
		if (status == null) {
			jdbc.sql("DELETE FROM challenge_joins WHERE post_id = :p AND user_id = :u")
				.param("p", postId)
				.param("u", me)
				.update();
		}
		else {
			jdbc.sql("""
					INSERT INTO challenge_joins(post_id, user_id, status, created_at) VALUES (:p, :u, :s, :t)
					ON CONFLICT (post_id, user_id) DO UPDATE SET status = EXCLUDED.status""")
				.param("p", postId)
				.param("u", me)
				.param("s", status)
				.param("t", Times.now())
				.update();
			events.publishEvent(new Notify(info.userId(), me, "challenge", postId, info.title(),
					"done".equals(status) ? "누군가 챌린지를 완료했어요!" : "챌린지에 새 참여자가 생겼어요"));
		}
		events.publishEvent(new PostCountsChanged(postId));
	}

	// ---- 댓글 -----------------------------------------------------------------------

	@Transactional
	public long addComment(long postId, String me, String body, Long parentId, boolean anonymous) {
		PostInfo info = info(postId, "글을 찾을 수 없어요.");
		String parentAuthor = null;
		Long parent = null;
		if (parentId != null) {
			Comment par = comments.findById(parentId)
				.filter(c -> c.getPostId() == postId)
				.orElseThrow(() -> ApiException.notFound("답글을 달 댓글을 찾을 수 없어요."));
			parent = par.getParentId() != null ? par.getParentId() : par.getId(); // 답글의 답글은 같은 묶음으로 (1단계 깊이)
			parentAuthor = par.getUserId();
		}
		Comment saved = comments.save(new Comment(postId, me, parent, body.strip(), anonymous, Times.now()));
		String preview = body.length() > 40 ? body.substring(0, 40) : body;
		events.publishEvent(new CommentAdded(postId, saved.getId()));
		events.publishEvent(new PostCountsChanged(postId));
		events.publishEvent(new Notify(info.userId(), me, "comment", postId, info.title(), "새 댓글: " + preview));
		if (parentAuthor != null && !parentAuthor.equals(info.userId())) {
			events.publishEvent(new Notify(parentAuthor, me, "reply", postId, info.title(), "새 답글: " + preview));
		}
		return saved.getId();
	}

	@Transactional
	public long deleteComment(long commentId, String me) {
		Comment c = comments.findById(commentId).orElseThrow(() -> ApiException.notFound("댓글을 찾을 수 없어요."));
		if (!c.getUserId().equals(me)) {
			throw ApiException.forbidden("내가 쓴 댓글만 지울 수 있어요.");
		}
		c.markDeleted();
		events.publishEvent(new CommentDeleted(c.getPostId(), commentId));
		events.publishEvent(new PostCountsChanged(c.getPostId()));
		return c.getPostId();
	}

	private PostInfo info(long postId, String notFound) {
		return jdbc.sql("SELECT id, user_id, title, type FROM posts WHERE id = :p")
			.param("p", postId)
			.query((rs, n) -> new PostInfo(rs.getLong("id"), rs.getString("user_id"), rs.getString("title"),
					rs.getString("type")))
			.optional()
			.orElseThrow(() -> ApiException.notFound(notFound));
	}

}
