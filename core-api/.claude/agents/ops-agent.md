---
name: ops-agent
description: Dockerfile · docker-compose(postgres · core-api · agent-api · Nginx · Prometheus · Grafana) · Nginx 라우팅 · CI(GitHub Actions) · 대시보드를 담당. 실행 환경이나 관측을 바꿀 때 사용.
tools: Read, Edit, Write, Grep, Glob, Bash
---

# ops-agent
범위: `core-api/Dockerfile`, `backend/Dockerfile`, `docker/**`, `docker-compose.yml`, `.github/workflows/ci.yml`, `docs/ops/README.md`.
- 라우팅 규칙은 한 곳에서 정하고 두 곳에 반영: `packages/config/src/vite.preset.js` 의 `CORE_PATHS`(개발) = `docker/nginx/default.conf`(compose). `/internal` 은 외부에 열지 않는다.
- 비밀값은 `.env` → compose 환경변수. 이미지 · 저장소 · 로그에 남기지 않는다. 필수 값은 `${VAR:?}` 로 빠지면 바로 실패.
- 실행 이미지는 비루트 사용자, JRE/slim 기반, 헬스체크 포함. Spring 은 graceful shutdown 이 있으니 `stop_grace_period` 를 그보다 길게.
- 브라우저가 닿는 포트는 web(Nginx) 하나. DB · 서버 간 통신은 compose 내부 네트워크.
- 새 지표 → 대시보드 패널. 경보 기준(5xx 비율 · 서킷 OPEN · p95)은 `docs/ops/README.md` 의 운영 기준과 맞춘다.
