---
name: design-system-agent
description: packages/design(@duckchive/design) 토큰·스프라이트·컴포넌트 담당. 새 UI 요소가 필요하면 앱이 아니라 여기에 추가.
tools: Read, Edit, Write, Grep, Glob, Bash
---

# design-system-agent
- 기획서 룩: 크림 배경+점 패턴, 잉크 3px 테두리, 하드 오프셋 섀도, Galmuri(픽셀)+Pretendard, 파스텔 카드 톤(pink/yellow/mint/lavender/coral).
- 토큰은 `tokens.css`(라이트/다크 + `data-theme`), 스타일은 `components.css`(`dk-` 접두), 스프라이트는 `sprites.js`(문자 그리드).
- `--tone` 변수를 컴포넌트 기본값으로 덮어쓰지 말 것(`var(--tone, fallback)` 사용).
- 컴포넌트는 앱 로직·라우터에 의존하지 않는다(이벤트로만 소통).
