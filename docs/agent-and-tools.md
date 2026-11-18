# Agent 설계 · Tool 정의

## Agent 실행 흐름 (LangGraph)
```
START → analyze ─┬→ plan → execute → judge ─┬→ respond → END
                 │                          ├→ replan → execute   (제약 미충족, 상한 3회)
                 └→ respond (되묻기·Tool 불필요·확정)   └→ execute (요청에 따른 줄이기)
```
| 단계 | 입력 → 출력 |
|---|---|
| analyze | 메시지·문맥·기억 → 의도, 조건(날짜·시각·고정 키워드·줄일 개수), 되묻기 여부 |
| plan | 의도·조건 → Tool 순서(LLM 선택 + 규칙 검증), 활성 미션, 제외(행사 기간) |
| execute | 계획 → facts(공연 회차·공연장·장소 검증·보행 시간·기존 일정·공지). 이미 확보한 결과 재사용 |
| judge | facts → 시각표, 출발 한계, 충족/보류/상한. 줄일 미션 = 고정이 아닌 것 중 (체류+이동) 최대 |
| respond | 판단 → 추천·근거·제외 사유·제안(확정 가능) |

- **재계획**: 충족 불가일 때만, 미션 하나씩 뺀다. 상한(`REPLAN_LIMIT=3`)이면 사유와 함께 멈추고 조건 조정을 되묻는다. 키 오류 등 재시도 무의미 실패는 재계획하지 않고 보류 + 안내.
- **Memory**: 확정 조건, 직전 제안 요약, course/plan ID, 최근 6턴 요약. Tool 원본 응답은 보관하지 않는다.
- **Planner·Worker(F3021)**: Planner=Tool 목록·순서(고정 인자 표시), Worker=작업 수행. Worker는 정상 경로 LLM 0회, `NO_RESULT/NOT_FOUND/INVALID_INPUT/NO_EVIDENCE`에서만 `retry|skip|replan` 판단(같은 Tool, 상한 2, 고정 인자 불변). 치명 실패·필수 인자 누락은 LLM 미호출. 로깅 Agent가 실행 중 검증해 이상이면 Planner가 작업 목록을 재구성.
- **로깅 Agent**: 이벤트 구독 → SQLite(세션·run·seq 순서). 판정은 규칙, 진단은 `anomaly` 일 때만 LLM(분리 저장).
- **LLM 호출 조건**: analyze(키 있을 때), plan(Tool 선택), worker 판단(조건 위), 진단(이상 시), smalltalk. 규칙으로 판단 가능한 곳은 호출 안 함.

## 이벤트
`run_start, step_start, step_end, llm_decision(decision/value/reason/source), plan_created, tool_request(tool,args,attempt), tool_result(ok,summary,elapsed_ms,cached), replan(n,kind,dropped,reason), worker_decision, agent_message, run_end` — 공통: `session_id, run_id, seq, ts`.

## Tool 정의서
공통 응답: 성공 `{ok:true,data,meta?}`, 실패 `{ok:false,error:{code,message},meta?}`. `meta.elapsed_ms` 항상 포함.

| Tool | 종류 | 입력 | 출력 data | 실패 코드 |
|---|---|---|---|---|
| `kopis_search_performances` | 외부(KOPIS) | date?, keyword?, area? | performances[id,name,venue,start,end,state] (+`meta.basis`) | INVALID_INPUT, KEY_MISSING/INVALID, NO_RESULT, UPSTREAM_ERROR |
| `kopis_get_performance_detail` | 외부(KOPIS) | performance_id*, date? | id,name,period,runtime,venue{lat,lng},sessions[],sessions_on_date | INVALID_INPUT, NOT_FOUND, KEY_* |
| `kakao_search_places` | 외부(카카오) | query*, lat?, lng?, radius_m? | places[name,address,lat,lng] | NO_RESULT, KEY_*, UPSTREAM_ERROR |
| `tmap_walk_route` | 외부(TMAP) | from_lat*, from_lng*, to_lat*, to_lng* | minutes, distance_m, source(tmap\|estimate) | INVALID_INPUT, NO_RESULT, KEY_* |
| `notice_search` | 로컬(Chroma) | query*, event_id?, mission_id? | evidence[text,source,date,score], verdict(allow\|deny\|conflict\|unclear) | NO_INDEX, NO_EVIDENCE, INVALID_INPUT |
| `calendar_list_events` | 로컬(Local/Google) | date* | events[title,start_time,end_time] | INVALID_INPUT, KEY_MISSING(Google) |
| `calendar_register_plan` | 로컬(Local/Google) | plan_id* (제목·시각은 저장소에서 읽음) | event | NOT_FOUND, INVALID_INPUT |

- 값 연결: 후보 `performances[].id` → 상세 `performance_id`; 상세 `venue.lat/lng`·미션 좌표 → `tmap_walk_route`.
- 등록·확장: `tools/<name>.py` 에 함수 + `registry.register(ToolSpec(...))`, `tools/__init__.py` 에 import. Agent에는 이름·설명·입력 스키마만 노출된다. 모델 판단이 필요 없는 작업(계획 저장·확정)은 Tool로 두지 않고 흐름이 직접 수행한다.
