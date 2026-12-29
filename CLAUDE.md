# 덕카이브 (DUCKCHIVE) — 루트 하네스

덕질을 코스·미션으로 바꿔 기록하고 자랑하고 퍼뜨리는 모바일 우선 웹앱. 기획 근거: `덕카이브_기획서.pdf`, `덕카이브_기능설계.pdf`, `AI코어프로젝트_3회차_요구사항정의서.pdf`.

## 구성 (각각 독립된 루트 에이전트 하네스를 가진다)
| 영역 | 경로 | 하네스 |
|---|---|---|
| 프론트엔드 (Vue 3 + Vite) | `frontend/` | `frontend/CLAUDE.md`, `frontend/.claude/agents/*` |
| 백엔드 · 회원/커뮤니티/실시간 (Spring Boot 4.2 + PostgreSQL) | `core-api/` | `core-api/CLAUDE.md`, `core-api/.claude/agents/*` |
| 백엔드 · AI 에이전트/코스/일정 (FastAPI + LangGraph) | `backend/` | `backend/CLAUDE.md`, `backend/.claude/agents/*` |
| 디자인 시스템 패키지 | `packages/design` (`@duckchive/design`) | `packages/design/CLAUDE.md` |
| 공용 설정 패키지 | `packages/config` (`@duckchive/config`) | — |
| 실행 환경 · 관측 (Docker, Nginx, Prometheus, Grafana, CI) | `docker/`, `docker-compose.yml`, `.github/workflows` | `core-api/.claude/agents/ops-agent.md` |

## 규칙
- 패키지 매니저는 **pnpm** 만 쓴다(`package-lock.json`/`yarn.lock` 금지). 내부 패키지는 `workspace:*` 로 참조한다.
- 프론트 · core-api · backend 는 서로의 코드를 import 하지 않는다. 계약은 `/api/*` JSON 과 `docs/api-spec.md` 뿐이다. 서버 간 호출은 `/internal/*` (내부 토큰) 만 쓴다.
- `/api` 경로를 어느 서버가 맡는지는 `CORE_PATHS`(`packages/config/src/vite.preset.js`)와 `docker/nginx/default.conf` 두 곳을 같이 고친다.
- 색·간격·컴포넌트·카테고리·상수는 앱 안에서 만들지 말고 `@duckchive/design`, `@duckchive/config` 에서 가져온다.
- 비밀값은 환경변수로만. 화면·로그에 키와 원본 오류를 노출하지 않는다.
- 작업은 해당 영역 루트 에이전트가 맡고, 도메인 세부는 그 영역의 서브 에이전트(`.claude/agents`)에 위임한다.

## 실행
```
pnpm install                # 워크스페이스 (frontend, packages/*) — 패키지 매니저는 pnpm 고정
cd backend && python -m venv .venv && .venv/Scripts/pip install -r requirements.txt
cp .env.example .env        # 비밀값은 루트 .env 하나로 (두 서버가 같이 읽음)
pnpm dev:api                # agent-api  http://127.0.0.1:8000  (Swagger: /docs)
pnpm dev:core               # core-api   http://127.0.0.1:8080  (JDK 21+, 임베디드 PostgreSQL 자동)
pnpm dev                    # 웹         http://localhost:5173  (CORE_PATHS → 8080, 나머지 /api → 8000)
pnpm test:api · pnpm test:core
docker compose up -d --build  # 전체 스택 + Prometheus/Grafana (docs/ops/README.md)
pnpm capture · pnpm docs:images  # README 화면 캡처 · 문서 이미지 다시 그리기
```
