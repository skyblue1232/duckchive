<p align="center">
  <img src="docs/images/hero.png" alt="덕카이브 — 덕질을 잘하면, 성덕이 된다." width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Spring_Boot-4.2-6DB33F?logo=springboot&logoColor=white" alt="Spring Boot">
  <img src="https://img.shields.io/badge/Java-21-ED8B00?logo=openjdk&logoColor=white" alt="Java 21">
  <img src="https://img.shields.io/badge/PostgreSQL-Flyway-4169E1?logo=postgresql&logoColor=white" alt="PostgreSQL">
  <img src="https://img.shields.io/badge/FastAPI-LangGraph-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/Vue-3-4FC08D?logo=vuedotjs&logoColor=white" alt="Vue 3">
  <img src="https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white" alt="Docker">
  <img src="https://img.shields.io/badge/Prometheus-Grafana-E6522C?logo=prometheus&logoColor=white" alt="Prometheus">
</p>

**덕카이브**는 덕질을 **코스(미션 묶음)** 로 바꿔 주는 모바일 우선 웹앱입니다. 코스를 담고 해내고, **성덕 카드**로 자랑하고, 커뮤니티에서 코스 · 챌린지 · 성지를 나눕니다.
현장에서는 픽셀 토마토 **토마**(AI 도우미)가 "공연 전에 어디까지 갈 수 있어?" 같은 질문에 실제 이동 시간과 마감을 계산해서 답합니다.

<p align="center">
  <img src="docs/screenshots/m-home.png" width="19%" alt="홈">
  <img src="docs/screenshots/m-dex.png" width="19%" alt="도감">
  <img src="docs/screenshots/m-chat.png" width="19%" alt="토마 채팅">
  <img src="docs/screenshots/m-me.png" width="19%" alt="성덕 카드">
  <img src="docs/screenshots/m-community.png" width="19%" alt="커뮤니티">
</p>

> 데모 계정 `tomaduck` / `duckduck` · 화면은 `pnpm capture` 로 실제 앱을 띄워 찍은 것입니다.

---

## 🍅 이용 가이드

<p align="center"><img src="docs/images/manual.png" alt="덕카이브 이용 가이드 6단계" width="100%"></p>

| 덕질 카테고리 | 뜻 | 예시 |
|---|---|---|
| 📍 **투어** | 장소를 도는 덕질 | 생카 투어 · 성지순례 · 촬영지 · 팝업 |
| ⛰️ **챌린지** | 목표를 정해 해내는 덕질 (당일 ~ 몇 년) | 하루 생카 5곳 · 1년 동안 매주 앨범 듣기 |
| 🚩 **코스** | 하루 ~ 며칠 동선을 짠 덕질 | 공연 날 동선 · 덕질 여행 |
| 💗 **덕꾸** | 최애를 따라 하고 꾸미는 덕질 | 최애 조합 · 손민수 · 굿즈 꾸미기 |

---

## ✨ 이번에 바뀐 것 — 서버를 Spring Boot 로 나누고, 운영을 검증했어요

처음에는 FastAPI 서버 하나가 AI · 코스 · 회원 · 커뮤니티 · 실시간을 SQLite 하나로 모두 맡았습니다. 사용자가 늘면 먼저 버거워지는 쪽(동시 쓰기, 실시간 연결, 다른 서버 장애의 전파)을 **Spring Boot + PostgreSQL** 로 떼어 냈습니다.

| | 전 | 후 |
|---|---|---|
| 회원 · 커뮤니티 · 쪽지 · 실시간 | FastAPI + SQLite | **core-api — Spring Boot 4.2 · Java 21 · PostgreSQL** |
| AI 에이전트 · 코스 · 일정 | FastAPI | FastAPI (그대로) — 내부 API `/internal/courses` 추가 |
| 인증 | 서버 전용 토큰 | **JWT(HS256)** 하나로 두 서버 공용, 옛 비밀번호 해시는 로그인 때 bcrypt 로 업그레이드 |
| 반응 수 | 카운터 갱신 | 행 저장 + COUNT, 토글은 `DELETE → INSERT … ON CONFLICT` |
| 다른 서버 장애 | 같이 느려짐 | **타임아웃 · 서킷브레이커 · stale 캐시**로 격리 |
| 실시간 | 요청 처리 중 바로 전송 | **커밋 후(AFTER_COMMIT)** 에만 전송, 느린 소켓은 크기 · 시간 한도로 정리 |
| 추적 · 관측 | 로그 | `X-Request-Id` 로 두 서버를 한 줄 추적, **Prometheus · Grafana** 대시보드 |
| 실행 | 로컬 프로세스 | **Docker Compose**(Nginx · Postgres · 두 서버 · 관측), **GitHub Actions CI** |

**프론트 화면 코드(`frontend/src`)는 한 줄도 고치지 않았습니다.** 바뀐 건 개발 프록시의 경로 규칙뿐입니다. 응답 형식(snake_case, `{detail}` 오류, 422)을 FastAPI 시절과 똑같이 맞추고, FastAPI 의 커뮤니티 테스트 시나리오를 Spring 통합 테스트로 옮겨 계약이 같은지 확인했습니다. 개발 프록시에서 `VITE_CORE_TARGET=off` 한 줄이면 예전 구조로 되돌아갑니다.

---

## 🗺️ 서버 구조

<p align="center"><img src="docs/images/architecture.png" alt="서버 아키텍처 — AWS EC2 · Docker Compose · Nginx · Spring Boot · FastAPI · PostgreSQL · Prometheus · Grafana" width="100%"></p>

- **AWS EC2 한 대**에 Docker Compose 로 올립니다. GitHub Actions 에서 테스트를 통과한 이미지만 Docker Hub 에 올리고, EC2 는 `docker compose pull && up -d` 로 받습니다.
- 브라우저는 **Nginx 하나**만 봅니다. `/api/auth · community · messages · ws` 는 core-api, 나머지 `/api` 는 agent-api 로 갑니다. 같은 규칙이 개발 프록시(`CORE_PATHS`)에도 있습니다.
- core-api 는 코스를 직접 갖지 않고 ID 만 저장합니다. 화면에 필요한 코스 요약은 agent-api 내부 API 로 **한 번에 묶어** 가져오고, 캐시합니다.
- 쓰기는 JPA, 목록 · 인기 글 같은 읽기는 JdbcClient 집계 SQL 로 나눠 **N+1 없이 화면당 고정된 쿼리 수**로 처리합니다.

---

## 📊 운영 검증 — 장애와 동시성을 재현해 쟀어요

<p align="center"><img src="docs/images/ops-results.png" alt="운영 검증 결과" width="100%"></p>

| 검증 | 결과 |
|---|---|
| 같은 글에 100명 동시 좋아요 | 단순 카운터 **6/100**(94건 유실) → 덕카이브 **100/100** |
| 한 사람이 20번 연타 | 확인 후 INSERT **11건 500** → 덕카이브 **오류 0** |
| 코스 서버가 2초씩 지연 | 보호 없음 매번 ≈2,000ms → **4번 만에 서킷 OPEN, 이후 0ms** 대체 응답, 5초 뒤 자동 회복 |
| 통합 테스트 | core-api **25/25** (임베디드 PostgreSQL · 실제 HTTP · WebSocket) · agent-api pytest **92/92** |

수치는 테스트가 남긴 JSON(`docs/ops/results`) 그대로이고, `pnpm test:core` → `pnpm docs:images` 로 다시 만들 수 있습니다. 운영 기준 · 장애 대응 메모 · 다음 단계는 **[docs/ops/README.md](docs/ops/README.md)** 에 있습니다.

---

## 🤖 AI 에이전트 하네스로 개발했어요

이 저장소는 **Claude Code 에이전트 하네스**를 직접 설계해서 개발했습니다. 사람이 팀을 나누듯 영역마다 **루트 에이전트**를 두고, 그 아래 도메인별 **서브 에이전트**에게 일을 나눠 맡깁니다.

```
CLAUDE.md                         루트 — 영역 지도, 공통 규칙(pnpm 고정 · 비밀값 · 계약은 /api JSON 뿐)
├─ frontend/CLAUDE.md             + 서브 에이전트 6  (design-system · chat-ui · community-ui · plans-ui · pwa · devtools-ui)
├─ backend/CLAUDE.md              + 서브 에이전트 7  (agent-flow · tools · logging · plans · community · api · qa)
├─ core-api/CLAUDE.md             + 서브 에이전트 7  (auth · community · realtime · boundary · data · qa · ops)
└─ packages/design/CLAUDE.md      디자인 시스템 규칙
```

- **규칙을 문서로 고정했습니다.** 각 루트 문서에 깨지면 안 되는 규칙을 적었습니다. 예: "Tool 은 예외를 던지지 않는다", "반응은 행으로 저장하고 수는 COUNT", "코스 조회는 `CourseCatalog` 만 거치고 절대 예외를 던지지 않는다", "실시간 이벤트는 커밋 후에만". 에이전트가 바뀌어도 같은 기준으로 일합니다.
- **책임 범위를 나눴습니다.** 서브 에이전트마다 맡는 파일과 협업 상대를 정해 두어, 예를 들어 JWT 클레임을 바꾸면 auth-agent 문서가 FastAPI 쪽 검증 코드와 테스트를 같이 보라고 알려 줍니다.
- **검증 절차가 들어 있습니다.** 변경 → 어느 테스트를 돌리고 → 어떤 측정값과 그림을 갱신할지까지 하네스에 적혀 있어서, 이번 Spring 전환도 이 절차대로 진행했습니다.

---

## 🚀 실행

### 한 번에 (Docker)
```bash
cp .env.example .env              # SECRET_KEY(32바이트 이상) · INTERNAL_TOKEN · POSTGRES_PASSWORD
docker compose up -d --build
# 웹 http://localhost:8088 · Grafana http://localhost:3000 · Prometheus http://localhost:9090
```

### 개발 모드
```bash
pnpm install                                    # pnpm 10+ (corepack enable)
cd backend && python -m venv .venv && .venv/Scripts/pip install -r requirements.txt && cd ..   # macOS/Linux: .venv/bin/pip
cp .env.example .env                            # 루트 .env 하나를 두 서버가 같이 읽음
cp frontend/.env.example frontend/.env

pnpm dev:api      # agent-api  http://127.0.0.1:8000  (Swagger /docs)
pnpm dev:core     # core-api   http://127.0.0.1:8080  (JDK 21+, 임베디드 PostgreSQL 이 자동으로 뜸)
pnpm dev          # 웹         http://localhost:5173

pnpm test:api     # agent-api pytest
pnpm test:core    # core-api 통합 테스트 (동시성 · 장애 측정 포함)
pnpm capture      # 세 서버를 띄운 상태에서 README 화면 캡처
pnpm docs:images  # 이용 가이드 · 아키텍처 · 운영 검증 그림 다시 그리기
```

### 환경변수 (루트 `.env`)
| 키 | 용도 | 없으면 |
|---|---|---|
| `SECRET_KEY` | JWT 서명(두 서버 공용), **32바이트 이상** | 개발용 기본값 (운영 금지) |
| `INTERNAL_TOKEN` | core-api → agent-api 내부 호출 인증 | 개발용 기본값 |
| `GMS_KEY` | LLM (SSAFY GMS 키 하나) — 의도 분석 · Tool 선택 · 진단 | 규칙 경로로 동작 |
| `KOPIS_API_KEY` | [KOPIS](https://www.kopis.or.kr) 공연 · 공연장 | 예시 데이터 (`DEMO_MODE=true`) |
| `KAKAO_REST_API_KEY` | [카카오 로컬](https://developers.kakao.com/docs/ko/local/dev-guide) 장소 검색 · 주변 | 예시 데이터 |
| `TMAP_APP_KEY` | [TMAP](https://tmapapi.sktelecom.com) 보행 · 대중교통 경로 | 직선거리 추정 |
| `MEMBER_ONLY` / `CHAT_PER_HOUR` | 게스트 제한 · 회원당 시간당 AI 대화 수 (기본 `true` / `60`) | — |
| `POSTGRES_PASSWORD` · `GRAFANA_ADMIN_PASSWORD` | docker compose 용 | compose 가 시작을 거부 |

키가 없어도 `DEMO_MODE=true`(기본)면 **예시 데이터 · 추정값**으로 동작하고 화면에 '예시/추정'으로 표시합니다. 프론트 연결은 `frontend/.env` 의 `VITE_API_TARGET`(agent-api) · `VITE_CORE_TARGET`(core-api, `off` 면 전부 agent-api) 입니다.

---

## 🔒 게스트 / 회원
| | 게스트 | 회원 |
|---|---|---|
| 홈 · 도감 · 코스 보기/만들기 · 내 일정 · 성덕 카드 | ● | ● |
| 토마 AI 대화 (LLM · 외부 API 비용) | 🔒 | ● (시간당 `CHAT_PER_HOUR`회) |
| 커뮤니티 글 · 댓글 · 이번 주 인기 글 (게스트는 게시판 이름 · 글 수만) | 🔒 | ● |
| 글쓰기 · 스크랩 · 쪽지 · 실시간 알림 | 🔒 | ● |

<details>
<summary><b>기능 전체 목록</b> (AI 코어 프로젝트 요구사항 F3001–F3023, NF3001–NF3007)</summary>

- ● Tool 9종 등록(외부 API 툴 6 + 로컬 서버 툴 3), 공통 `ok/data | ok=false/error` 응답
- ● 카카오 로컬 + TMAP 연동: 코스 상세 **이동 경로**(구간마다 도보/버스 · 지하철, 출발지 지정, 교통비 · 환승, 카카오맵 길찾기 링크), 코스 만들기 **장소 검색**, 토마 **길찾기 · 주변 장소 · 여행 코스 제안**
- ● 메인 Agent: 분석 → 계획 → 실행 → 판단 → (재계획) → 응답 (LangGraph), 대화 맥락 유지, 재계획 상한 3
- ● 이벤트 발행 + 로깅 Agent(LLM 없이 세션별 저장), 로그 목록 · 상세 · 삭제(수정 API 없음)
- ● 계획 저장 · 조회 · 수정 · 삭제, 같은 날 겹침은 저장하되 알림
- ● 토마 대화는 하나로 이어지고, 입력창 옆 **꼼꼼히 탐색** 토글로 답하는 방식을 고름 — 끄면 바로 짧게(basic), 켜면 할 일을 나눠 찾아보고 한 번 더 확인(pw). 꼼꼼히 탐색한 답에만 시각표 · 판단 근거 · 확정 · 토마가 한 일이 붙음
- ◆ F3020 이상 징후 판정(규칙) + 이상 시에만 LLM 진단(판정과 분리)
- ◆ F3021 Planner · Worker 구조(Worker 는 재시도 가능한 실패에서만 LLM), 전후 비교 스크립트
- ◆ F3022 공지 근거 검색 Tool(Chroma + 해시 임베딩; 근거 · 출처 · 공지일, 충돌 시 '확인 필요')
- ◆ F3023 캘린더 Tool(로컬 저장소 → Google Calendar 구현체 교체)
- ● 커뮤니티: 게시판 5종(코스 · 투어 · 챌린지 · 덕꾸 · 자유), 글 타입별 요약 박스, 에타식 익명 댓글 · 답글, 공감 · 스크랩 · 챌린지 참여, **이번 주 인기 글**(조회 · 공감 · 댓글 · 스크랩 · 참여를 합한 점수), 글에 붙은 코스로 바로 '나도 도전', 쪽지, WebSocket 실시간(새 댓글 · 쪽지 · 입력 중 · 읽음 · 접속 상태 · 알림)
- 기획서 기능: 도감(대분류 · 소분류 필터), 내 일정으로 담기(원본/내 기록 분리), 성덕 카드(원본 · 오늘의 미션 이중 진행률), 공유 링크 → 나도 도전
</details>

## 📁 구성
| 경로 | 내용 |
|---|---|
| `frontend/` | Vue 3 + Vite + Pinia (PWA, 모바일 탭바 ↔ 데스크톱 레일) — [frontend/README.md](frontend/README.md) |
| `core-api/` | Spring Boot 4.2 — 회원 · 커뮤니티 · 쪽지 · 실시간, PostgreSQL · Flyway, 통합 테스트 |
| `backend/` | FastAPI + LangGraph — 토마 에이전트 · Tool · 로깅 Agent · 코스 · 일정 — [backend/README.md](backend/README.md) |
| `packages/design` · `packages/config` | 디자인 토큰 · 픽셀 스프라이트 · 컴포넌트 / 카테고리 · 상수 · Vite 프리셋 |
| `docker/` · `docker-compose.yml` · `.github/workflows` | Nginx · Prometheus · Grafana · CI |
| `docs/` | [API 명세](docs/api-spec.md) · [운영 문서](docs/ops/README.md) · [요구사항](docs/requirements.md) · [Agent/Tool 설계](docs/agent-and-tools.md) · [검증 결과](docs/verification.md) · [성능 전후](docs/bench-result.md) · [개발자 가이드](docs/dev-guide.md) |

## 알려진 한계
- 시드(코스 · 공연 · 공지)는 시연용 **예시 데이터**입니다.
- 외부 API 로 확인할 수 없는 값(대기 시간, 운영 여부)은 단정하지 않고 '조건부 가능 / 확인 필요'로 안내합니다.
- 내 일정은 아직 기기 ID 기준입니다(커뮤니티 · 쪽지는 계정 기준).
- WebSocket 허브는 core-api 한 대의 메모리에 있습니다. 여러 대로 늘리면 Redis Pub/Sub 중계가 필요합니다 → [다음 단계](docs/ops/README.md#5-다음-단계).
- 서버는 EC2 한 대입니다. 한 대가 멈추면 서비스도 멈추므로, 다음 단계는 무중단 배포(블루/그린)와 DB 분리(RDS)입니다 → [다음 단계](docs/ops/README.md#5-다음-단계).
