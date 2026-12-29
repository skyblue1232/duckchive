package com.duckchive.core;

import static org.assertj.core.api.Assertions.assertThat;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.Callable;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.atomic.AtomicInteger;

import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.Test;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.transaction.support.TransactionTemplate;

import com.duckchive.core.support.IntegrationTest;
import com.duckchive.core.support.TestApi;

/**
 * 동시 요청에서 반응 수가 틀어지지 않는지 — 흔한 단순 구현 2가지(비교군)와 이 서비스 구현을 같은 DB 에서 비교한다.
 * 결과 수치는 build/ops-results/concurrency.json 으로 남겨 docs/ops 차트에 쓴다.
 *
 * <ul>
 * <li>비교군 A: 글에 like_count 컬럼을 두고 '읽고 → +1 → 쓰기' (lost update)</li>
 * <li>비교군 B: '있나 확인 → 없으면 INSERT' 토글 (같은 사람이 연타하면 중복 키 오류 = 500)</li>
 * <li>이 서비스: 반응 행 (post_id,user_id) PK + DELETE → INSERT … ON CONFLICT DO NOTHING, 수는 COUNT 로 계산</li>
 * </ul>
 */
class ConcurrencyTest extends IntegrationTest {

	static final int USERS = 100;
	static final int CLICKS = 20;
	static final Map<String, Object> RESULTS = new LinkedHashMap<>();

	@Autowired
	JdbcClient jdbc;

	@Autowired
	TransactionTemplate tx;

	@Test
	void naiveReadModifyWriteCounterLosesUpdates() throws Exception {
		jdbc.sql("CREATE TABLE IF NOT EXISTS naive_counter (id INT PRIMARY KEY, like_count INT NOT NULL)").update();
		jdbc.sql("DELETE FROM naive_counter").update();
		jdbc.sql("INSERT INTO naive_counter VALUES (1, 0)").update();
		AtomicInteger errors = new AtomicInteger();
		runConcurrently(USERS, i -> {
			tx.executeWithoutResult(s -> {
				int n = jdbc.sql("SELECT like_count FROM naive_counter WHERE id = 1").query(Integer.class).single();
				sleepQuietly(2); // 실제 서비스의 로직·네트워크 지연 자리
				jdbc.sql("UPDATE naive_counter SET like_count = :n WHERE id = 1").param("n", n + 1).update();
			});
			return 200;
		}, errors);
		int finalCount = jdbc.sql("SELECT like_count FROM naive_counter WHERE id = 1").query(Integer.class).single();
		RESULTS.put("naive_counter", Map.of("requests", USERS, "expected", USERS, "final", finalCount, "errors", errors.get()));
		assertThat(finalCount).as("비교군은 갱신을 잃는다").isLessThan(USERS);
	}

	@Test
	void naiveCheckThenInsertToggleThrowsOnDoubleClick() throws Exception {
		TestApi owner = signup();
		long pid = owner.post("/api/community/posts", Map.of("board_id", "free", "title", "연타", "body", "b")).json()
			.path("id").asLong();
		String uid = userId(signup());
		AtomicInteger errors = new AtomicInteger();
		runConcurrently(CLICKS, i -> {
			tx.executeWithoutResult(s -> {
				long exists = jdbc.sql("SELECT COUNT(*) FROM post_likes WHERE post_id = :p AND user_id = :u")
					.param("p", pid).param("u", uid).query(Long.class).single();
				sleepQuietly(2);
				if (exists == 0) {
					jdbc.sql("INSERT INTO post_likes(post_id, user_id, created_at) VALUES (:p, :u, now())")
						.param("p", pid).param("u", uid).update();
				}
				else {
					jdbc.sql("DELETE FROM post_likes WHERE post_id = :p AND user_id = :u").param("p", pid).param("u", uid).update();
				}
			});
			return 200;
		}, errors);
		RESULTS.put("naive_toggle", Map.of("requests", CLICKS, "errors", errors.get()));
		assertThat(errors.get()).as("비교군은 중복 키 오류가 난다").isGreaterThan(0);
	}

	@Test
	void manyUsersLikingAtOnceAreAllCounted() throws Exception {
		TestApi owner = signup();
		long pid = owner.post("/api/community/posts", Map.of("board_id", "free", "title", "동시 공감", "body", "b")).json()
			.path("id").asLong();
		List<TestApi> users = signupMany(USERS);
		AtomicInteger errors = new AtomicInteger();
		List<Integer> codes = runConcurrently(USERS, i -> users.get(i).post("/api/community/posts/" + pid + "/like", null).status(),
				errors);
		long likes = owner.get("/api/community/posts/" + pid).json().path("post").path("counts").path("likes").asLong();
		long server5xx = codes.stream().filter(c -> c >= 500).count();
		RESULTS.put("service_likes", Map.of("requests", USERS, "expected", USERS, "final", likes, "errors",
				errors.get() + server5xx));
		assertThat(server5xx).isZero();
		assertThat(likes).isEqualTo(USERS);
	}

	@Test
	void sameUserDoubleClickNeverFailsAndStaysConsistent() throws Exception {
		TestApi owner = signup();
		long pid = owner.post("/api/community/posts", Map.of("board_id", "free", "title", "연타2", "body", "b")).json()
			.path("id").asLong();
		TestApi clicker = signup();
		AtomicInteger errors = new AtomicInteger();
		List<Integer> codes = runConcurrently(CLICKS, i -> clicker.post("/api/community/posts/" + pid + "/like", null).status(),
				errors);
		long server5xx = codes.stream().filter(c -> c >= 500).count();
		var post = clicker.get("/api/community/posts/" + pid).json().path("post");
		long likes = post.path("counts").path("likes").asLong();
		boolean liked = post.path("me").path("liked").asBoolean();
		RESULTS.put("service_toggle", Map.of("requests", CLICKS, "errors", errors.get() + server5xx, "final", likes));
		assertThat(server5xx).isZero();
		assertThat(likes).isBetween(0L, 1L);
		assertThat(liked).isEqualTo(likes == 1);
	}

	@Test
	void concurrentChallengeJoinsAndCommentsAreCounted() throws Exception {
		TestApi owner = signup();
		long pid = owner.post("/api/community/posts", Map.of("board_id", "challenge", "title", "동시 참여", "body", "b", "payload",
				Map.of("goal", "다 같이"))).json().path("id").asLong();
		List<TestApi> users = signupMany(30);
		AtomicInteger errors = new AtomicInteger();
		runConcurrently(30, i -> users.get(i).post("/api/community/posts/" + pid + "/challenge", Map.of("status", "joined")).status(),
				errors);
		runConcurrently(30, i -> users.get(i).post("/api/community/posts/" + pid + "/comments", Map.of("body", "댓글 " + i)).status(),
				errors);
		var counts = owner.get("/api/community/posts/" + pid).json().path("post").path("counts");
		assertThat(errors.get()).isZero();
		assertThat(counts.path("joins").asInt()).isEqualTo(30);
		assertThat(counts.path("comments").asInt()).isEqualTo(30);
	}

	@AfterAll
	static void writeResults() throws Exception {
		Path out = Path.of("build", "ops-results", "concurrency.json");
		Files.createDirectories(out.getParent());
		Files.writeString(out, TestApi.JSON.writerWithDefaultPrettyPrinter().writeValueAsString(RESULTS));
	}

	// ---- 도우미 ----

	interface Task {

		int run(int i) throws Exception;

	}

	/** n 개 작업을 출발선(CountDownLatch)에 세웠다가 동시에 출발시킨다. 예외는 errors 로 센다. */
	static List<Integer> runConcurrently(int n, Task task, AtomicInteger errors) throws Exception {
		ExecutorService pool = Executors.newFixedThreadPool(Math.min(n, 50));
		CountDownLatch ready = new CountDownLatch(Math.min(n, 50));
		CountDownLatch go = new CountDownLatch(1);
		List<Future<Integer>> fs = new ArrayList<>();
		for (int i = 0; i < n; i++) {
			final int idx = i;
			Callable<Integer> c = () -> {
				ready.countDown();
				go.await();
				try {
					return task.run(idx);
				}
				catch (Exception e) {
					errors.incrementAndGet();
					return -1;
				}
			};
			fs.add(pool.submit(c));
		}
		ready.await();
		go.countDown();
		List<Integer> codes = new ArrayList<>();
		for (Future<Integer> f : fs) {
			codes.add(f.get());
		}
		pool.shutdown();
		return codes;
	}

	private List<TestApi> signupMany(int n) throws Exception {
		ExecutorService pool = Executors.newFixedThreadPool(16);
		List<Future<TestApi>> fs = new ArrayList<>();
		for (int i = 0; i < n; i++) {
			fs.add(pool.submit(this::signup));
		}
		List<TestApi> out = new ArrayList<>();
		for (Future<TestApi> f : fs) {
			out.add(f.get());
		}
		pool.shutdown();
		return out;
	}

	private static void sleepQuietly(long ms) {
		try {
			Thread.sleep(ms);
		}
		catch (InterruptedException e) {
			Thread.currentThread().interrupt();
		}
	}

}
