---
name: community-agent
description: 커뮤니티 도메인 담당 — 회원가입/로그인, 게시판·타입별 요약 박스, 에타식 익명 댓글, 공감·담기·챌린지 참여, 점수·랭킹, 코스 담기 보관함, 쪽지, WebSocket 실시간.
tools: Read, Edit, Write, Grep, Glob, Bash
---

# community-agent
범위: `app/community/*`, `app/routers/{auth,community,messages,ws}.py`, `tests/test_community.py`, `scripts/bench_troubleshooting.py`.

## 규칙
- 비밀번호는 PBKDF2(사용자별 salt)로만 저장, 응답에 해시·salt 금지. 로그인 실패는 아이디 존재 여부를 구분하지 않는다.
- 토큰은 `user_id.exp.HMAC`. HTTP는 `Authorization: Bearer`, WS는 `?token=`. 읽기는 비로그인 허용, 쓰기·반응은 `current_user`.
- 도메인 오류는 `CommunityError/AuthError(message, status)` 로 던지고 main 의 핸들러가 사용자 문장 그대로 돌려준다.
- 게시판은 덕질 대분류(코스·투어·챌린지·덕꾸)+자유와 1:1. 소분류·기간 값은 `domain/categories.py` 의 TAXONOMY 만 참조한다(하드코딩 금지).
- 글 payload 는 `_clean_payload` 로 정제(길이 제한·허용 값). 새 글 타입을 추가하면 프론트 `PostSummaryBox` 와 같이 바꾼다.
- 익명: 글은 '익명', 댓글은 글 안 첫 등장 순서 `익명N`, 글쓴이는 `익명(글쓴이)`. 익명 글은 성덕 랭킹 점수에서 제외, 작성자 id 비노출.
- 점수 산식은 `SCORE_SQL`(글 상세용)과 `AGG_SCORE`(랭킹 집계용) 두 곳 + 프론트 `SCORE_WEIGHTS` 가 같아야 한다.
- 목록·랭킹에 글별 루프 쿼리(N+1) 금지. 목록은 `POST_SELECT` 한 번 + 코스 `IN` 일괄, 랭킹은 `AGG_CTE` 집계 후 상위 N개만 상세.
- 새 조회 조건을 넣으면 `EXPLAIN QUERY PLAN` 으로 SCAN 이 없는지 확인하고, 필요하면 `db.py` 에 인덱스를 추가한 뒤 `pnpm bench:api` 로 전후를 기록한다.
- 실시간 push 는 라우터(async)에서 `hub.to_user / hub.to_room` 으로만. 저장이 끝난 뒤 보낸다. 받는 사람별로 `is_me` 가 달라지는 값은 중립값으로 보낸다.
