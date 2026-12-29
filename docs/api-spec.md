# API 명세

두 서버가 `/api` 를 나눠 맡는다. 경로 규칙은 `packages/config/src/vite.preset.js` 의 `CORE_PATHS`(개발 프록시)와 `docker/nginx/default.conf`(compose)가 같다.

| 경로 | 서버 | 문서 |
|---|---|---|
| `/api/auth` · `/api/community` · `/api/messages` · `/api/ws` | **core-api** (Spring Boot, :8080) | 아래 인증 · 커뮤니티 · 쪽지 · WebSocket 절 |
| 그 밖의 `/api/*` (대화 · 계획 · 코스 · 로그 · 메타 · 장소) | **agent-api** (FastAPI, :8000, Swagger `/docs`) | 아래 나머지 절 |
| `/internal/*` | agent-api, **서버 간 전용** (외부 차단) | 맨 아래 '내부 API' |

토큰은 core-api 가 발급하는 JWT(HS256, `iss=duckchive`, `sub=회원 ID`). agent-api 도 같은 `SECRET_KEY` 로 검증하니 한 토큰으로 두 서버를 쓴다. 모든 응답에 `X-Request-Id` 가 붙고, core-api → agent-api 호출에도 그대로 전달된다.
오류 형식은 두 서버 모두 `{"detail": "..."}`, 입력 검증 실패는 422.

헤더 `X-Device-Id`(선택): 반응 중복 방지용 기기 식별자. `Authorization: Bearer <token>`: 로그인 사용자(커뮤니티 쓰기·담기·쪽지).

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
`GET /api/courses?category=tour|challenge|course|dukku&sub=&q=` (응답 `categories` = 대분류·소분류 트리, 예전 6분류 값도 허용) — 코스마다 `challengers`(이 코스로 만든 일정 수 = '도전한 사람', 화면의 인기 기준) · `GET /api/courses/{id}` · `POST /api/courses` · `POST /api/courses/{id}/reactions {kind: want|helpful}`(토글)

## 실행 로그 (수정 API 없음)
`GET /api/logs` 세션 목록 · `GET /api/logs/{session}` 이벤트(실행 순서)+판정 · `GET /api/logs/runs/{run}/verdict` · `DELETE /api/logs/{session}`

## 메타
`GET /api/meta`(키 존재 여부만) · `GET /api/meta/tools` · `GET /api/meta/graph` · `GET /api/calendar/events?date=` · `GET /api/health`

## 인증
| 메서드·경로 | 설명 |
|---|---|
| `POST /api/auth/signup` | `{username(영소문자·숫자·_ 4~20), password(8+), nickname(1~12)}` → 201 `{token, user}` · 중복 409 |
| `POST /api/auth/login` | `{username, password}` → `{token, user}` · 실패 401(아이디 존재 여부 비공개) |
| `GET /api/auth/me` | `{user, unread_messages}` |
| `PATCH /api/auth/me` | `{nickname?, bio?}` |

## 커뮤니티 (읽기는 비로그인 가능, 쓰기·반응은 로그인)
| 메서드·경로 | 설명 |
|---|---|
| `GET /api/community/boards` | 게시판 5개(course·tour·challenge·dukku·free) + 최신 글 2개 + 글 수 |
| `GET /api/community/posts?board=&sort=latest\|popular&q=&author=&hot=&before=&offset=&limit=` | 목록. `next: {before}`(최신순 키셋) 또는 `{offset}`(점수순) |
| `POST /api/community/posts` | `{board_id, title, body, payload?, course_ids?(≤5), anonymous}` — course 게시판은 코스 1개 이상, challenge 는 `payload.goal`(+`duration` day·week·month·long, `duration_label`), tour 는 `payload.place_name`(성지순례·촬영지면 `work`도), dukku 는 `payload.target`(+`kind` combo·sonminsu·deco, `items[]`) 필수 |
| `GET /api/community/posts/{id}` | `{post(+participants), comments}` (조회 수 +1, 본인 제외) |
| `PATCH / DELETE /api/community/posts/{id}` | 작성자만 (403) |
| `POST /api/community/posts/{id}/like` | 공감 토글 |
| `POST /api/community/posts/{id}/save` | 담기 토글 — 첨부 코스를 `saved-courses`에 같이 넣고/뺌 |
| `POST /api/community/posts/{id}/challenge` | `{status: joined\|done\|null}` |
| `GET·POST /api/community/posts/{id}/comments` | `{body, parent_id?, anonymous=true}` · 답글 1단계 |
| `DELETE /api/community/comments/{id}` | 작성자만, 답글이 있으면 '삭제된 댓글'로 남음 |
| `GET /api/community/ranking?scope=posts\|users&period=week\|month\|all&board=` | 점수 높은 순 |
| `GET /api/community/users/{id}` | 프로필·점수·순위·쓴 글 |
| `GET /api/community/courses?q=&sort=popular\|latest` | 커뮤니티 글에 붙은 코스만 |
| `GET /api/community/saved-courses` | 내가 담은 코스 |
| `POST /api/community/saved-courses` | `{course_ids[], source_post_id?}` 여러 개 담기 → `{added, skipped, courses}` |
| `POST /api/community/saved-courses/remove` | `{course_ids[]}` 여러 개 빼기 → `{removed, courses}` |

글 객체: `id, board_id, type(course|place|challenge|dukku|free), title, body, payload, author{id|null, nickname, anonymous, is_me}, counts{likes,saves,comments,joins,done}, score, hot, me{liked,saved,joined}, courses[{id,title,category_label,mission_count,places[],place_count,total_min,creator,saved}]`

## 쪽지
`GET /api/messages`(대화방 목록·안 읽은 수·접속 상태) · `GET /api/messages/unread` · `GET /api/messages/{peer}?before=`(열면 읽음 처리) · `POST /api/messages {to, body}` · `POST /api/messages/{peer}/read`

## WebSocket `ws://<host>/api/ws?token=<토큰>`
- 서버 → 클라: `hello{user_id, unread}` · `dm:new{message, from, unread?}` · `dm:read{peer_id}` · `dm:unread` · `dm:typing{from}` · `presence{user_id, online}` · `comment:new{post_id, comment}` · `comment:deleted` · `post:counts{post_id, counts, score}` · `notify{kind: comment|reply|like|challenge, post_id, post_title, text}` · `pong`
- 클라 → 서버: `sub{post_id}` · `unsub{post_id}` · `typing{to}` · `ping`

## 장소 · 이동 (카카오 로컬 + TMAP, 회원 전용)
| 메서드·경로 | 설명 |
|---|---|
| `GET /api/places/search?q=` | 장소 검색 → `{places[name,address,road_address,lat,lng,url], estimated}` (결과 없으면 빈 배열) |
| `GET /api/places/nearby?lat=&lng=&category=cafe\|food\|tour\|culture\|subway&radius=800&name=` | 주변 장소(거리순) → `{anchor, category, places[..., distance_m]}` |
| `GET /api/courses/{id}/route?mode=auto\|walk\|transit&origin=장소이름` | 코스 이동 경로 → `{points[], legs[from,to,mode(walk\|transit\|same\|long),minutes,distance_m,fare,transfers,steps[mode,label,minutes,from,to],estimated,note?], total_min, total_fare, walk_legs, transit_legs, unresolved[], estimated}` · 출발지를 못 찾으면 404 |
| `GET /api/routes?from=&to=&mode=` | 두 장소 사이 → `{origin, dest, legs[1], total_min, ...}` |
| `GET /api/trips/suggest?area=` | 지역 하루 코스 제안 → `{area, center, stops[name,category,kind,dwell_min,lat,lng], legs, stay_min, day_min, total_min}` |

대화 응답(`POST /api/chat`)의 길찾기·주변·여행 의도는 `route` · `nearby` · `trip` · `trip_draft`(그대로 `POST /api/courses` 하면 도감에 저장) 필드를 함께 돌려준다.

## 내부 API (agent-api, core-api 만 호출)
`GET /internal/courses?ids=a,b,c` — 헤더 `X-Internal-Token` 필수(없거나 틀리면 401). 최대 200개, 요청한 순서대로 `{courses: [course_mini…]}`, 없는 ID 는 빠진다.
core-api 는 이 결과를 캐시(기본 300초, 실패 시 24시간 지난 값까지)하고, 타임아웃(연결 300ms · 읽기 800ms)과 서킷브레이커로 감싼다. 조회가 안 되면 커뮤니티 응답의 코스 자리에 `{"id": "...", "unavailable": true}` 가 들어간다.
