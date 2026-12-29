package com.duckchive.core.community;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 게시판과 글 종류별 분류 라벨. 값은 AI 서버 {@code backend/app/domain/categories.py} 의 TAXONOMY 와 같다
 * (바꿀 때 두 곳을 같이 바꾼다 — {@code BoardsParityTest} 가 다르면 실패한다).
 */
public final class Boards {

	private Boards() {
	}

	public record Board(String id, String name, String postType, String icon, String tone, String description, int sort) {
	}

	public static final List<Board> ALL = List.of(
			new Board("course", "코스", "course", "pin", "yellow", "공연 날 동선·하루 코스·덕질 여행을 자랑하고 담아 가요", 1),
			new Board("tour", "투어", "place", "film", "pink", "생카·성지순례·촬영지·팝업, 그 장소를 나눠요", 2),
			new Board("challenge", "챌린지", "challenge", "mountain", "mint", "당일부터 몇 달·몇 년짜리까지, 덕질 챌린지에 도전해요", 3),
			new Board("dukku", "덕꾸", "dukku", "heart", "coral", "최애 조합 만들어 먹기·손민수·굿즈 꾸미기", 4),
			new Board("free", "자유", "free", "chat", "lavender", "덕질 수다·질문·정보", 5));

	/** 예전 게시판 id → 새 id */
	public static final Map<String, String> LEGACY = Map.of("pilgrim", "tour");

	public static final Map<String, String> WORK_TYPES = ordered("drama", "드라마", "movie", "영화", "mv", "뮤비", "variety", "예능",
			"etc", "기타");

	public static final Map<String, String> TOUR_TYPES = ordered("saengka", "생카 투어", "sungji", "성지순례", "filming", "촬영지",
			"popup", "팝업·전시");

	public static final Map<String, String> DURATIONS = ordered("day", "당일", "week", "한 주", "month", "한 달", "long", "장기");

	public static final Map<String, String> DUKKU_KINDS = ordered("combo", "최애 조합", "sonminsu", "손민수", "deco", "굿즈 꾸미기");

	/** 점수 = 공감×3 + 담기×4 + 댓글×2 + 챌린지 참여×3 + 챌린지 완료×5 + 조회÷10. 이 점수 이상이면 HOT */
	public static final int HOT_SCORE = 40;

	public static final int EXCERPT = 90;

	public static String normalize(String boardId) {
		return boardId == null ? null : LEGACY.getOrDefault(boardId, boardId);
	}

	public static Board find(String boardId) {
		String id = normalize(boardId);
		return ALL.stream().filter(b -> b.id().equals(id)).findFirst().orElse(null);
	}

	private static Map<String, String> ordered(String... kv) {
		Map<String, String> m = new LinkedHashMap<>();
		for (int i = 0; i < kv.length; i += 2) {
			m.put(kv[i], kv[i + 1]);
		}
		return java.util.Collections.unmodifiableMap(m);
	}

}
