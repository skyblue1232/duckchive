# 셀프 체크리스트 — AI 코어 프로젝트 3회차

| 점검 유형 | 셀프 점검 |
|---|---|
| 앱 | 덕카이브 (DUCKCHIVE) |
| 점검 일시 | 2026-11-20 |
| 점검 환경 | Windows 11 · Python 3.14 · 외부 API·LLM 키 없음(`DEMO_MODE=true`, 기본 데이터로 동작) |
| 실행한 확인 | `pnpm test:api` 89개 통과 · `pnpm verify:api` 대표 시나리오 8건 모두 기대와 일치 · `pnpm build` 통과 · 화면 직접 실행(1280px) |

결과 기준: **통과** 직접 실행해 기대한 결과를 확인함 · **실패** 실행했으나 기대와 다름 · **미확인** 실행하지 못함 · **해당없음** 고르지 않은 심화 항목이나 해당하지 않는 도메인 항목. 확인하지 않은 것은 통과로 적지 않았다.

## 점검 결과

| # | 요구사항 | 확인 항목(요약) | 결과 | 증빙 | 비고 |
|---|---|---|---|---|---|
| 1 | F3001 | Tool 명세가 정의서와 일치, 외부/로컬 구분, 정상·실패 호출이 같은 형식 | 통과 | `test_registry_lists_all_tools_with_kind`, `test_tools_return_failure_shape_not_exceptions`, `test_key_missing_when_demo_off`, 개발자 모드 `/dev` | 실제 키로 외부 API 를 부르는 확인은 키 발급 후 `pnpm check:api` |
| 2 | F3002 | 기준 날짜 기본값, 요청 기준과 조회 기준이 다르면 응답에 밝힘 | 통과 | `test_search_default_basis_and_future_basis_reported` | `meta.basis` 에 추정 사실 표시 |
| 3 | F3002·F3003 | 후보 식별자로 상세 조회가 이어지고, 비어 있는 속성은 지어내지 않음 | 통과 | `test_search_result_id_feeds_detail_tool`, `test_unknown_leg_is_not_guessed` | |
| 4 | F3004 | 보조 정보 Tool 이 이름·주소·링크 반환, 결과 없음 형식 | 통과 | `test_tools_return_failure_shape_not_exceptions`, `test_category_search_parses_kakao_response` | `NO_RESULT` |
| 5 | F3005 | 기준·선호·제약 추출, 없는 조건은 비워 둠 | 통과 | `test_nlu_parsing`, `test_missing_conditions_ask_back_without_tool`, verification S6 | |
| 6 | F3006 | 필요한 Tool 과 순서로 계획, Tool 불필요 요청은 Tool 없이, 그래프 노드가 설계와 일치 | 통과 | `test_no_tool_needed`, `test_graph_nodes`, `/api/meta/graph`, verification S1·S5 | |
| 7 | F3007·NF3003 | 앞 Tool 결과가 다음 입력으로, 하나 실패해도 진행·서비스 유지 | 통과 | `test_tool_failure_does_not_stop_service`, verification S4 | |
| 8 | F3008 | 계산 값과 판단 기준 일치, 확인 못한 값은 역산 기준·추정 표시 | 통과 | `test_latest_departure_example_from_design_doc`, verification S1 응답(출발 한계 17:14 = 입장 − 도보 − 여유) | 직선거리 추정이면 답변·화면에 '예상' |
| 9 | F3009 | 제약 미충족 시 재계획, 확보한 결과 재사용 | 통과 | `test_replan_success_reuses_results`, verification S2(재사용 결과 > 0, 같은 입력 재호출 없음) | |
| 10 | F3009·NF3004 | 상한에서 멈추고 사유와 함께 응답 | 통과 | `test_replan_limit_reached`, verification S3 | 답변 문구를 '코스를 최대 횟수(3번)까지 다시 짜 봤지만…'으로 쉬운 말로 바꿈 |
| 11 | F3010 | 후속 요청에서 바뀐 조건만 갱신 | 통과 | `test_followup_updates_only_changed_conditions`, verification S7 | 대화 탭마다 맥락이 따로 이어짐 |
| 12 | F3011 | 추천·보조 정보·판단 기준·근거·제외 사유 | 통과 | 시나리오 테스트 전반, verification S2(빠진 곳과 사유), 화면 '판단 근거' | |
| 13 | F3011 | 위험 도메인 면책 안내 | 해당없음 | — | 덕질 동선은 위험 도메인이 아님(`requirements.md` 1장) |
| 14 | F3012·F3013 | 단계 진입·종료, Tool 요청·응답·소요 시간, LLM 판단과 이유가 세션별로 저장 | 통과 | `test_logs_are_ordered_and_have_required_events`, `test_logging_agent_makes_no_llm_calls_and_isolates_sessions`, verification 3장 로그 샘플 | |
| 15 | F3012 | 로깅 Agent 없이도 메인 Agent 정상 | 통과 | `test_main_agent_works_without_logging_agent`, `test_bus_survives_without_subscribers_and_bad_subscriber` | |
| 16 | F3013 | 수집·저장에 LLM 미사용 | 통과 | `test_logging_agent_makes_no_llm_calls_and_isolates_sessions` | |
| 17 | F3013 | 원본 이벤트 그대로 저장, 저장 실패에도 대화 정상 | 통과 | `test_bus_survives_without_subscribers_and_bad_subscriber`, verification 3장 | |
| 18 | F3014 | 목록·상세(순서)·삭제, 수정 API 없음 | 통과 | `test_log_api_has_no_update_route`, `test_api_flow`, `/docs` | |
| 19 | F3015 | 저장 후 목록·상세에 핵심 값·생성 일시, 겹치면 저장하되 알림 | 통과 | `test_plan_overlap_saved_but_reported_then_edit_delete`, `test_confirm_saves_plan_with_conflict_notice` | |
| 20 | F3016 | 수정·삭제가 화면 목록에 바로 반영 | 통과 | 같은 테스트 + 내 일정 화면(`PlansView`·`PlanView`) | |
| 21 | F3017·F3018 | 대화·계획·로그 API 분리, 두 화면이 API 로 데이터 표시 | 통과 | `test_api_flow`, `/docs`, `api-spec.md`, 화면 직접 실행 | |
| 22 | F3019 | 실행 단계·Tool 이력 순서대로, 재계획 지점 구분, 처리 중·실패·키 누락 안내 | 통과 | '토마가 한 일'(재계획은 따로 표시), 처리 중 표시, `setup_hint` 안내 배너, 화면 직접 실행 | 사용자 화면은 쉬운 말, Tool 이름·판정은 개발자 모드 |
| 23 | 필수·NF3005 | 대표 요청 5건 이상(5가지 경우 포함), 요청별 기록·차이·처리 시간 | 통과 | [verification.md](verification.md) 1·2장 (8건) | 모두 0.4초 이내(기본 데이터 기준) |
| 24 | 필수 | 대표 요청 1건 전체 로그, 재계획 사례 로그 | 통과 | [verification.md](verification.md) 3장 (S1 36개, S2 46개 이벤트) | |
| 25 | NF3001·NF3002 | 소스·제출물에 키 없음, 화면에 키·오류 상세 없음 | 통과 | 추적 파일 키 패턴 검사 결과 없음, `.env` 미추적, `/api/meta` 는 키 존재 여부만 | |
| 26 | NF3006·NF3007 | 프론트/백엔드 분리, Agent·Tool 파일 분리, 외부 API 출처·이용 조건 기록 | 통과 | 폴더 구조, [api-sources.md](api-sources.md) | 대중교통·카테고리 검색 출처를 이번 점검에서 추가 |
| 27 | 필수 | F3001~F3019 동작, 요구사항 정의서·설계·Tool 정의서·API 명세·소스·로그 샘플·README·검증 결과·체크리스트·스크린샷 | 미확인 | README '제출 문서' 표 | 모바일 대화 스크린샷(`m-chat.png`)이 대화 탭 분리 전 화면이라 다시 찍어야 함. 3일차에 받은 체크리스트 원본 양식 제출은 별도 |
| 28 | F3020 | 반복 호출·과다 재계획·계획 밖 호출 판정, 근거 없으면 '판정 불가', 이상일 때만 LLM 진단, 메인 Agent 가 참조 | 통과 | `test_anomaly_detection_rules`, `test_diagnosis_only_for_anomaly_and_stored_separately`, verification S3(이상)·S6(판정 불가) | |
| 29 | F3021 | 세 Agent 의 LLM 호출 조건, 정해진 메시지 형식, 이상 판정 시 Planner 재구성, Worker 계획 변경 요청 반영 | 통과 | `test_worker_llm_only_for_retryable_failures`, `agent_message` 이벤트, [agent-and-tools.md](agent-and-tools.md) | |
| 30 | F3021 | 정상·치명 실패·필수 인자 누락에서 Worker LLM 미호출, 결과 없음에서만 고쳐 재호출(고정 인자 불변), Worker LLM 켬/끔 비교 | 미확인 | Worker 동작은 `test_worker_llm_only_for_retryable_failures`·`test_worker_llm_off_never_calls_llm`(가짜 LLM) 통과, 비교표는 [verification.md](verification.md) 4장 | 키가 없어 비교표의 LLM 호출 수가 모두 0. LLM 키를 넣고 `pnpm verify:api` 로 다시 측정해야 함 |
| 31 | F3022 | 근거 검색 Tool 선택·호출, 근거 문서·출처, 색인 없음 형식 | 통과 | `test_notice_conflict_and_evidence_fields`, `test_notice_no_index_and_no_evidence`, verification S8 | 2회차 Vector DB 대신 공지 색인을 새로 구축(README 한계) |
| 32 | F3023 | 로컬 구현체 동작, 등록은 계획 ID 만 입력, Google 구현체로 바꿔도 같은 입출력, 일정이 판단에 반영 | 통과 | `test_calendar_register_reads_title_from_store_only`, `test_dependent_calendar_busy_shift`, `tools/calendar.py`(Local·Google) | Google 연동 실호출은 OAuth `token.json` 필요 |

## 집계

| 결과 | 개수 |
|---|---|
| 통과 | 29 |
| 실패 | 0 |
| 미확인 | 2 (27, 30) |
| 해당없음 | 1 (13) |
| 전체 | 32 |

## 이번 점검에서 고친 것
- **토마 대화를 두 탭으로 나눔**: '일반 채팅'(어디서 들어와도 기본, 바로 답함)과 '깊게 탐색하기'(공연 시간·이동 시간·공지를 하나씩 찾아 맞춰 보고 한 번 더 확인). 탭마다 대화가 따로 이어지고, 일반 채팅의 답에서 '깊게 탐색하기로 다시 알아보기'로 같은 질문을 넘길 수 있다. 게시판·글·코스·일정·홈의 '토마에게 물어보기'와 탭바 토마 버튼은 모두 일반 채팅으로 연다.
- **대화 화면의 '예: …' 채워 넣기 문구 제거**: 입력칸 안내와 되묻기의 예시 칩을 없앴다.
- **사용자 문구 다듬기**: '재계획 3번(상한)' → '코스를 최대 횟수(3번)까지 다시 짜 봤지만', '출발 한계' → '늦어도 출발/늦어도 나와야 할 시각', '사용자 여유' → '여유 시간', 근거 출처의 대중교통·주변 검색·입력 조건을 쉬운 말로.
- **문서 보완**: 대표 시나리오 검증 문서와 생성 스크립트(`pnpm verify:api`), 외부 API 출처표에 TMAP 대중교통·카카오 카테고리 검색 추가, README 제출 문서 표.
