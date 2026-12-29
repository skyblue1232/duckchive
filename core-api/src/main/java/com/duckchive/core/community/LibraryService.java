package com.duckchive.core.community;

import java.time.OffsetDateTime;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.duckchive.core.common.ApiException;
import com.duckchive.core.common.Times;
import com.duckchive.core.course.CourseCatalog;

/**
 * '코스 담기' 보관함.
 * <ul>
 * <li>담은 코스: saved_courses (어느 글에서 담았는지 source_post_id 로 연결)</li>
 * <li>커뮤니티 코스: 커뮤니티 글에 붙은 코스만 모아 보여 주는 목록 (여러 개 골라 한 번에 담기)</li>
 * </ul>
 */
@Service
public class LibraryService {

	private final JdbcClient jdbc;
	private final CourseCatalog catalog;

	public LibraryService(JdbcClient jdbc, CourseCatalog catalog) {
		this.jdbc = jdbc;
		this.catalog = catalog;
	}

	@Transactional(readOnly = true)
	public List<Map<String, Object>> saved(String me) {
		record R(String courseId, Long sourcePostId, OffsetDateTime createdAt, String postTitle) {
		}
		List<R> rows = jdbc.sql("""
				SELECT sc.course_id, sc.source_post_id, sc.created_at, p.title AS post_title
				FROM saved_courses sc LEFT JOIN posts p ON p.id = sc.source_post_id
				WHERE sc.user_id = :u ORDER BY sc.created_at DESC, sc.course_id""")
			.param("u", me)
			.query((rs, n) -> new R(rs.getString("course_id"), (Long) rs.getObject("source_post_id", Long.class),
					PostQueryService.ts(rs, "created_at"), rs.getString("post_title")))
			.list();
		Map<String, Map<String, Object>> minis = catalog.minis(rows.stream().map(R::courseId).toList());
		List<Map<String, Object>> out = new ArrayList<>();
		for (R r : rows) {
			Map<String, Object> mini = minis.get(r.courseId());
			if (mini == null) {
				continue;
			}
			Map<String, Object> m = new LinkedHashMap<>(mini);
			m.put("saved", true);
			m.put("saved_at", r.createdAt());
			m.put("source_post", r.sourcePostId() == null ? null : sourcePost(r.sourcePostId(), r.postTitle()));
			out.add(m);
		}
		return out;
	}

	/** 커뮤니티 글에 첨부된 코스만. 같은 코스가 여러 글에 붙었으면 가장 점수 높은 글 기준. */
	@Transactional(readOnly = true)
	public List<Map<String, Object>> communityCourses(String me, String q, String sort, int limit) {
		String order = "latest".equals(sort) ? "last_post DESC" : "best_score DESC";
		record R(String courseId, int bestScore, long postCount, long bestPostId, long savedCount, String bestTitle) {
		}
		List<R> rows = jdbc.sql("WITH " + RankingService.AGG_CTE + """
				,
				ps AS (SELECT p.id, p.title, %s AS score %s),
				ranked AS (SELECT pc.course_id, ps.id AS post_id, ps.title, ps.score,
				                  ROW_NUMBER() OVER (PARTITION BY pc.course_id ORDER BY ps.score DESC, ps.id DESC) AS rn
				           FROM post_courses pc JOIN ps ON ps.id = pc.post_id),
				g AS (SELECT course_id, MAX(score) AS best_score, MAX(post_id) AS last_post, COUNT(*) AS post_count
				      FROM ranked GROUP BY course_id)
				SELECT g.course_id, g.best_score, g.post_count, g.last_post, r.post_id AS best_post_id, r.title AS best_title,
				       (SELECT COUNT(*) FROM saved_courses sc WHERE sc.course_id = g.course_id) AS saved_count
				FROM g JOIN ranked r ON r.course_id = g.course_id AND r.rn = 1
				ORDER BY %s, g.course_id LIMIT :limit""".formatted(RankingService.AGG_SCORE, RankingService.AGG_JOIN, order))
			.param("limit", Math.max(1, Math.min(limit, 100)))
			.query((rs, n) -> new R(rs.getString("course_id"), rs.getInt("best_score"), rs.getLong("post_count"),
					rs.getLong("best_post_id"), rs.getLong("saved_count"), rs.getString("best_title")))
			.list();
		Set<String> mine = savedIds(me);
		Map<String, Map<String, Object>> minis = catalog.minis(rows.stream().map(R::courseId).toList());
		List<Map<String, Object>> out = new ArrayList<>();
		String needle = q == null ? null : q.strip().toLowerCase();
		for (R r : rows) {
			Map<String, Object> mini = minis.get(r.courseId());
			if (mini == null) {
				continue;
			}
			if (needle != null && !needle.isEmpty() && !haystack(mini).contains(needle)) {
				continue;
			}
			Map<String, Object> m = new LinkedHashMap<>(mini);
			m.put("saved", mine.contains(r.courseId()));
			m.put("post_count", r.postCount());
			m.put("saved_count", r.savedCount());
			m.put("score", r.bestScore());
			m.put("source_post", sourcePost(r.bestPostId(), r.bestTitle()));
			out.add(m);
		}
		return out;
	}

	public record AddResult(int added, int skipped, List<Map<String, Object>> courses) {
	}

	public record RemoveResult(int removed, List<Map<String, Object>> courses) {
	}

	@Transactional
	public int add(String me, List<String> courseIds, Long sourcePostId) {
		List<String> ids = new ArrayList<>(new LinkedHashSet<>(courseIds));
		if (ids.isEmpty()) {
			throw ApiException.badRequest("담을 코스를 골라 주세요.");
		}
		catalog.requireExisting(ids, "찾을 수 없는 코스가 있어요.");
		Long source = sourcePostId;
		if (source != null && jdbc.sql("SELECT COUNT(*) FROM posts WHERE id = :p").param("p", source).query(Long.class).single() == 0) {
			source = null;
		}
		int added = 0;
		for (String cid : ids) {
			added += jdbc.sql("""
					INSERT INTO saved_courses(user_id, course_id, source_post_id, created_at)
					VALUES (:u, :c, :p, :t) ON CONFLICT DO NOTHING""")
				.param("u", me)
				.param("c", cid)
				.param("p", source)
				.param("t", Times.now())
				.update();
		}
		return added;
	}

	@Transactional
	public int remove(String me, List<String> courseIds) {
		List<String> ids = new ArrayList<>(new LinkedHashSet<>(courseIds));
		if (ids.isEmpty()) {
			throw ApiException.badRequest("뺄 코스를 골라 주세요.");
		}
		int removed = jdbc.sql("DELETE FROM saved_courses WHERE user_id = :u AND course_id IN (:ids)")
			.param("u", me)
			.param("ids", ids)
			.update();
		// 글 단위 '담기' 표시는 그 글의 코스가 하나도 안 남으면 같이 풀어 준다
		jdbc.sql("""
				DELETE FROM post_saves ps WHERE ps.user_id = :u
				  AND EXISTS (SELECT 1 FROM post_courses pc WHERE pc.post_id = ps.post_id)
				  AND NOT EXISTS (SELECT 1 FROM saved_courses sc JOIN post_courses pc ON pc.course_id = sc.course_id
				                  WHERE sc.user_id = ps.user_id AND pc.post_id = ps.post_id)""")
			.param("u", me)
			.update();
		return removed;
	}

	private Set<String> savedIds(String me) {
		if (me == null) {
			return Set.of();
		}
		return new HashSet<>(jdbc.sql("SELECT course_id FROM saved_courses WHERE user_id = :u").param("u", me)
			.query(String.class).list());
	}

	private static Map<String, Object> sourcePost(Long id, String title) {
		Map<String, Object> m = new HashMap<>();
		m.put("id", id);
		m.put("title", title);
		return m;
	}

	@SuppressWarnings("unchecked")
	private static String haystack(Map<String, Object> mini) {
		StringBuilder sb = new StringBuilder();
		sb.append(mini.getOrDefault("title", "")).append(mini.getOrDefault("artist", ""));
		if (mini.get("places") instanceof List<?> places) {
			for (Object p : places) {
				sb.append(' ').append(p);
			}
		}
		return sb.toString().toLowerCase();
	}

}
