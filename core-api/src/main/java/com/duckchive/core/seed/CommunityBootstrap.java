package com.duckchive.core.seed;

import java.io.InputStream;
import java.time.Duration;
import java.time.OffsetDateTime;
import java.util.List;
import java.util.Map;

import tools.jackson.databind.JsonNode;
import tools.jackson.databind.ObjectMapper;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.core.io.Resource;
import org.springframework.core.io.ResourceLoader;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import com.duckchive.core.auth.LegacyPbkdf2PasswordEncoder;
import com.duckchive.core.common.Times;
import com.duckchive.core.community.Boards;
import com.duckchive.core.config.AppProperties;

/**
 * 시작할 때: ① 게시판 upsert ② 회원이 하나도 없으면 커뮤니티 데이터 가져오기.
 *
 * <p>가져오는 파일은 {@code backend/scripts/export_community.py} 가 FastAPI SQLite 에서 뽑은 JSON 이다.
 * 같은 도구로 운영 데이터도 옮길 수 있다 — 비밀번호 해시는 그대로 옮기고({pbkdf2-legacy}), 로그인할 때 BCrypt 로 바뀐다.
 * 시연용 시드는 시간을 '지금' 기준으로 당겨 와서(shift) 주간 랭킹이 비지 않게 한다.
 */
@Component
public class CommunityBootstrap implements ApplicationRunner {

	private static final Logger log = LoggerFactory.getLogger(CommunityBootstrap.class);

	private final JdbcClient jdbc;
	private final ObjectMapper json;
	private final ResourceLoader resources;
	private final AppProperties props;

	public CommunityBootstrap(JdbcClient jdbc, ObjectMapper json, ResourceLoader resources, AppProperties props) {
		this.jdbc = jdbc;
		this.json = json;
		this.resources = resources;
		this.props = props;
	}

	@Override
	@Transactional
	public void run(ApplicationArguments args) throws Exception {
		ensureBoards();
		if (!props.seed().enabled()) {
			return;
		}
		long users = jdbc.sql("SELECT COUNT(*) FROM users").query(Long.class).single();
		if (users > 0) {
			return;
		}
		Resource r = resources.getResource(props.seed().location());
		if (!r.exists()) {
			log.info("seed file not found: {}", props.seed().location());
			return;
		}
		try (InputStream in = r.getInputStream()) {
			Stats s = importDump(json.readTree(in), true);
			log.info("community seed imported: {}", s);
		}
	}

	void ensureBoards() {
		for (Boards.Board b : Boards.ALL) {
			jdbc.sql("""
					INSERT INTO boards(id, name, post_type, description, sort) VALUES (:id, :name, :type, :desc, :sort)
					ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name, post_type = EXCLUDED.post_type,
					  description = EXCLUDED.description, sort = EXCLUDED.sort""")
				.param("id", b.id())
				.param("name", b.name())
				.param("type", b.postType())
				.param("desc", b.description())
				.param("sort", b.sort())
				.update();
		}
	}

	public record Stats(int users, int posts, int comments, int reactions, int messages) {
	}

	/** FastAPI 덤프 JSON 을 넣는다. shift=true 면 모든 시각을 (지금 - exported_at) 만큼 당긴다. */
	@Transactional
	public Stats importDump(JsonNode dump, boolean shift) {
		ensureBoards();
		Duration offset = Duration.ZERO;
		if (shift && dump.hasNonNull("exported_at")) {
			offset = Duration.between(OffsetDateTime.parse(dump.get("exported_at").asString()), Times.now());
		}
		final Duration d = offset;
		int u = 0, p = 0, c = 0, rx = 0, m = 0;
		for (JsonNode n : dump.path("users")) {
			u += jdbc.sql("""
					INSERT INTO users(id, username, nickname, password_hash, bio, created_at)
					VALUES (:id, :username, :nickname, :hash, :bio, :t) ON CONFLICT DO NOTHING""")
				.param("id", n.get("id").asString())
				.param("username", n.get("username").asString())
				.param("nickname", n.get("nickname").asString())
				.param("hash", LegacyPbkdf2PasswordEncoder.format(n.get("salt").asString(), n.get("password_hash").asString()))
				.param("bio", n.path("bio").asString(""))
				.param("t", t(n, "created_at", d))
				.update();
		}
		for (JsonNode n : dump.path("posts")) {
			String board = Boards.normalize(n.get("board_id").asString());
			p += jdbc.sql("""
					INSERT INTO posts(id, board_id, user_id, type, title, body, payload, anonymous, views, created_at, updated_at)
					VALUES (:id, :board, :user, :type, :title, :body, :payload, :anon, :views, :c, :u) ON CONFLICT DO NOTHING""")
				.param("id", n.get("id").asLong())
				.param("board", board)
				.param("user", n.get("user_id").asString())
				.param("type", n.get("type").asString())
				.param("title", n.get("title").asString())
				.param("body", n.get("body").asString())
				.param("payload", n.path("payload").asString("{}"))
				.param("anon", n.path("anonymous").asInt(0) != 0)
				.param("views", n.path("views").asInt(0))
				.param("c", t(n, "created_at", d))
				.param("u", t(n, "updated_at", d))
				.update();
		}
		for (JsonNode n : dump.path("post_courses")) {
			jdbc.sql("INSERT INTO post_courses(post_id, course_id, position) VALUES (:p, :c, :i) ON CONFLICT DO NOTHING")
				.param("p", n.get("post_id").asLong())
				.param("c", n.get("course_id").asString())
				.param("i", n.path("position").asInt(0))
				.update();
		}
		for (String table : List.of("post_likes", "post_saves")) {
			for (JsonNode n : dump.path(table)) {
				rx += jdbc.sql("INSERT INTO " + table + "(post_id, user_id, created_at) VALUES (:p, :u, :t) ON CONFLICT DO NOTHING")
					.param("p", n.get("post_id").asLong())
					.param("u", n.get("user_id").asString())
					.param("t", t(n, "created_at", d))
					.update();
			}
		}
		for (JsonNode n : dump.path("challenge_joins")) {
			rx += jdbc.sql("""
					INSERT INTO challenge_joins(post_id, user_id, status, created_at) VALUES (:p, :u, :s, :t)
					ON CONFLICT DO NOTHING""")
				.param("p", n.get("post_id").asLong())
				.param("u", n.get("user_id").asString())
				.param("s", n.path("status").asString("joined"))
				.param("t", t(n, "created_at", d))
				.update();
		}
		for (JsonNode n : dump.path("comments")) {
			c += jdbc.sql("""
					INSERT INTO comments(id, post_id, user_id, parent_id, body, anonymous, deleted, created_at)
					VALUES (:id, :p, :u, :parent, :body, :anon, :del, :t) ON CONFLICT DO NOTHING""")
				.param("id", n.get("id").asLong())
				.param("p", n.get("post_id").asLong())
				.param("u", n.get("user_id").asString())
				.param("parent", n.hasNonNull("parent_id") ? n.get("parent_id").asLong() : null)
				.param("body", n.get("body").asString())
				.param("anon", n.path("anonymous").asInt(0) != 0)
				.param("del", n.path("deleted").asInt(0) != 0)
				.param("t", t(n, "created_at", d))
				.update();
		}
		for (JsonNode n : dump.path("messages")) {
			m += jdbc.sql("""
					INSERT INTO messages(id, sender_id, receiver_id, body, created_at, read_at)
					VALUES (:id, :s, :r, :b, :t, :read) ON CONFLICT DO NOTHING""")
				.param("id", n.get("id").asLong())
				.param("s", n.get("sender_id").asString())
				.param("r", n.get("receiver_id").asString())
				.param("b", n.get("body").asString())
				.param("t", t(n, "created_at", d))
				.param("read", n.hasNonNull("read_at") ? t(n, "read_at", d) : null)
				.update();
		}
		for (JsonNode n : dump.path("saved_courses")) {
			jdbc.sql("""
					INSERT INTO saved_courses(user_id, course_id, source_post_id, created_at) VALUES (:u, :c, :p, :t)
					ON CONFLICT DO NOTHING""")
				.param("u", n.get("user_id").asString())
				.param("c", n.get("course_id").asString())
				.param("p", n.hasNonNull("source_post_id") ? n.get("source_post_id").asLong() : null)
				.param("t", t(n, "created_at", d))
				.update();
		}
		// id 를 그대로 옮겼으니 시퀀스를 최댓값 뒤로 맞춘다 (새 글이 기존 id 와 부딪히지 않게)
		for (Map.Entry<String, String> e : Map.of("posts", "id", "comments", "id", "messages", "id").entrySet()) {
			jdbc.sql("SELECT setval(pg_get_serial_sequence('" + e.getKey() + "', 'id'), COALESCE((SELECT MAX(id) FROM "
					+ e.getKey() + "), 0) + 1, false)").query(Long.class).single();
		}
		return new Stats(u, p, c, rx, m);
	}

	private static OffsetDateTime t(JsonNode n, String field, Duration shift) {
		JsonNode v = n.get(field);
		if (v == null || v.isNull()) {
			return Times.now();
		}
		return OffsetDateTime.parse(v.asString()).plus(shift).withOffsetSameInstant(java.time.ZoneOffset.UTC)
			.truncatedTo(java.time.temporal.ChronoUnit.MICROS);
	}

}
