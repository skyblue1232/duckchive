# 요구사항 정의서 · 대응표

## 1. 도메인 선택 근거 (2.1)
- **도메인**: K-컬처 덕질 코스 플래너 (공연 전후 생일카페·공개 장소 미션).
- **외부 API 3종**: KOPIS(공연 회차·공연장), 카카오 로컬(장소·좌표), TMAP(보행 시간). 출처·이용 조건은 `api-sources.md`.
- **판단이 필요한 요청**(Tool 결과를 제약과 비교):
  1. "공연 전에 어디까지 갈 수 있어?" — Tool 없이 LLM만 답하면 도보 시간·입장 마감을 지어낸다.
  2. "포토존은 꼭 가고 한 곳만 줄여 줘" — 고정 미션 유지 + 시간 비용 비교.
  3. "이 코스 다음 주에도 할 수 있어?" — 행사 기간·운영 여부를 지어내면 틀린다.
  4. "포토존에서 영상도 찍어도 돼?" — 주최 공지 근거 없이는 답할 수 없다(충돌 시 확인 필요).
- **저장 결과물**: 내 계획(원본 ID, 미션 목록, 방문일, 시작·종료, 생성일시), 미션 기록, 성덕 카드.
- **위험 도메인 여부**: 아님(면책 미적용). 대신 사적 공간·실시간 추적·위험한 인증은 미션 불가 원칙.

## 2. 요구사항 ↔ 구현 위치
| 번호 | 구현 | 검증 |
|---|---|---|
| F3001 | `tools/base.py` registry·ToolSpec(external/local) | `test_registry_lists_all_tools_with_kind`, `/dev` 화면 |
| F3002 | `tools/kopis.py search_performances` (기본 기준일=오늘, `meta.basis`) | `test_search_default_basis_and_future_basis_reported` |
| F3003 | `kopis.get_performance_detail` (회차·공연장 좌표) | `test_search_result_id_feeds_detail_tool` |
| F3004 | `tools/places.py` kakao·tmap | `test_tools_return_failure_shape_not_exceptions` |
| F3005 | `agents/nlu.py` + LLM 보강, 못 뽑으면 되묻기 | `test_nlu_parsing`, `test_missing_conditions_ask_back_without_tool` |
| F3006 | `agents/planner.py` (Tool 불필요 시 계획 생략) | `test_no_tool_needed` |
| F3007 | `agents/worker.py`, engine execute (실패 시 사유 기록 후 진행) | `test_tool_failure_does_not_stop_service` |
| F3008 | `domain/feasibility.py` (출발 한계 = 입장 − 도보 − 여유) | `test_latest_departure_example_from_design_doc` |
| F3009 | engine judge/replan, 결과 재사용, 상한 | `test_replan_success_reuses_results`, `test_replan_limit_reached` |
| F3010 | `agents/memory.py` (바뀐 조건만 갱신) | `test_followup_updates_only_changed_conditions` |
| F3011 | `agents/responder.py` (근거·제외 사유·판단 기준) | 시나리오 테스트 전반 |
| F3012 | `events/bus.py` Emitter (의도 분류 reason 포함) | `test_logs_are_ordered_and_have_required_events` |
| F3013 | `agents/logging_agent.py` (LLM 없음, 세션별) | `test_logging_agent_makes_no_llm_calls_and_isolates_sessions` |
| F3014 | `routers/logs.py` (목록·상세·삭제, 수정 없음) | `test_log_api_has_no_update_route` |
| F3015/16 | `domain/plans.py`, `routers/plans.py` | `test_plan_overlap_saved_but_reported_then_edit_delete` |
| F3017 | FastAPI `/api/chat,/api/plans,/api/logs` (+Swagger `/docs`) | `test_api_flow` |
| F3018/19 | `frontend` Vue 화면, `StepTimeline`, '꼼꼼히 탐색' 토글(끔=`basic` / 켬=`pw`) | 스크린샷 검증 |
| F3020 | `logging_agent.evaluate_events` + 진단 분리 | `test_anomaly_detection_rules`, `test_diagnosis_only_for_anomaly...` |
| F3021 | Planner·Worker·검증 루프, `scripts/compare_modes.py` | `test_worker_llm_only_for_retryable_failures` |
| F3022 | `tools/notices.py` | `test_notice_conflict_and_evidence_fields` |
| F3023 | `tools/calendar.py` (Local/Google) | `test_calendar_register_reads_title_from_store_only`, 시나리오 |
| NF3001/2 | env 전용, `/api/meta`는 키 존재 여부만 | `test_api_flow` |
| NF3003/4 | 예외 비전파, `REPLAN_LIMIT` | 시나리오 테스트 |
| NF3006 | 프론트/백엔드/패키지 분리, Agent·Tool 파일 분리 | 구조 |
| NF3007 | `api-sources.md` | — |

## 3. 대표 시나리오 검증 (4.7) — 요약

요청별 최종 응답·실행 단계·Tool 이력·처리 시간, 전체 실행 로그 샘플, 재계획 사례, 구조 변경 전후 비교는 [verification.md](verification.md) (`pnpm verify:api` 로 생성). 체크리스트 결과는 [self-checklist.md](self-checklist.md).

| 요청 | 결과 | 재계획 | 로깅 판정 |
|---|---|---|---|
| 토요일 12:00~, 17:30 입장 (한 번에 충족) | 4곳 가능, 출발 한계 17:14 | 0 | 정상 |
| 15:20~ (재계획 성공) | 카페 두두 제외, 3곳 | 1 | 정상 |
| 16:50~ (상한 도달) | 3회 후 멈춤, 조정 제안 | 3 | 이상(EXCESSIVE_REPLAN) |
| 키 없음 + DEMO_MODE=false (Tool 실패) | 판단 보류 + 설정 안내 | 0 | — |
| "안녕" (Tool 불필요) | Tool 0회 | 0 | 정상 |

기대와 실제 차이: 초기 구현에서 `가능해`가 공지 질문으로 오분류되고, 공지 검색이 규칙 문장(영상 불가)을 놓쳐 충돌을 감지하지 못하는 문제가 있어 각각 분류 규칙 수정·주제어 가산점으로 고쳤다. 응답의 `verdict`(로깅 판정)와 공지 `notice_verdict`가 키 충돌하던 문제도 분리했다.

## 4. 기획 검증 메모 (2.7)
- 실제 API 호출 확인은 키 발급 후 `scripts/check_connections.py` 로 수행한다(이 저장소 작성 시점에는 키 없이 예시 모드로 검증).
- 이동 시간 API 키가 없으면 실제 운영 모드에서는 도착 가능 판단을 **보류**한다(지어내지 않음).

## 5. 커뮤니티 (추가 요구) ↔ 구현
| 요구 | 백엔드 | 프론트 | 검증 |
|---|---|---|---|
| 로그인·회원가입 | `community/auth.py`, `routers/auth.py` | `AuthView`, `stores/auth.js`, 라우터 가드 | `test_signup_login_me_and_errors`, `test_write_requires_login` |
| 코스·자랑 공유, 점수 높은 순 랭킹 | `posts.ranking_posts/ranking_users` (AGG_CTE 집계) | `CommunityView`, `PopularView`(이번 주 인기 글) | `test_like_challenge_and_ranking_order` |
| 덕질 카테고리 투어·챌린지·코스·덕꾸 (→ 소분류, 챌린지 기간 당일~장기) | `domain/categories.py`, `courses.migrate_categories` | `DexView` 대분류 탭·소분류 칩, `CreateCourseView`, `CategoryChip` | `test_category_tree_filter_and_legacy_values`, `test_create_course_with_new_and_legacy_category`, `test_legacy_stored_courses_and_boards_are_migrated` |
| 글 종류별 요약 박스(코스·투어·챌린지·덕꾸) | `posts._clean_payload`, `course_mini` | `PostSummaryBox`·`CourseMiniBox`·`PlaceBox`·`ChallengeBox`·`DukkuBox` | `test_boards_and_typed_summary_boxes`, `test_dukku_and_tour_and_long_challenge_payloads` |
| 코스 담기 연동 | `posts.toggle_save`, `library.*` (`saved_courses.source_post_id`) | 화면은 '나도 도전 → 내 일정으로 담기' 하나로 통합(보관함 API 는 유지) | `test_save_course_post_links_saved_courses_and_bulk_add_remove` |
| 코스만 보는 담기 화면 · 다중 선택 담기/빼기 | `GET /community/courses`, `POST /saved-courses(/remove)` | `SavedCoursesView` | 위 테스트 + 스크린샷 |
| 에타식 게시판·댓글 | `posts.list_comments` (익명 번호·답글·삭제 자리) | `BoardView`, `CommentThread` | `test_eta_style_anonymous_comments_and_replies` |
| 상단 쪽지 | `community/messages.py` | `InboxButton`, `InboxView`, `ThreadView` | `test_messages_threads_unread_and_read` |
| WebSocket 실시간 | `community/realtime.py`, `routers/ws.py` | `lib/realtime.js`, `stores/inbox.js` | `test_websocket_dm_comment_and_notify`, `test_hub_slow_socket_does_not_block_others`, 브라우저 2개 E2E(입력 중·쪽지·읽음·새 댓글 확인) |
| 성능 전후 기록 | `scripts/bench_troubleshooting.py` | 라우트 분할 측정 | `docs/bench-result.md`, 각 README |
