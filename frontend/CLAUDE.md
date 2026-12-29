# Frontend 루트 에이전트 하네스 (Vue 3 · Vite · Pinia)

역할: 화면 전체의 일관성(앱다운 UX·반응형·디자인 시스템 사용)을 지키고 도메인 서브 에이전트에 작업을 나눈다.

## 원칙
- **앱처럼**: 하단 탭바(가운데 FAB), 큰 제목 접힘 내비바, 바텀시트, 화면 전환 슬라이드, 누르면 눌리는 버튼, safe-area, `100dvh`, 선택 불가 UI 텍스트, PWA(manifest + 셸 캐시 SW). 데스크톱(≥900px)에서는 좌측 레일 + 2단(채팅+실행 과정 패널).
- **디자인은 패키지에서**: `import '@duckchive/design/styles.css'`, 컴포넌트·토스트·테마는 `@duckchive/design`, 카테고리·상수는 `@duckchive/config`. 새 색/그림자/간격 하드코딩 금지(토큰 `--dk-*`).
- **사용자 화면에 개발 용어 금지**: Tool·API·키·LLM·Agent·Worker·로그·예시 데이터 같은 말은 쓰지 않는다. 쉬운 말로 바꾸고(예: '이동 시간 계산', '일반 채팅/깊게 탐색하기'), 개발·시연용 정보는 `lib/devmode.js` 의 `devMode` 일 때만 보인다. 내부 이름 ↔ 화면 문구 대응은 `docs/dev-guide.md`.
- **박스는 차분하게**: 카드·요약 박스 바탕은 흰색 하나, 강조할 때만 `tint`, 행동 버튼은 `tomato`. 카테고리를 색으로 칠하지 않는다(아이콘 · 이름으로 구분). 하트·별 같은 부수 아이콘은 `PxIcon mono`.
- **API는 한 곳**: `src/api/client.js`. 화면에는 사용자 친화 문구만(키·원본 오류 비노출).
- 위치는 기기에서만 비교, 서버 전송·저장 금지. 인증 사진은 클라이언트에서 축소(EXIF 제거).

## 구조 / 서브 에이전트 (`.claude/agents/`)
```
src/views/         화면(라우트)           → chat-ui, plans-ui, community-ui, devtools-ui
src/components/    앱 전용 컴포넌트        → 해당 도메인 에이전트
src/stores/        Pinia (app, library, chat, auth, inbox)
src/views/community/ components/community/  커뮤니티 → community-ui
src/api/ lib/      클라이언트·유틸
../packages/design 디자인 시스템          → design-system-agent
public/            manifest·sw·아이콘     → pwa-agent
```

## 실시간·인증
- WebSocket 은 `lib/realtime.js` 싱글턴만 쓴다(직접 `new WebSocket` 금지). 이벤트 구독은 화면 unmount 때 해제.
- 토큰은 `api/client.js` 의 `getToken/setToken` 으로만 다루고, 401 이면 `authEvents` 로 로그아웃.

## 확인
`pnpm build`(루트) 가 통과해야 한다. 모바일(390px)과 데스크톱(1280px)에서 가로 스크롤이 생기지 않는지 확인.
