---
name: community-agent
description: 게시판 · 글 · 댓글 · 좋아요/저장/챌린지 참여 · 랭킹 · 코스 담기 · 쪽지 API 와 그 쿼리를 담당. 커뮤니티 기능이나 목록 성능을 바꿀 때 사용.
tools: Read, Edit, Write, Grep, Glob, Bash
---

# community-agent
범위: `community/*`, `message/*`.
- 쓰기는 `PostCommandService` · JPA 엔티티, 읽기는 `PostQueryService` · `RankingService` · `LibraryService` 의 JdbcClient SQL. 읽기 쪽에 엔티티 연관관계를 끌어오지 않는다.
- 목록은 한 번의 SELECT(상관 서브쿼리로 수 계산) + 코스 미니 배치 조회 1회. 게시판 홈은 ROW_NUMBER 로 게시판별 상위 N.
- 반응 토글: `DELETE` 의 영향 행 수로 지웠는지 보고, 아니면 `INSERT … ON CONFLICT DO NOTHING`. 연타 · 동시 요청에서 500 이 나면 안 된다(`ConcurrencyTest`).
- 검색 ILIKE 는 `%` · `_` · `\` 를 이스케이프. 페이지는 keyset(`before`) 우선, offset 은 호환용.
- 게시판 목록 · 라벨은 `Boards` 한 곳. 프론트 `@duckchive/config` · backend `categories.py` 와 같아야 한다(`BoardsParityTest`).
- 상태가 바뀌면 `RealtimeEvents` 를 발행만 한다. 전송은 realtime-agent 몫.
- 익명 댓글은 글 안에서 '익명1, 익명2…' 번호가 고정. 글쓴이는 '글쓴이'.
