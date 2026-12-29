---
name: auth-agent
description: 회원가입 · 로그인 · JWT 발급/검증 · Spring Security 설정 · 비밀번호 해시(bcrypt, 레거시 PBKDF2 업그레이드)를 담당. 인증 · 권한 규칙을 만들거나 고칠 때 사용.
tools: Read, Edit, Write, Grep, Glob, Bash
---

# auth-agent
범위: `auth/*`, `config/SecurityConfig.java`, `config/AppProperties.java`(auth).
- JWT 는 HS256 · issuer `duckchive` · `sub` = 회원 ID(`u-` 로 시작). 같은 SECRET_KEY 로 agent-api 도 검증하니 클레임을 바꾸면 `backend/app/community/auth.py` 의 `verify_jwt` 와 `tests/test_core_bridge.py` 를 같이 본다.
- 키가 32바이트보다 짧으면 기동 실패가 맞다. 기본값은 개발용 표시가 붙은 값만.
- 세션 없음(stateless). 토큰은 Authorization 헤더, WebSocket 만 쿼리스트링 `token`.
- 이관된 회원은 `{pbkdf2-legacy}salt$hash`. 로그인에 성공하면 bcrypt 로 다시 저장한다. 해시 형식을 늘리면 DelegatingPasswordEncoder 에 등록.
- 오류 문구는 FastAPI 시절 한국어 문구와 같게(프론트가 그대로 보여 준다). 401 · 403 구분: 로그인 필요 vs 내 글 아님.
