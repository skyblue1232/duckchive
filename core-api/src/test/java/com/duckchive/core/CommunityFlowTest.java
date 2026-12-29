package com.duckchive.core;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

import tools.jackson.databind.JsonNode;

import org.junit.jupiter.api.Test;

import com.duckchive.core.support.IntegrationTest;
import com.duckchive.core.support.TestApi;

/** backend/tests/test_community.py 의 커뮤니티 시나리오를 그대로 옮긴 계약 테스트 (응답 형식 호환 확인). */
class CommunityFlowTest extends IntegrationTest {

	@Test
	void writeRequiresLoginAndGuestSeesBoardsOnly() {
		assertThat(guest.post("/api/community/posts", Map.of("board_id", "free", "title", "t", "body", "b")).status())
			.isEqualTo(401);
		TestApi.Res boards = guest.get("/api/community/boards");
		assertThat(boards.status()).isEqualTo(200);
		assertThat(boards.json().path("locked").asBoolean()).isTrue();
		assertThat(boards.json().path("boards").get(0).path("latest").size()).isZero();
		TestApi.Res list = guest.get("/api/community/posts");
		assertThat(list.status()).isEqualTo(401);
		assertThat(list.detail()).contains("회원 전용");
	}

	@Test
	void boardsAndTypedSummaryBoxes() {
		TestApi me = signup();
		List<String> ids = new ArrayList<>();
		me.get("/api/community/boards").json().path("boards").forEach(b -> ids.add(b.path("id").asString()));
		assertThat(ids).containsExactly("course", "tour", "challenge", "dukku", "free");
		JsonNode feed = me.get("/api/community/posts?limit=50").json().path("posts");
		Map<String, JsonNode> byType = new java.util.HashMap<>();
		feed.forEach(p -> byType.putIfAbsent(p.path("type").asString(), p));
		assertThat(byType.get("course").path("courses").get(0).has("mission_count")).isTrue();
		assertThat(byType.get("challenge").path("payload").has("goal")).isTrue();
		assertThat(byType.get("place").path("payload").has("tour_type_label")).isTrue();
		assertThat(byType.get("dukku").path("payload").has("kind_label")).isTrue();
		JsonNode anon = null;
		for (JsonNode p : feed) {
			if (p.path("author").path("anonymous").asBoolean()) {
				anon = p;
				break;
			}
		}
		assertThat(anon).isNotNull();
		assertThat(anon.path("author").path("id").isNull()).isTrue();
		assertThat(anon.path("author").path("nickname").asString()).isEqualTo("익명");
	}

	@Test
	void coursePostRequiresCourseAndChallengeRequiresGoal() {
		TestApi h = signup();
		TestApi.Res r = h.post("/api/community/posts", Map.of("board_id", "course", "title", "자랑", "body", "본문"));
		assertThat(r.status()).isEqualTo(400);
		assertThat(r.detail()).contains("코스");
		assertThat(h.post("/api/community/posts", Map.of("board_id", "challenge", "title", "챌", "body", "b", "payload", Map.of()))
			.status()).isEqualTo(400);
		r = h.post("/api/community/posts", Map.of("board_id", "challenge", "title", "정상 라면", "body", "가자", "payload",
				Map.of("goal", "정상 가서 라면 먹기", "difficulty", 9, "rules", List.of("a", "", "b"))));
		assertThat(r.status()).isEqualTo(201);
		assertThat(r.json().path("payload").path("difficulty").asInt()).isEqualTo(3);
		assertThat(r.json().path("payload").path("rules").toString()).isEqualTo("[\"a\",\"b\"]");
		// 없는 코스를 붙이면 404, 있는 코스는 미니 박스로 붙는다
		assertThat(h.post("/api/community/posts", Map.of("board_id", "course", "title", "t", "body", "b", "course_ids",
				List.of("course-missing-1"))).status()).isEqualTo(404);
		r = h.post("/api/community/posts", Map.of("board_id", "course", "title", "t", "body", "b", "course_ids",
				List.of("course-new-1")));
		assertThat(r.status()).isEqualTo(201);
		assertThat(r.json().path("courses").get(0).path("id").asString()).isEqualTo("course-new-1");
	}

	@Test
	void paginationLatestAndPopular() {
		TestApi h = signup();
		JsonNode first = h.get("/api/community/posts?limit=5").json();
		assertThat(first.path("posts").size()).isEqualTo(5);
		long before = first.path("next").path("before").asLong();
		JsonNode second = h.get("/api/community/posts?limit=5&before=" + before).json();
		Set<Long> a = new HashSet<>();
		first.path("posts").forEach(p -> a.add(p.path("id").asLong()));
		second.path("posts").forEach(p -> assertThat(a).doesNotContain(p.path("id").asLong()));
		List<Integer> scores = new ArrayList<>();
		h.get("/api/community/posts?sort=popular&limit=50").json().path("posts").forEach(p -> scores.add(p.path("score").asInt()));
		assertThat(scores).isSortedAccordingTo((x, y) -> Integer.compare(y, x));
	}

	@Test
	void etaStyleAnonymousCommentsAndReplies() {
		TestApi author = signup();
		TestApi ra = signup();
		TestApi rb = signup();
		long pid = author.post("/api/community/posts", Map.of("board_id", "free", "title", "질문", "body", "본문"))
			.json().path("id").asLong();
		String base = "/api/community/posts/" + pid + "/comments";
		long c1 = ra.post(base, Map.of("body", "첫 댓글")).json().path("id").asLong();
		rb.post(base, Map.of("body", "둘째"));
		ra.post(base, Map.of("body", "다시 나"));
		long reply = author.post(base, Map.of("body", "답글", "parent_id", c1)).json().path("id").asLong();
		TestApi.Res named = rb.post(base, Map.of("body", "실명", "anonymous", false));
		JsonNode cs = ra.get(base).json().path("comments");
		List<String> nicks = new ArrayList<>();
		cs.forEach(c -> nicks.add(c.path("author").path("nickname").asString()));
		assertThat(nicks.subList(0, 3)).containsExactly("익명1", "익명2", "익명1");
		assertThat(cs.get(3).path("author").path("anonymous").asBoolean()).isFalse();
		assertThat(cs.get(0).path("replies").get(0).path("id").asLong()).isEqualTo(reply);
		assertThat(cs.get(0).path("replies").get(0).path("author").path("nickname").asString()).isEqualTo("익명(글쓴이)");
		assertThat(cs.get(0).path("author").path("is_me").asBoolean()).isTrue();
		assertThat(cs.get(1).path("author").path("is_me").asBoolean()).isFalse();

		assertThat(rb.delete("/api/community/comments/" + c1).status()).isEqualTo(403);
		assertThat(ra.delete("/api/community/comments/" + c1).status()).isEqualTo(204);
		assertThat(rb.delete("/api/community/comments/" + named.json().path("id").asLong()).status()).isEqualTo(204);
		cs = ra.get(base).json().path("comments");
		assertThat(cs.get(0).path("deleted").asBoolean()).isTrue();
		assertThat(cs.get(0).path("replies").size()).isEqualTo(1);
		assertThat(cs.size()).isEqualTo(3);
		assertThat(ra.get("/api/community/posts/" + pid).json().path("post").path("counts").path("comments").asInt()).isEqualTo(3);
	}

	@Test
	void saveCoursePostLinksSavedCoursesAndBulkAddRemove() {
		TestApi h = signup();
		JsonNode post = null;
		for (JsonNode p : h.get("/api/community/posts?board=course&limit=50").json().path("posts")) {
			if (p.path("courses").size() >= 2) {
				post = p;
				break;
			}
		}
		assertThat(post).as("코스 2개 이상 붙은 시드 글").isNotNull();
		long pid = post.path("id").asLong();
		JsonNode saved = h.post("/api/community/posts/" + pid + "/save", null).json();
		assertThat(saved.path("me").path("saved").asBoolean()).isTrue();
		saved.path("courses").forEach(c -> assertThat(c.path("saved").asBoolean()).isTrue());
		JsonNode mine = h.get("/api/community/saved-courses").json().path("courses");
		assertThat(mine.size()).isEqualTo(post.path("courses").size());
		assertThat(mine.get(0).path("source_post").path("id").asLong()).isEqualTo(pid);

		JsonNode cc = h.get("/api/community/courses").json().path("courses");
		List<String> pick = new ArrayList<>();
		for (int i = 0; i < Math.min(4, cc.size()); i++) {
			assertThat(cc.get(i).has("mission_count")).isTrue();
			pick.add(cc.get(i).path("id").asString());
		}
		JsonNode r = h.post("/api/community/saved-courses", Map.of("course_ids", pick)).json();
		assertThat(r.path("added").asInt() + r.path("skipped").asInt()).isEqualTo(pick.size());
		int total = r.path("courses").size();

		List<String> postCourses = new ArrayList<>();
		post.path("courses").forEach(c -> postCourses.add(c.path("id").asString()));
		r = h.post("/api/community/saved-courses/remove", Map.of("course_ids", postCourses)).json();
		assertThat(r.path("removed").asInt()).isEqualTo(postCourses.size());
		assertThat(r.path("courses").size()).isEqualTo(total - postCourses.size());
		assertThat(h.get("/api/community/posts/" + pid).json().path("post").path("me").path("saved").asBoolean()).isFalse();
		assertThat(h.post("/api/community/saved-courses", Map.of("course_ids", List.of("nope"))).status()).isEqualTo(404);
	}

	@Test
	void likeChallengeAndRankingOrder() {
		TestApi h = signup();
		String myId = userId(h);
		JsonNode ch = h.get("/api/community/posts?board=challenge").json().path("posts").get(0);
		long id = ch.path("id").asLong();
		// 상세를 열면 조회 수가 올라 점수가 바뀔 수 있으니 목록 점수 기준으로 비교 (좋아요/참여는 상세를 열지 않음)
		int before = ch.path("score").asInt();
		JsonNode p = h.post("/api/community/posts/" + id + "/like", null).json();
		assertThat(p.path("me").path("liked").asBoolean()).isTrue();
		assertThat(p.path("score").asInt()).isEqualTo(before + 3);
		p = h.post("/api/community/posts/" + id + "/challenge", Map.of("status", "done")).json();
		assertThat(p.path("me").path("joined").asString()).isEqualTo("done");
		assertThat(p.path("score").asInt()).isEqualTo(before + 3 + 3 + 5);
		p = h.post("/api/community/posts/" + id + "/like", null).json();
		assertThat(p.path("me").path("liked").asBoolean()).isFalse();
		long free = h.get("/api/community/posts?board=free").json().path("posts").get(0).path("id").asLong();
		assertThat(h.post("/api/community/posts/" + free + "/challenge", Map.of("status", "joined")).status()).isEqualTo(400);

		for (String period : List.of("week", "all")) {
			JsonNode rp = h.get("/api/community/ranking?scope=posts&period=" + period).json().path("posts");
			List<Integer> s = new ArrayList<>();
			for (int i = 0; i < rp.size(); i++) {
				assertThat(rp.get(i).path("rank").asInt()).isEqualTo(i + 1);
				s.add(rp.get(i).path("score").asInt());
			}
			assertThat(s).isSortedAccordingTo((x, y) -> Integer.compare(y, x));
		}
		JsonNode ru = h.get("/api/community/ranking?scope=users&period=all").json().path("users");
		JsonNode mine = null;
		for (JsonNode u : ru) {
			if (u.path("id").asString().equals(myId)) {
				mine = u;
			}
		}
		assertThat(mine).isNotNull();
		assertThat(mine.path("is_me").asBoolean()).isTrue();
		assertThat(mine.path("challenges_done").asInt()).isEqualTo(1);
		assertThat(mine.path("score").asInt()).isEqualTo(5);
	}

	@Test
	void onlyAuthorCanEditOrDelete() {
		TestApi owner = signup();
		TestApi other = signup();
		long pid = owner.post("/api/community/posts", Map.of("board_id", "free", "title", "t", "body", "b")).json().path("id").asLong();
		assertThat(other.patch("/api/community/posts/" + pid, Map.of("title", "x")).status()).isEqualTo(403);
		assertThat(owner.patch("/api/community/posts/" + pid, Map.of("title", "새 제목")).json().path("title").asString())
			.isEqualTo("새 제목");
		assertThat(other.delete("/api/community/posts/" + pid).status()).isEqualTo(403);
		assertThat(owner.delete("/api/community/posts/" + pid).status()).isEqualTo(204);
		assertThat(owner.get("/api/community/posts/" + pid).status()).isEqualTo(404);
	}

	@Test
	void viewCountExcludesAuthorAndProfileWorks() {
		TestApi owner = signup();
		TestApi reader = signup();
		long pid = owner.post("/api/community/posts", Map.of("board_id", "free", "title", "조회", "body", "b")).json().path("id").asLong();
		owner.get("/api/community/posts/" + pid);
		reader.get("/api/community/posts/" + pid);
		reader.get("/api/community/posts/" + pid);
		assertThat(owner.get("/api/community/posts/" + pid).json().path("post").path("views").asInt()).isEqualTo(2);
		JsonNode prof = reader.get("/api/community/users/" + userId(owner)).json();
		assertThat(prof.path("user").path("stats").path("posts").asInt()).isEqualTo(1);
		assertThat(prof.path("posts").get(0).path("id").asLong()).isEqualTo(pid);
	}

	/** AI 서버가 죽어도 커뮤니티 읽기는 된다(코스 박스만 '불러오지 못함'), 쓰기는 503 으로 막는다. */
	@Test
	void agentOutageDegradesReadsAndBlocksCourseWrites() {
		TestApi h = signup();
		catalog.evictAll();
		agent.failing.set(true);
		TestApi.Res list = h.get("/api/community/posts?board=course");
		assertThat(list.status()).isEqualTo(200);
		JsonNode c = list.json().path("posts").get(0).path("courses").get(0);
		assertThat(c.path("unavailable").asBoolean()).isTrue();
		TestApi.Res w = h.post("/api/community/posts", Map.of("board_id", "course", "title", "t", "body", "b", "course_ids",
				List.of("course-x-1")));
		assertThat(w.status()).isEqualTo(503);
		agent.failing.set(false);
	}

}
