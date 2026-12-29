package com.duckchive.core.community;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

import org.springframework.http.HttpStatus;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import com.duckchive.core.auth.CurrentUser;
import com.duckchive.core.community.Views.BoardView;
import com.duckchive.core.community.Views.PostPage;
import com.duckchive.core.community.Views.PostView;
import com.duckchive.core.config.AppProperties;

/**
 * 커뮤니티 API. 읽기는 MEMBER_ONLY 설정에 따라, 쓰기·반응은 로그인 필수 ({@link com.duckchive.core.config.SecurityConfig}).
 * 응답 형식은 docs/api-spec.md 의 FastAPI 시절과 같다.
 */
@RestController
@RequestMapping("/api/community")
@Validated
public class CommunityController {

	private final PostQueryService query;
	private final PostCommandService command;
	private final CommentQueryService comments;
	private final RankingService ranking;
	private final LibraryService library;
	private final boolean memberOnly;

	public CommunityController(PostQueryService query, PostCommandService command, CommentQueryService comments,
			RankingService ranking, LibraryService library, AppProperties props) {
		this.query = query;
		this.command = command;
		this.comments = comments;
		this.ranking = ranking;
		this.library = library;
		this.memberOnly = props.auth().memberOnly();
	}

	public record PostCreate(@NotNull String boardId, @NotNull @Size(min = 1, max = 60) String title,
			@NotNull @Size(min = 1, max = 3000) String body, Map<String, Object> payload,
			@Size(max = 5) List<String> courseIds, Boolean anonymous) {
		// Jackson 3 는 빠진 primitive 를 오류로 본다 → 선택 값은 박싱 타입
	}

	public record PostPatch(@Size(min = 1, max = 60) String title, @Size(min = 1, max = 3000) String body,
			Map<String, Object> payload, @Size(max = 5) List<String> courseIds) {
	}

	public record CommentIn(@NotNull @Size(min = 1, max = 500) String body, Long parentId, Boolean anonymous) {
	}

	public record ChallengeIn(@Pattern(regexp = "joined|done") String status) {
	}

	public record SavedCoursesIn(@NotNull @Size(min = 1, max = 50) List<String> courseIds, Long sourcePostId) {
	}

	/** 게스트도 게시판 이름·글 수는 볼 수 있다. 글 제목은 회원만(MEMBER_ONLY). */
	@GetMapping("/boards")
	public Map<String, Object> boards() {
		String me = CurrentUser.idOrNull();
		List<BoardView> out = query.boards();
		boolean locked = memberOnly && me == null;
		if (locked) {
			out = out.stream()
				.map(b -> new BoardView(b.id(), b.name(), b.postType(), b.icon(), b.tone(), b.description(), b.sort(),
						List.of(), b.total()))
				.toList();
		}
		Map<String, Object> res = new LinkedHashMap<>();
		res.put("boards", out);
		res.put("hot_score", Boards.HOT_SCORE);
		res.put("locked", locked);
		return res;
	}

	@GetMapping("/posts")
	public PostPage posts(@RequestParam(required = false) String board,
			@RequestParam(defaultValue = "latest") @Pattern(regexp = "latest|popular") String sort,
			@RequestParam(required = false) String q, @RequestParam(required = false) String author,
			@RequestParam(defaultValue = "false") boolean hot, @RequestParam(required = false) Long before,
			@RequestParam(defaultValue = "0") @Min(0) int offset,
			@RequestParam(defaultValue = "20") @Min(1) @Max(50) int limit) {
		return query.list(CurrentUser.idOrNull(), board, sort, q, author, before, limit, hot, offset);
	}

	@PostMapping("/posts")
	@ResponseStatus(HttpStatus.CREATED)
	public PostView create(@Valid @RequestBody PostCreate body) {
		String me = CurrentUser.require();
		long id = command.create(me, body.boardId(), body.title(), body.body(), body.payload(), body.courseIds(),
				Boolean.TRUE.equals(body.anonymous()));
		return query.get(id, me);
	}

	/** 상세 + 댓글. 조회 수 +1 (본인 제외). */
	@GetMapping("/posts/{postId}")
	public Map<String, Object> post(@PathVariable long postId) {
		String me = CurrentUser.idOrNull();
		command.countView(postId, me);
		return Map.of("post", query.get(postId, me), "comments", comments.list(postId, me));
	}

	@PatchMapping("/posts/{postId}")
	public PostView patch(@PathVariable long postId, @Valid @RequestBody PostPatch body) {
		String me = CurrentUser.require();
		command.update(postId, me, body.title(), body.body(), body.payload(), body.courseIds());
		return query.get(postId, me);
	}

	@DeleteMapping("/posts/{postId}")
	@ResponseStatus(HttpStatus.NO_CONTENT)
	public void delete(@PathVariable long postId) {
		command.delete(postId, CurrentUser.require());
	}

	@PostMapping("/posts/{postId}/like")
	public PostView like(@PathVariable long postId) {
		String me = CurrentUser.require();
		command.toggleLike(postId, me);
		return query.get(postId, me);
	}

	@PostMapping("/posts/{postId}/save")
	public PostView save(@PathVariable long postId) {
		String me = CurrentUser.require();
		command.toggleSave(postId, me);
		return query.get(postId, me);
	}

	@PostMapping("/posts/{postId}/challenge")
	public PostView challenge(@PathVariable long postId, @Valid @RequestBody ChallengeIn body) {
		String me = CurrentUser.require();
		command.setChallenge(postId, me, body.status());
		return query.get(postId, me);
	}

	@GetMapping("/posts/{postId}/comments")
	public Map<String, Object> comments(@PathVariable long postId) {
		return Map.of("comments", comments.list(postId, CurrentUser.idOrNull()));
	}

	@PostMapping("/posts/{postId}/comments")
	@ResponseStatus(HttpStatus.CREATED)
	public Views.CommentView addComment(@PathVariable long postId, @Valid @RequestBody CommentIn body) {
		String me = CurrentUser.require();
		boolean anonymous = body.anonymous() == null || body.anonymous();
		long id = command.addComment(postId, me, body.body(), body.parentId(), anonymous);
		return comments.one(postId, id, me);
	}

	@DeleteMapping("/comments/{commentId}")
	@ResponseStatus(HttpStatus.NO_CONTENT)
	public void deleteComment(@PathVariable long commentId) {
		command.deleteComment(commentId, CurrentUser.require());
	}

	/** 점수 높은 순 랭킹. posts: 글 점수 / users: 성덕 점수(글 점수 합 + 챌린지 완료×5) */
	@GetMapping("/ranking")
	public Map<String, Object> ranking(@RequestParam(defaultValue = "posts") @Pattern(regexp = "posts|users") String scope,
			@RequestParam(defaultValue = "week") @Pattern(regexp = "week|month|all") String period,
			@RequestParam(required = false) String board,
			@RequestParam(defaultValue = "20") @Min(1) @Max(50) int limit) {
		String me = CurrentUser.idOrNull();
		Map<String, Object> res = new LinkedHashMap<>();
		res.put("scope", scope);
		res.put("period", period);
		if ("users".equals(scope)) {
			res.put("users", ranking.users(me, period, limit));
		}
		else {
			res.put("posts", ranking.posts(me, period, board, limit));
		}
		return res;
	}

	@GetMapping("/users/{userId}")
	public Map<String, Object> profile(@PathVariable String userId) {
		String me = CurrentUser.idOrNull();
		return Map.of("user", ranking.profile(userId, me),
				"posts", query.list(me, null, "latest", null, userId, null, 20, false, 0).posts());
	}

	// ---- 코스 담기 ----------------------------------------------------------------

	/** 커뮤니티 글에 붙은 '코스만' 모아 보기 (여러 개 골라 담기 화면). */
	@GetMapping("/courses")
	public Map<String, Object> communityCourses(@RequestParam(required = false) String q,
			@RequestParam(defaultValue = "popular") @Pattern(regexp = "popular|latest") String sort) {
		return Map.of("courses", library.communityCourses(CurrentUser.idOrNull(), q, sort, 40));
	}

	@GetMapping("/saved-courses")
	public Map<String, Object> saved() {
		return Map.of("courses", library.saved(CurrentUser.require()));
	}

	@PostMapping("/saved-courses")
	public LibraryService.AddResult addSaved(@Valid @RequestBody SavedCoursesIn body) {
		String me = CurrentUser.require();
		int unique = (int) body.courseIds().stream().distinct().count();
		int added = library.add(me, body.courseIds(), body.sourcePostId());
		return new LibraryService.AddResult(added, unique - added, library.saved(me));
	}

	/** 여러 개 골라 한 번에 빼기 (DELETE 본문 대신 POST — 프록시 호환). */
	@PostMapping("/saved-courses/remove")
	public LibraryService.RemoveResult removeSaved(@Valid @RequestBody SavedCoursesIn body) {
		String me = CurrentUser.require();
		int removed = library.remove(me, body.courseIds());
		return new LibraryService.RemoveResult(removed, library.saved(me));
	}

}
