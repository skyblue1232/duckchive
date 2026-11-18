# API 명세 (FastAPI, `/docs` 에서도 확인)

헤더 `X-Device-Id`(선택): 반응 중복 방지용 기기 식별자.

## 대화
`POST /api/chat`
```json
{ "session_id": "s-abc", "message": "토요일 12시부터 … 17:30 입장",
  "context": { "plan_id": "plan-…", "course_id": "course-…", "mission_id": "m1", "now_time": "12:10" },
  "mode": "pw|basic", "worker_llm": true, "today": "2026-11-18" }
```
응답: `reply, intent, conditions, judgement, feasible[{mission_id,title,arrive,leave,walk_before}], criteria{formula,slack_min,last_departure_limit}, dropped[], excluded[], held[], basis[{label,value,source,estimated}], proposal, compare, evidence[], notice_verdict, show_card, needs_clarification+clarification{question,choices}, setup_hint, demo, replans, limit_reached, steps[이벤트], verdict{verdict{status,findings},diagnosis}, meta{run_id,tool_calls,llm_calls,reused_results,elapsed_ms}`
`DELETE /api/chat/{session_id}/memory`

## 계획
| 메서드·경로 | 설명 |
|---|---|
| `GET /api/plans?date=` | 목록(진행률 포함) |
| `POST /api/plans` | `{course_id, visit_date, start_time?, end_time?, selected_ids?, pinned_id?, concert?, margin_min?, title?}` → `{plan, conflicts[]}` (겹쳐도 201) |
| `GET /api/plans/{id}` | `{plan, conflicts}` |
| `PATCH /api/plans/{id}` | 핵심 값 수정 → `{plan, conflicts}` |
| `DELETE /api/plans/{id}` | 204 |
| `PATCH /api/plans/{id}/missions/{mid}` | `{done?, note?, photo?, public?}` |
| `POST /api/plans/{id}/share` | `{slug, path}` |
| `POST /api/plans/{id}/calendar` | 캘린더 등록(Tool 결과 그대로) |
| `GET /api/share/{slug}` | 공개 카드(공개 기록만) |
| `GET /api/badges` | 카테고리별 완주 집계 |

## 코스
`GET /api/courses?category=&q=` · `GET /api/courses/{id}` · `POST /api/courses` · `POST /api/courses/{id}/reactions {kind: want|helpful}`(토글)

## 실행 로그 (수정 API 없음)
`GET /api/logs` 세션 목록 · `GET /api/logs/{session}` 이벤트(실행 순서)+판정 · `GET /api/logs/runs/{run}/verdict` · `DELETE /api/logs/{session}`

## 메타
`GET /api/meta`(키 존재 여부만) · `GET /api/meta/tools` · `GET /api/meta/graph` · `GET /api/calendar/events?date=` · `GET /api/health`
