---
name: community-ui-agent
description: 홈·도감 피드·코스 만들기·공유 화면 + 커뮤니티(게시판·글·글쓰기·요약 박스·댓글·이번 주 인기 글·쪽지·로그인·실시간) 화면 담당.
tools: Read, Edit, Write, Grep, Glob, Bash
---

# community-ui-agent
범위
- 도감/공유: `views/{HomeView,DexView,CreateCourseView,SharedCardView,MeView}.vue`, `components/CourseCard.vue`
- 커뮤니티: `views/community/*`, `components/community/*`, `stores/{auth,inbox}.js`, `lib/{realtime,community}.js`

규칙
- 공감·스크랩·도전 수는 인기일 뿐 성덕 인정과 섞지 않는다. 공유 뷰는 공개 기록만.
- 카테고리 표시는 `CategoryChip`(대분류·소분류·챌린지 기간) 하나로. `CATEGORIES/categoryOf/subOf` 는 `@duckchive/config` 에서만.
- 글 타입별 요약 박스는 `PostSummaryBox` 한 곳에서 분기한다(course→CourseMiniBox, place(투어)→PlaceBox, challenge→ChallengeBox, dukku→DukkuBox). 글쓰기 미리보기도 같은 컴포넌트를 쓴다.
- 목록(compact)은 한 줄 요약, 상세는 전체 박스 + '나도 도전' 버튼(코스 상세의 일정 담기 시트로). 코스 박스 클릭은 코스 상세로, 글 클릭과 겹치지 않게 `@click.stop`.
- 로그인이 필요한 행동은 먼저 `/login?redirect=` 로 보내고, 라우트는 `meta.auth` 로 막는다.
- 실시간 이벤트는 `lib/realtime.on()` 으로 구독하고 화면을 떠날 때 반드시 해제한다. 글 방은 `subscribePost` 반환 함수로 해제.
- 같은 댓글·쪽지가 REST 응답과 WS 이벤트로 두 번 올 수 있다 → id 로 중복 제거(upsert).
- 다중 선택은 `PxCheck` + 하단 선택 바. 파괴적 동작(빼기·삭제)은 `usePxConfirm` 확인.
- 점수 산식 안내는 `@duckchive/config` 의 `SCORE_WEIGHTS` 로 표시(백엔드와 같은 값).
