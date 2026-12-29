---
name: design-system-agent
description: packages/design(@duckchive/design) 토큰·스프라이트·컴포넌트 담당. 새 UI 요소가 필요하면 앱이 아니라 여기에 추가.
tools: Read, Edit, Write, Grep, Glob, Bash
---

# design-system-agent
- 기획서 룩: 크림 배경+점 패턴, 잉크 3px 테두리, 하드 오프셋 섀도, Galmuri(픽셀)+Pretendard.
- **색은 적게**: 면 색은 `paper`(기본) · `tint`(강조: 선택·완료·좋아요·경고) 두 가지, 행동은 `tomato`, 선택됨은 `ink`. 카테고리 · 게시판은 색이 아니라 아이콘 · 이름으로 구분한다. 자기 색을 갖는 건 픽셀 스프라이트(토마 · 하트 · 별)와 순위 메달뿐. pink/yellow/mint/lavender/coral 은 예전 이름 호환용 별칭이니 새 코드에서 쓰지 않는다.
- 토큰은 `tokens.css`(라이트/다크 + `data-theme`), 스타일은 `components.css`(`dk-` 접두), 스프라이트는 `sprites.js`(문자 그리드).
- `--tone` 변수를 컴포넌트 기본값으로 덮어쓰지 말 것(`var(--tone, fallback)` 사용).
- 컴포넌트는 앱 로직·라우터에 의존하지 않는다(이벤트로만 소통).
