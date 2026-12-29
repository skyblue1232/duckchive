package com.duckchive.core.community;

import java.sql.ResultSet;
import java.sql.SQLException;
import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.ArrayList;
import java.util.Collection;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

import tools.jackson.core.type.TypeReference;
import tools.jackson.databind.ObjectMapper;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.duckchive.core.common.ApiException;
import com.duckchive.core.community.Views.Author;
import com.duckchive.core.community.Views.BoardView;
import com.duckchive.core.community.Views.Counts;
import com.duckchive.core.community.Views.Latest;
import com.duckchive.core.community.Views.Me;
import com.duckchive.core.community.Views.Participant;
import com.duckchive.core.community.Views.PostPage;
import com.duckchive.core.community.Views.PostView;
import com.duckchive.core.course.CourseCatalog;

/**
 * 글 읽기 (목록·상세·랭킹). 쓰기 모델(JPA 엔티티)과 나눠, 화면에 필요한 값을 집계 쿼리 한 번으로 만든다.
 *
 * <p>쿼리 수는 글 개수와 무관하게 일정하다 — 글 목록 1 + 첨부 코스 1 + 내가 담은 코스 1, 그리고 AI 서버 코스 조회 1(캐시 미스일 때만).
 */
@Service
@Transactional(readOnly = true)
public class PostQueryService {

	static final String SCORE = "(x.likes*3 + x.saves*4 + x.comments*2 + x.joins*3 + x.done*5 + x.views/10)";

	/** 글마다 카운트·내 상태를 상관 서브쿼리로 붙인다. 각 서브쿼리는 (post_id, …) PK/인덱스를 탄다. */
	private static final String POST_SELECT = """
			SELECT x.*, %s AS score FROM (
			  SELECT p.id, p.board_id, p.user_id, p.type, p.title, p.body, p.payload, p.anonymous, p.views,
			         p.created_at, p.updated_at, u.nickname AS author_nickname,
			    (SELECT COUNT(*) FROM post_likes l WHERE l.post_id = p.id) AS likes,
			    (SELECT COUNT(*) FROM post_saves s WHERE s.post_id = p.id) AS saves,
			    (SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id AND NOT c.deleted) AS comments,
			    (SELECT COUNT(*) FROM challenge_joins j WHERE j.post_id = p.id) AS joins,
			    (SELECT COUNT(*) FROM challenge_joins j WHERE j.post_id = p.id AND j.status = 'done') AS done,
			    EXISTS(SELECT 1 FROM post_likes l WHERE l.post_id = p.id AND l.user_id = :me) AS me_liked,
			    EXISTS(SELECT 1 FROM post_saves s WHERE s.post_id = p.id AND s.user_id = :me) AS me_saved,
			    (SELECT status FROM challenge_joins j WHERE j.post_id = p.id AND j.user_id = :me) AS me_joined
			  FROM posts p JOIN users u ON u.id = p.user_id
			  %s
			) x %s
			""";

	private final JdbcClient jdbc;
	private final CourseCatalog catalog;
	private final ObjectMapper json;

	public PostQueryService(JdbcClient jdbc, CourseCatalog catalog, ObjectMapper json) {
		this.jdbc = jdbc;
		this.catalog = catalog;
		this.json = json;
	}

	record Row(long id, String boardId, String userId, String type, String title, String body, String payload,
			boolean anonymous, int views, OffsetDateTime createdAt, OffsetDateTime updatedAt, String authorNickname,
			long likes, long saves, long comments, long joins, long done, boolean meLiked, boolean meSaved, String meJoined,
			int score) {
	}

	private static Row map(ResultSet rs, int n) throws SQLException {
		return new Row(rs.getLong("id"), rs.getString("board_id"), rs.getString("user_id"), rs.getString("type"),
				rs.getString("title"), rs.getString("body"), rs.getString("payload"), rs.getBoolean("anonymous"),
				rs.getInt("views"), ts(rs, "created_at"), ts(rs, "updated_at"), rs.getString("author_nickname"),
				rs.getLong("likes"), rs.getLong("saves"), rs.getLong("comments"), rs.getLong("joins"), rs.getLong("done"),
				rs.getBoolean("me_liked"), rs.getBoolean("me_saved"), rs.getString("me_joined"), rs.getInt("score"));
	}

	static OffsetDateTime ts(ResultSet rs, String col) throws SQLException {
		OffsetDateTime t = rs.getObject(col, OffsetDateTime.class);
		return t == null ? null : t.withOffsetSameInstant(ZoneOffset.UTC);
	}

	private List<Row> query(String me, String where, Map<String, Object> params, String outer) {
		Map<String, Object> p = new HashMap<>(params);
		p.put("me", me == null ? "" : me);
		return jdbc.sql(POST_SELECT.formatted(SCORE, where, outer)).params(p).query(PostQueryService::map).list();
	}

	// ---- 게시판 / 목록 ------------------------------------------------------------

	/** 게시판 5개 + 각 게시판 최신 글 2개 + 글 수 — 게시판 수와 무관하게 쿼리 2번 (예전: 게시판마다 2번씩 10번). */
	public List<BoardView> boards() {
		Map<String, List<Latest>> latest = new HashMap<>();
		jdbc.sql("""
				SELECT id, board_id, title, created_at FROM (
				  SELECT id, board_id, title, created_at, ROW_NUMBER() OVER (PARTITION BY board_id ORDER BY id DESC) AS rn
				  FROM posts) t WHERE rn <= 2 ORDER BY board_id, id DESC""")
			.query(rs -> {
				latest.computeIfAbsent(rs.getString("board_id"), k -> new ArrayList<>())
					.add(new Latest(rs.getLong("id"), rs.getString("title"), ts(rs, "created_at")));
			});
		Map<String, Long> totals = new HashMap<>();
		jdbc.sql("SELECT board_id, COUNT(*) AS n FROM posts GROUP BY board_id")
			.query(rs -> {
				totals.put(rs.getString("board_id"), rs.getLong("n"));
			});
		return Boards.ALL.stream()
			.map(b -> new BoardView(b.id(), b.name(), b.postType(), b.icon(), b.tone(), b.description(), b.sort(),
					latest.getOrDefault(b.id(), List.of()), totals.getOrDefault(b.id(), 0L)))
			.toList();
	}

	public PostPage list(String me, String board, String sort, String q, String author, Long before, int limit, boolean hot,
			int offset) {
		int lim = Math.max(1, Math.min(limit, 50));
		List<String> conds = new ArrayList<>();
		Map<String, Object> params = new HashMap<>();
		if (board != null && !board.isBlank()) {
			Boards.Board b = Boards.find(board);
			if (b == null) {
				throw ApiException.notFound("없는 게시판이에요.");
			}
			conds.add("p.board_id = :board");
			params.put("board", b.id());
		}
		if (q != null && !q.isBlank()) {
			conds.add("(p.title ILIKE :q OR p.body ILIKE :q)");
			params.put("q", "%" + q.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%");
		}
		if (author != null && !author.isBlank()) {
			conds.add("p.user_id = :author AND (NOT p.anonymous OR p.user_id = :me)");
			params.put("author", author);
		}
		boolean popular = "popular".equals(sort);
		if (!popular && before != null) {
			conds.add("p.id < :before");
			params.put("before", before);
		}
		String where = conds.isEmpty() ? "" : "WHERE " + String.join(" AND ", conds);
		String outer = hot ? "WHERE " + SCORE + " >= " + Boards.HOT_SCORE + " " : "";
		outer += popular ? "ORDER BY score DESC, id DESC LIMIT :limit OFFSET :offset" : "ORDER BY id DESC LIMIT :limit";
		params.put("limit", lim + 1);
		params.put("offset", Math.max(0, offset));
		List<Row> rows = query(me, where, params, outer);
		boolean more = rows.size() > lim;
		List<PostView> posts = render(rows.subList(0, Math.min(rows.size(), lim)), me, false);
		Map<String, Object> next = null;
		if (more) {
			next = popular ? Map.of("offset", Math.max(0, offset) + lim) : Map.of("before", posts.getLast().id());
		}
		return new PostPage(posts, next);
	}

	public PostView get(long postId, String me) {
		List<Row> rows = query(me, "WHERE p.id = :pid", Map.of("pid", postId), "");
		if (rows.isEmpty()) {
			throw ApiException.notFound("글을 찾을 수 없어요. 삭제되었을 수 있어요.");
		}
		PostView post = render(rows, me, true).getFirst();
		if ("challenge".equals(post.type())) {
			List<Participant> ps = jdbc.sql("""
					SELECT u.nickname, j.status FROM challenge_joins j JOIN users u ON u.id = j.user_id
					WHERE j.post_id = :pid ORDER BY (j.status = 'done') DESC, j.created_at LIMIT 12""")
				.param("pid", postId)
				.query((rs, n) -> new Participant(rs.getString("nickname"), rs.getString("status")))
				.list();
			post = post.withParticipants(ps);
		}
		return post;
	}

	/** 랭킹 2단계의 ② — 상위 N개 id 를 받아 상세를 한 번에 만든다(순서 유지). */
	public List<PostView> byIds(List<Long> ids, String me) {
		if (ids.isEmpty()) {
			return List.of();
		}
		List<Row> rows = new ArrayList<>(query(me, "WHERE p.id IN (:ids)", Map.of("ids", ids), ""));
		Map<Long, Integer> order = new HashMap<>();
		for (int i = 0; i < ids.size(); i++) {
			order.put(ids.get(i), i);
		}
		rows.sort((a, b) -> Integer.compare(order.get(a.id()), order.get(b.id())));
		return render(rows, me, false);
	}

	public Counts counts(long postId) {
		return jdbc.sql("""
				SELECT (SELECT COUNT(*) FROM post_likes WHERE post_id = :p) AS likes,
				       (SELECT COUNT(*) FROM post_saves WHERE post_id = :p) AS saves,
				       (SELECT COUNT(*) FROM comments WHERE post_id = :p AND NOT deleted) AS comments,
				       (SELECT COUNT(*) FROM challenge_joins WHERE post_id = :p) AS joins,
				       (SELECT COUNT(*) FROM challenge_joins WHERE post_id = :p AND status = 'done') AS done""")
			.param("p", postId)
			.query((rs, n) -> new Counts(rs.getLong("likes"), rs.getLong("saves"), rs.getLong("comments"),
					rs.getLong("joins"), rs.getLong("done")))
			.single();
	}

	public int views(long postId) {
		return jdbc.sql("SELECT views FROM posts WHERE id = :p").param("p", postId).query(Integer.class).optional().orElse(0);
	}

	// ---- 출력 ---------------------------------------------------------------------

	private List<PostView> render(List<Row> rows, String me, boolean full) {
		if (rows.isEmpty()) {
			return List.of();
		}
		Map<Long, List<String>> courseIds = courseIdsFor(rows.stream().map(Row::id).toList());
		Set<String> all = new HashSet<>();
		courseIds.values().forEach(all::addAll);
		Map<String, Map<String, Object>> minis = catalog.minis(all);
		Set<String> saved = savedCourseIds(me);
		List<PostView> out = new ArrayList<>(rows.size());
		for (Row r : rows) {
			List<Map<String, Object>> courses = new ArrayList<>();
			for (String cid : courseIds.getOrDefault(r.id(), List.of())) {
				Map<String, Object> mini = minis.get(cid);
				if (mini != null) {
					courses.add(withSaved(mini, saved.contains(cid)));
				}
			}
			out.add(toView(r, me, courses, full));
		}
		return out;
	}

	private PostView toView(Row r, String me, List<Map<String, Object>> courses, boolean full) {
		Boards.Board b = Boards.find(r.boardId());
		String body = full || r.body().length() <= Boards.EXCERPT ? r.body() : r.body().substring(0, Boards.EXCERPT) + "…";
		boolean mine = r.userId().equals(me);
		Author author = r.anonymous() ? new Author(null, "익명", true, mine)
				: new Author(r.userId(), r.authorNickname(), false, mine);
		return new PostView(r.id(), r.boardId(), b == null ? "" : b.name(), r.type(), r.title(), body,
				parse(r.payload()), author, r.createdAt(), r.updatedAt(), r.views(),
				new Counts(r.likes(), r.saves(), r.comments(), r.joins(), r.done()), r.score(),
				r.score() >= Boards.HOT_SCORE, new Me(r.meLiked(), r.meSaved(), r.meJoined()), courses, null, null);
	}

	Map<Long, List<String>> courseIdsFor(Collection<Long> postIds) {
		Map<Long, List<String>> out = new LinkedHashMap<>();
		if (postIds.isEmpty()) {
			return out;
		}
		jdbc.sql("SELECT post_id, course_id FROM post_courses WHERE post_id IN (:ids) ORDER BY post_id, position")
			.param("ids", postIds)
			.query(rs -> {
				out.computeIfAbsent(rs.getLong("post_id"), k -> new ArrayList<>()).add(rs.getString("course_id"));
			});
		return out;
	}

	Set<String> savedCourseIds(String me) {
		if (me == null) {
			return Set.of();
		}
		return new HashSet<>(jdbc.sql("SELECT course_id FROM saved_courses WHERE user_id = :u")
			.param("u", me)
			.query(String.class)
			.list());
	}

	static Map<String, Object> withSaved(Map<String, Object> mini, boolean saved) {
		Map<String, Object> m = new LinkedHashMap<>(mini);
		m.put("saved", saved);
		return m;
	}

	Map<String, Object> parse(String payload) {
		if (payload == null || payload.isBlank()) {
			return Map.of();
		}
		return json.readValue(payload, new TypeReference<LinkedHashMap<String, Object>>() {
		});
	}

}
