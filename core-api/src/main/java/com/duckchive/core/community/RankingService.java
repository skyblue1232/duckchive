package com.duckchive.core.community;

import java.time.OffsetDateTime;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import com.duckchive.core.common.ApiException;
import com.duckchive.core.common.Times;
import com.duckchive.core.community.Views.PostView;
import com.duckchive.core.community.Views.Profile;
import com.duckchive.core.community.Views.ProfileStats;
import com.duckchive.core.community.Views.UserRank;

/**
 * 랭킹은 2단계: ① 테이블별 GROUP BY 집계로 모든 글 점수를 한 번에 계산 → ② 상위 N개만 상세 조회.
 * (글마다 상관 서브쿼리를 전체 글에 돌리면 글 수 × 7번 인덱스 탐색이 생긴다 — FastAPI 시절 트러블슈팅 #2)
 */
@Service
@Transactional(readOnly = true)
public class RankingService {

	static final String AGG_CTE = """
			l AS (SELECT post_id, COUNT(*) AS n FROM post_likes GROUP BY post_id),
			s AS (SELECT post_id, COUNT(*) AS n FROM post_saves GROUP BY post_id),
			c AS (SELECT post_id, COUNT(*) AS n FROM comments WHERE NOT deleted GROUP BY post_id),
			j AS (SELECT post_id, COUNT(*) AS n, COUNT(*) FILTER (WHERE status = 'done') AS d FROM challenge_joins GROUP BY post_id)""";
	static final String AGG_JOIN = """
			FROM posts p LEFT JOIN l ON l.post_id = p.id LEFT JOIN s ON s.post_id = p.id
			LEFT JOIN c ON c.post_id = p.id LEFT JOIN j ON j.post_id = p.id""";
	static final String AGG_SCORE = "COALESCE(l.n,0)*3 + COALESCE(s.n,0)*4 + COALESCE(c.n,0)*2 + COALESCE(j.n,0)*3 + COALESCE(j.d,0)*5 + p.views/10";

	private final JdbcClient jdbc;
	private final PostQueryService posts;

	public RankingService(JdbcClient jdbc, PostQueryService posts) {
		this.jdbc = jdbc;
		this.posts = posts;
	}

	private static OffsetDateTime since(String period) {
		return switch (period == null ? "week" : period) {
			case "week" -> Times.now().minusDays(7);
			case "month" -> Times.now().minusDays(30);
			default -> null;
		};
	}

	public List<PostView> posts(String me, String period, String board, int limit) {
		List<String> conds = new ArrayList<>();
		Map<String, Object> params = new HashMap<>();
		params.put("limit", Math.max(1, Math.min(limit, 50)));
		OffsetDateTime since = since(period);
		if (since != null) {
			conds.add("p.created_at >= :since");
			params.put("since", since);
		}
		if (board != null && !board.isBlank()) {
			conds.add("p.board_id = :board");
			params.put("board", Boards.normalize(board));
		}
		String where = conds.isEmpty() ? "" : "WHERE " + String.join(" AND ", conds);
		List<Long> ids = jdbc.sql("WITH " + AGG_CTE + " SELECT p.id, " + AGG_SCORE + " AS score " + AGG_JOIN + " " + where
				+ " ORDER BY score DESC, p.id DESC LIMIT :limit")
			.params(params)
			.query((rs, n) -> rs.getLong("id"))
			.list();
		List<PostView> out = new ArrayList<>();
		List<PostView> rendered = posts.byIds(ids, me);
		for (int i = 0; i < rendered.size(); i++) {
			out.add(rendered.get(i).withRank(i + 1));
		}
		return out;
	}

	/** 성덕 점수 = 익명 아닌 내 글 점수 합 + 챌린지 완료 × 5. 하나의 집계 쿼리로 계산한다. */
	public List<UserRank> users(String me, String period, int limit) {
		OffsetDateTime since = since(period);
		String sinceCond = since == null ? "" : " AND p.created_at >= :since";
		String sinceCh = since == null ? "" : " AND created_at >= :since";
		String sql = "WITH " + AGG_CTE + """
				,
				ps AS (SELECT p.user_id, COALESCE(l.n,0) AS likes, %s AS score %s WHERE NOT p.anonymous %s),
				agg AS (SELECT user_id, SUM(score) AS post_score, COUNT(*) AS post_count, SUM(likes) AS likes FROM ps GROUP BY user_id),
				ch AS (SELECT user_id, COUNT(*) AS done FROM challenge_joins WHERE status = 'done' %s GROUP BY user_id)
				SELECT u.id, u.nickname, u.bio, COALESCE(agg.post_score,0) + COALESCE(ch.done,0)*5 AS score,
				       COALESCE(agg.post_count,0) AS posts, COALESCE(agg.likes,0) AS likes, COALESCE(ch.done,0) AS challenges_done
				FROM users u LEFT JOIN agg ON agg.user_id = u.id LEFT JOIN ch ON ch.user_id = u.id
				WHERE COALESCE(agg.post_score,0) + COALESCE(ch.done,0) > 0
				ORDER BY score DESC, u.nickname LIMIT :limit""".formatted(AGG_SCORE, AGG_JOIN, sinceCond, sinceCh);
		Map<String, Object> params = new HashMap<>();
		params.put("limit", Math.max(1, Math.min(limit, 50)));
		if (since != null) {
			params.put("since", since);
		}
		List<UserRank> rows = jdbc.sql(sql)
			.params(params)
			.query((rs, n) -> new UserRank(n + 1, rs.getString("id"), rs.getString("nickname"),
					rs.getString("bio") == null ? "" : rs.getString("bio"), rs.getInt("score"), rs.getLong("posts"),
					rs.getLong("likes"), rs.getLong("challenges_done"), rs.getString("id").equals(me)))
			.list();
		return rows;
	}

	public Profile profile(String userId, String me) {
		record U(String id, String nickname, String bio, OffsetDateTime createdAt) {
		}
		U u = jdbc.sql("SELECT id, nickname, bio, created_at FROM users WHERE id = :u")
			.param("u", userId)
			.query((rs, n) -> new U(rs.getString("id"), rs.getString("nickname"), rs.getString("bio"),
					PostQueryService.ts(rs, "created_at")))
			.optional()
			.orElseThrow(() -> ApiException.notFound("사용자를 찾을 수 없어요."));
		ProfileStats stats = jdbc.sql("""
				SELECT (SELECT COUNT(*) FROM posts WHERE user_id = :u AND NOT anonymous) AS posts,
				       (SELECT COUNT(*) FROM comments WHERE user_id = :u AND NOT deleted) AS comments,
				       (SELECT COUNT(*) FROM challenge_joins WHERE user_id = :u AND status = 'done') AS challenges_done""")
			.param("u", userId)
			.query((rs, n) -> new ProfileStats(rs.getLong("posts"), rs.getLong("comments"), rs.getLong("challenges_done")))
			.single();
		UserRank rank = users(me, "all", 50).stream().filter(r -> r.id().equals(userId)).findFirst().orElse(null);
		return new Profile(u.id(), u.nickname(), u.bio() == null ? "" : u.bio(), u.createdAt(), stats,
				rank == null ? 0 : rank.score(), rank == null ? null : rank.rank(), userId.equals(me));
	}

}
