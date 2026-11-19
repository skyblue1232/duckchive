# 덕카이브 백엔드 (FastAPI)

덕질 코스 도우미 **토마 Agent**(LangGraph)와 **커뮤니티**(로그인·게시판·댓글·코스 담기·랭킹·쪽지·WebSocket)를 제공하는 API 서버입니다.

- 언어/프레임워크: Python 3.12 · FastAPI · LangGraph · Pydantic v2 · SQLite(WAL) · Chroma
- 테스트: `pytest` 83개 (Agent 시나리오 · Tool · 로깅 · 커뮤니티 · WebSocket · 길찾기/여행)
- API 문서: 서버 실행 후 <http://127.0.0.1:8000/docs> (Swagger)

---

## 1. 실행

```bash
# 루트에서
pnpm install
cd backend
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt    # macOS/Linux: .venv/bin/pip
cp .env.example .env                              # 키가 없어도 예시 모드로 동작
cd ..
pnpm dev:api        # http://127.0.0.1:8000
pnpm test:api       # 테스트 83개
pnpm bench:api      # 트러블슈팅 전후 측정 → docs/bench-result.md
```

### LLM — SSAFY GMS 키만 넣기
엔드포인트는 GMS(`https://gms.ssafy.io/gmsapi/api.openai.com/v1`)가 기본값이라 **키 한 줄**이면 됩니다. 키 값은 서버 밖으로 나가지 않고 `/api/meta`는 **있는지 여부만** 알려 줍니다.
```env
GMS_KEY=<SSAFY에서 받은 키>       # OPENAI_API_KEY 로 적어도 동작
LLM_MODEL=gpt-4o-mini
```
다른 OpenAI 호환 서버를 쓸 때만 `OPENAI_API_KEY` + `OPENAI_BASE_URL` 을 지정합니다.
키를 넣으면 조건 추출 보강 · Tool 선택 · Worker 재시도 판단 · 이상 징후 진단이 LLM 경로로 바뀌고, 없으면 규칙 경로로 동작합니다. 연결 확인: `pnpm check:api`.

| 환경 변수 | 기본값 | 설명 |
|---|---|---|
| `KOPIS_API_KEY` / `KAKAO_REST_API_KEY` / `TMAP_APP_KEY` | — | 공연·장소·보행 시간 |
| `DEMO_MODE` | `true` | 키가 없을 때 예시 데이터 사용(화면에 '예시' 표시). `false`면 `KEY_MISSING` 반환 |
| `MEMBER_ONLY` | `true` | 게스트/회원 구분 — AI 대화·캘린더 연동·실행 로그·커뮤니티 글은 회원만(401). 게스트 WebSocket 은 글 방 구독 불가 |
| `CHAT_PER_HOUR` | `60` | 회원(또는 기기) 1명당 1시간 AI 대화 상한, 넘으면 429 (0=무제한) |
| `SECRET_KEY` | 개발용 값 | 로그인 토큰 서명 키 — **운영에서는 꼭 바꾸기** |
| `TOKEN_TTL_HOURS` | `336` | 토큰 유효 시간(14일) |
| `SEED_COMMUNITY` | `true` | 시연용 회원·글을 처음 한 번 채움 (예시 계정 `tomaduck` / `duckduck`) |
| `DB_PATH` | `./data/duckchive.sqlite3` | SQLite 파일 |

---

## 2. 아키텍처

```mermaid
flowchart LR
  subgraph Client["Vue PWA (frontend)"]
    UI[화면] -- REST /api --> GW
    UI <-- WebSocket /api/ws --> WS
  end

  subgraph API["FastAPI app/main.py"]
    GW[routers/*<br/>chat · plans · courses · logs · meta<br/>auth · community · messages]
    WS[routers/ws.py]
  end

  subgraph Agent["토마 Agent (LangGraph)"]
    direction TB
    A[analyze<br/>nlu + LLM] --> P[plan<br/>Planner] --> E[execute<br/>Worker] --> J[judge<br/>feasibility]
    J -- 실패·제약 위반 --> R[replan ≤3] --> E
    J --> S[respond]
  end

  subgraph Tools["Tool Registry (ok/data · ok=false/error)"]
    T1[KOPIS 공연·회차] ; T2[카카오 장소] ; T3[TMAP 보행] ; T4[공지 RAG<br/>Chroma] ; T5[캘린더<br/>Local/Google] ; T6[계획·코스 조회]
  end

  subgraph Obs["관측"]
    BUS((Event Bus)) --> LOG[로깅 Agent<br/>LLM 없이 저장·규칙 판정]
    LOG -. 이상일 때만 .-> DX[LLM 진단]
  end

  subgraph Community["커뮤니티 app/community"]
    AU[auth<br/>PBKDF2 · HMAC 토큰] ; PO[posts<br/>게시판·요약박스·댓글·랭킹] ; LI[library<br/>코스 담기] ; MS[messages<br/>쪽지] ; HUB[realtime Hub]
  end

  GW --> Agent
  E --> Tools
  Agent -- 이벤트 --> BUS
  GW --> Community
  GW -- 새 댓글·쪽지·알림 --> HUB --> WS
  Tools & Community & LOG --> DB[(SQLite WAL)]
```

### 레이어
| 레이어 | 위치 | 책임 |
|---|---|---|
| Router | `app/routers/*` | HTTP/WS 입출력, 인증 의존성(`current_user`/`optional_user`), 실시간 push 트리거. 비즈니스 로직 없음 |
| Agent | `app/agents/*` | 의도 분석 → 계획 → 실행 → 판단 → 재계획 → 응답. Planner(무엇을)와 Worker(어떻게·재시도)를 분리 |
| Tool | `app/tools/*` | 외부 API 4 + 로컬 3. 예외를 던지지 않고 `{ok:false, error:{code,message}}`로 실패를 돌려줌 |
| Domain | `app/domain/*`, `app/community/*` | 코스·계획·실현 가능성 계산, 커뮤니티 규칙(익명 번호·점수·담기 연동) |
| 관측 | `app/events/bus.py`, `agents/logging_agent.py` | 실행 이벤트 발행 → 로깅 Agent가 세션별 저장·규칙 판정(LLM 0회), 이상일 때만 LLM 진단을 **따로** 저장 |
| 실시간 | `app/community/realtime.py` | user_id → 소켓 집합, 글 방(room) 구독, 동시 전송 + 끊긴 소켓 정리 |

### 이동 · 주변 · 여행 (카카오 로컬 + TMAP)
- **Tool**: `kakao_search_places`(장소→좌표), `kakao_category_search`(주변 카페·맛집·볼거리·문화시설·역), `tmap_walk_route`(도보), `tmap_transit_route`(버스·지하철: 시간·환승·요금·노선).
- **`domain/routes.py`**: 미션 장소 좌표 확인(없으면 카카오 검색) → 구간마다 1.2km 이하는 도보, 넘으면 대중교통(`mode=auto`). 출발지(장소 이름) 지정 가능, GPS 는 받지 않는다. 외부 호출은 주입받은 `call` 로만 해서 API 는 바로, Agent 는 Worker 경유(이벤트·재시도)로 쓴다.
- **캐시**: `geo_cache`(장소 좌표) · `route_cache`(구간 경로, 7일). 같은 코스 경로를 다시 열면 외부 API 를 다시 부르지 않는다.
- **예상값**: 키가 없거나 대중교통 API 가 실패하면 직선거리 기반 예상 시간(`estimated: true`)으로 답하고 화면·답변에 '예상'이라고 표시한다. 대중교통 API 는 TMAP 에서 별도 사용 신청이 필요할 수 있다(`pnpm check:api` 로 확인).
- **API(회원 전용)**: `GET /api/courses/{id}/route?mode=auto|walk|transit&origin=` · `GET /api/routes?from=&to=&mode=` · `GET /api/places/search?q=` · `GET /api/places/nearby?lat=&lng=&category=` · `GET /api/trips/suggest?area=`
- **토마 의도**: `route_guide` · `nearby` · `trip_suggest` — [docs/agent-and-tools.md](../docs/agent-and-tools.md) 참고.

### 커뮤니티 흐름
- **카테고리 체계**: `app/domain/categories.py` — 대분류 `tour·challenge·course·dukku` → 소분류. 코스 문서에 `category/subcategory`(+ 챌린지 `duration_label`)를 저장하고, 예전 6분류 값은 `normalize()`와 시작 시 `migrate_categories()`로 바꿉니다. `GET /api/courses?category=&sub=`.
- **게시판 = 카테고리**: 코스 · 투어 · 챌린지 · 덕꾸 · 자유. 예전 게시판 id `pilgrim`은 `tour`로 옮기고 요청에서도 별칭으로 받습니다.
- **글 타입별 요약 박스**: `course`(첨부 코스 미니 박스) · `place`=투어(투어 종류·작품·장면·장소·팁, 성지순례·촬영지만 작품 필수) · `challenge`(목표·기간 당일~장기·난이도·규칙·참여/완료) · `dukku`(최애 조합·손민수·꾸미기, 대상·출처·재료/아이템) · `free`. payload는 서버에서 정제(`_clean_payload`)해 저장합니다.
- **코스 담기 연동**: 코스 글을 '담기' 하면 `post_saves` + 첨부 코스를 `saved_courses(source_post_id)`에 넣고, 빼면 같이 뺍니다. 보관함에서 코스를 여러 개 빼면 코스가 하나도 안 남은 글의 담기 표시도 풀립니다.
- **에타식 익명 댓글**: 글 안에서 처음 쓴 순서대로 `익명1, 익명2…`, 글쓴이는 `익명(글쓴이)`. 답글은 1단계로 접고, 답글이 달린 댓글은 '삭제된 댓글'로 자리를 남깁니다.
- **점수·랭킹**: 글 점수 = 공감×3 + 담기×4 + 댓글×2 + 챌린지 참여×3 + 완료×5 + 조회÷10. 성덕 점수 = 익명 아닌 내 글 점수 합 + 내가 완료한 챌린지×5. 주간/월간/전체.
- **실시간(WebSocket `/api/ws?token=`)**: `hello`(안 읽은 수) · `dm:new` · `dm:read` · `dm:typing` · `presence` · `comment:new` · `comment:deleted` · `post:counts` · `notify`. 비로그인도 글 방 구독은 가능.
- **게스트/회원**: `member_user` 의존성(`MEMBER_ONLY`) — 비용이 드는 `POST /api/chat`(+ 시간당 상한 `chat_quota`), `POST /api/plans/{id}/calendar`, `/api/logs/*`, 커뮤니티 읽기 API 에 적용. 게시판 목록은 게스트에게 이름·글 수만(`locked: true`).
- **인증**: PBKDF2-HMAC-SHA256(12만 회, 사용자별 salt) + `user_id.exp.HMAC` 서명 토큰. 로그인 실패 메시지는 아이디 존재 여부를 구분하지 않습니다.

---

## 3. DB 설계 (ERD)

```mermaid
erDiagram
  users ||--o{ posts : "작성"
  users ||--o{ comments : "작성"
  users ||--o{ post_likes : "공감"
  users ||--o{ post_saves : "담기"
  users ||--o{ challenge_joins : "참여"
  users ||--o{ saved_courses : "보관"
  users ||--o{ messages : "보냄(sender_id)"
  users ||--o{ messages : "받음(receiver_id)"
  users |o--o{ courses : "author_id"
  users |o--o{ plans : "user_id"
  boards ||--o{ posts : ""
  posts ||--o{ comments : "CASCADE"
  comments |o--o{ comments : "parent_id (답글)"
  posts ||--o{ post_courses : "CASCADE"
  courses ||--o{ post_courses : "첨부"
  posts ||--o{ post_likes : "CASCADE"
  posts ||--o{ post_saves : "CASCADE"
  posts ||--o{ challenge_joins : "CASCADE"
  courses ||--o{ saved_courses : ""
  posts |o--o{ saved_courses : "source_post_id"
  courses ||--o{ plans : "원본"
  plans ||--o| shares : "공유 카드"
  courses ||--o{ reactions : "device 반응"
  plans |o--o{ calendar_events : ""
  run_logs }o--|| run_verdicts : "run_id"

  users { TEXT id PK
    TEXT username UK
    TEXT nickname
    TEXT password_hash
    TEXT salt
    TEXT bio
    TEXT created_at }
  boards { TEXT id PK
    TEXT name
    TEXT post_type "course|place|challenge|dukku|free"
    INT sort }
  posts { INT id PK
    TEXT board_id FK
    TEXT user_id FK
    TEXT type
    TEXT title
    TEXT body
    JSON payload "요약 박스"
    INT anonymous
    INT views
    TEXT created_at }
  post_courses { INT post_id PK
    TEXT course_id PK
    INT position }
  comments { INT id PK
    INT post_id FK
    TEXT user_id FK
    INT parent_id FK
    TEXT body
    INT anonymous
    INT deleted }
  post_likes { INT post_id PK
    TEXT user_id PK }
  post_saves { INT post_id PK
    TEXT user_id PK }
  challenge_joins { INT post_id PK
    TEXT user_id PK
    TEXT status "joined|done" }
  saved_courses { TEXT user_id PK
    TEXT course_id PK
    INT source_post_id FK }
  messages { INT id PK
    TEXT sender_id FK
    TEXT receiver_id FK
    TEXT body
    TEXT read_at }
  courses { TEXT id PK
    JSON data "category·subcategory·미션·관계 근거"
    TEXT author_id FK }
  plans { TEXT id PK
    TEXT course_id
    JSON data "미션 선택·기록"
    TEXT visit_date
    TEXT start_time
    TEXT end_time }
  run_logs { INT id PK
    TEXT session_id
    TEXT run_id
    INT seq
    TEXT type
    JSON payload }
  run_verdicts { TEXT run_id PK
    JSON verdict
    JSON diagnosis "이상일 때만" }
```

| 인덱스 | 쓰는 곳 |
|---|---|
| `idx_posts_board (board_id, id DESC)` | 게시판 최신순 페이지(키셋 `before`) |
| `idx_comments_post (post_id, id)` | 글 상세 댓글, 댓글 수 |
| `idx_messages_pair (sender_id, receiver_id, id)` | 쪽지방, 쪽지함 |
| `idx_messages_receiver (receiver_id, read_at)` | 안 읽은 쪽지 수(접속마다) — 커버링 인덱스 |
| `idx_logs_session`, `idx_logs_run (run_id, seq)` | 로그 상세, 로깅 Agent 실행 단위 판정 |
| 복합 PK `post_likes/post_saves/challenge_joins (post_id, user_id)` | 카운트·'내가 눌렀나' 확인을 인덱스로 |

설계 메모
- 코스·계획 본문은 버전이 자주 바뀌는 문서라 JSON 컬럼으로 두고, 조회·조인에 쓰는 키(`visit_date`, `start_time`, `course_id`)만 컬럼으로 뺐습니다.
- 커뮤니티는 집계·조인이 많아 정규화했고, `ON DELETE CASCADE` + `PRAGMA foreign_keys=ON` 으로 글 삭제 시 반응이 같이 지워집니다.
- 기존 DB 파일은 시작 시 `ALTER TABLE … ADD COLUMN`(있으면 무시)으로 이어서 씁니다.

---

## 4. 트러블슈팅 (직접 재현 · 측정)

처음 구현(v0)을 `scripts/bench_troubleshooting.py`에 **그대로 남겨 두고**, 같은 데이터에서 지금 구현과 비교했습니다. `pnpm bench:api`로 다시 잴 수 있습니다.

> 측정 환경: Windows 11 · Python 3.12.10 · SQLite 3.49.1 · 회원 300 / 글 4,000 / 공감 40,000 / 댓글 60,000 / 쪽지 29,943 / 실행 로그 120,000 · 5회 중앙값. 원본 결과: [`docs/bench-result.md`](../docs/bench-result.md)

| # | 문제 | 개선 전 | 개선 후 | 배율 |
|---|---|---:|---:|---:|
| 1 | 커뮤니티 피드 N+1 (글 20개) | 46.15 ms · 쿼리 211회 | **0.63 ms** · 3회 | ×73 |
| 2 | 점수 랭킹 Top 20 (전체 기간) | 10,092 ms · 쿼리 20,001회 | **91 ms** · 4회 | ×110 |
| 3 | 외래키 인덱스 누락 (조회 200회) | 댓글 491 ms / 로그 1,186 ms / 안읽음 51 ms | **8.2 / 3.2 / 0.7 ms** | ×60 / ×377 / ×75 |
| 4 | 로깅 Agent 이벤트별 커밋 (600개) | 1,322.6 ms (2.2 ms/건) | **7.5 ms** (0.013 ms/건) | ×176 |
| 5 | 쪽지함 목록 | 17.4 ms · 쿼리 499회 | **6.6 ms** · 1회 | ×2.7 |
| 6 | WebSocket 브로드캐스트 (200명, 느린 소켓 1개) | 308 ms | **0.5 ms** | ×584 |

### #1 피드 N+1
- **증상**: 게시판 첫 화면이 글이 늘수록 느려짐. SQL 로그를 켜 보니 글 1개에 10개 넘는 쿼리(작성자·공감·담기·댓글·참여·완료·내가 눌렀나×3·첨부 코스×N).
- **원인**: 목록을 가져온 뒤 파이썬 루프에서 글마다 조회(N+1). 첨부 코스도 코스마다 따로 조회.
- **해결**: 카운트와 '내 상태'를 상관 서브쿼리로 **한 SQL**에 넣고(`POST_SELECT`), 첨부 코스는 `post_id IN (…)`으로 **한 번에**. 211회 → 3회.
- **확인**: `QueryCounter`(sqlite trace)로 쿼리 수를 세어 표에 함께 기록. 응답 형태가 같은지 `test_community.py`로 검증.

### #2 랭킹 계산 — 두 번 고침
| 단계 | 방식 | 시간 |
|---|---|---:|
| v0 | 모든 글을 가져와 파이썬에서 글마다 카운트 5회 → 정렬 | 10,092 ms |
| v1 | #1의 `POST_SELECT`에 `ORDER BY score` | 152 ms |
| v2 (현재) | 테이블별 `GROUP BY` 집계 1회로 점수 계산 → **상위 20개만** 상세 조회 | **91 ms** |

v1은 쿼리 수는 줄었지만 상관 서브쿼리 7개가 **모든 글**에 돌았습니다(글 수 × 7번 인덱스 탐색). 점수만 먼저 집계하고 상세는 20개에만 붙이는 2단계로 바꿨고, 같은 집계(`AGG_CTE`)를 성덕 랭킹·커뮤니티 코스 목록에서도 씁니다. 다음 단계 후보: 점수를 반응 시점에 갱신하는 `post_scores` 테이블(쓰기 비용 ↔ 읽기 비용 교환).

### #3 외래키 인덱스 누락
- **증상**: 데이터가 늘자 글 상세·로그 상세가 눈에 띄게 느려지고, WebSocket 접속(안 읽은 쪽지 수 계산)마다 지연.
- **원인**: SQLite는 외래키에 인덱스를 자동으로 만들지 않음. `EXPLAIN QUERY PLAN`이 `SCAN comments`, `SCAN run_logs`.
- **해결**: `comments(post_id, id)`, `run_logs(run_id, seq)`, `messages(receiver_id, read_at)` 추가 → `SEARCH … USING INDEX`. 안 읽은 수는 **커버링 인덱스**라 테이블을 읽지 않음.

### #4 로깅 Agent — 이벤트마다 커밋
- **증상**: Agent 한 번 실행(이벤트 12~20개)에 로깅만 30~40 ms. 로깅 Agent는 '메인 Agent를 막지 않는다'가 요구사항이라 문제.
- **원인**: 기본 저널 모드(DELETE) + `synchronous=FULL`에서 **커밋마다 fsync 2~3회**. 이벤트 단위 커밋은 유실 방지를 위해 유지해야 함.
- **해결**: `PRAGMA journal_mode=WAL` + `synchronous=NORMAL`. 커밋은 WAL 파일 append만 하고 fsync는 체크포인트 때. 건당 2.2 ms → 0.013 ms. 덤으로 읽기(로그 화면)가 쓰기를 막지 않음.
- **트레이드오프**: `NORMAL`은 전원 차단 시 마지막 트랜잭션 몇 개를 잃을 수 있음(DB 손상은 없음) — 실행 로그 특성상 허용.

### #5 쪽지함 목록
상대마다 '마지막 쪽지 + 안 읽은 수'를 조회하던 것을 `UNION ALL`(보낸/받은) → `GROUP BY peer`에서 `MAX(id)`·`SUM(unread)`를 같이 구하는 한 쿼리로 바꿨습니다. 처음 고친 버전은 안 읽은 수를 상관 서브쿼리로 남겨 둬서 효과가 작았고(×1.3), 집계에 합친 뒤 ×2.7이 됐습니다. 인프로세스 SQLite라 왕복 비용이 작아 배율이 낮은 편이고, 네트워크 DB라면 499회 왕복 제거가 훨씬 크게 작동합니다.

### #6 WebSocket 브로드캐스트
- **증상**: 모바일 회선이 느린 사용자 한 명이 글 방에 있으면, 같은 방의 다른 사람들도 새 댓글을 늦게 받음.
- **원인**: `for s in sockets: await s.send_json(...)` 순차 전송 → 느린 소켓이 뒤 사람들을 막음. 끊긴 소켓에서 예외가 나면 나머지는 아예 못 받음.
- **해결**: `asyncio.gather(..., return_exceptions=True)`로 동시 전송, 실패한 소켓은 허브에서 제거(`Hub._send_all`). 정상 소켓 최대 수신 지연 308 ms → 0.5 ms. `test_hub_slow_socket_does_not_block_others`로 회귀 방지.

### 그 밖에 고친 것 (기능 버그)
| 증상 | 원인 | 해결 |
|---|---|---|
| "가능해?"가 공지 질문으로 분류 | 공지 의도 정규식에 '가능' 포함 | 정규식에서 제거, 시나리오 테스트 추가 |
| 공지 검색이 '영상 촬영 불가'를 못 찾음 | 해시 임베딩이 주제어 일치를 약하게 반영 | 주제어 일치 시 +0.25 가산 |
| 응답 `verdict` 키 충돌 | 로그 판정과 공지 판정이 같은 키 | 공지 쪽을 `notice_verdict`로 분리 |
| 카테고리 개편 후 예전 코스·게시판이 안 보임 | 저장된 JSON 의 category 가 예전 값(sungji 등), 게시판 id `pilgrim` | 시작 시 `migrate_categories()`·`ensure_boards()`로 변환, 요청의 예전 값도 별칭 처리 |
| 게시판 시드 재실행 시 `FOREIGN KEY constraint failed` | `INSERT OR REPLACE`는 내부적으로 DELETE → 자식 글이 있는 게시판 삭제 시도 | `ON CONFLICT DO UPDATE`(upsert)로 변경 |
| 커뮤니티 컬럼 추가 후 계획 저장 실패 | `INSERT INTO plans VALUES(?×7)` 위치 기반 삽입 | 컬럼명을 명시한 INSERT |

---

## 5. 디렉터리
```
app/
  main.py            앱·라우터·예외 처리·시드
  config.py          환경 변수 (비밀값은 env 로만)
  db.py              스키마·인덱스·WAL·마이그레이션
  agents/            nlu · planner · worker · engine(LangGraph) · responder · memory · logging_agent · llm
  tools/             base(레지스트리) · kopis · places(kakao 검색/tmap 도보) · transit(tmap 대중교통·kakao 카테고리) · geo · notices(RAG) · calendar · http
  domain/            categories(대분류·소분류) · courses · plans · feasibility · routes(동선·길찾기·주변·여행 제안)
  community/         auth · posts · library(코스 담기) · messages · realtime(Hub) · seed
  routers/           chat · plans · courses · logs · meta · auth · community · messages · ws
scripts/             check_connections · compare_modes · bench_troubleshooting
tests/               test_smoke · test_scenarios · test_units · test_community
```
에이전트 하네스: [`CLAUDE.md`](CLAUDE.md), 서브 에이전트 [`.claude/agents/`](.claude/agents/).
