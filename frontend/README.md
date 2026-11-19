# 덕카이브 프론트엔드 (Vue 3 PWA)

> 덕질을 잘하면, 성덕이 된다. — 덕질 코스를 담고 · 해내고 · 자랑하는 **앱 같은 웹**

Vue 3 + Vite + Pinia + vue-router. 디자인 시스템(`@duckchive/design`)과 설정(`@duckchive/config`)은 워크스페이스 패키지로 분리해 `@duckchive/...` 로 가져옵니다.

<p align="center">
  <img src="../docs/screenshots/m-home.png" width="200" alt="홈" />
  <img src="../docs/screenshots/m-chat.png" width="200" alt="토마 대화" />
  <img src="../docs/screenshots/m-community.png" width="200" alt="커뮤니티" />
  <img src="../docs/screenshots/m-post-dark.png" width="200" alt="다크 모드 게시글" />
</p>

---

## 1. 실행

```bash
# 루트에서 (pnpm 10+, 또는 corepack enable)
pnpm install
cp frontend/.env.example frontend/.env   # 백엔드 주소 (기본값 그대로 써도 됨)
pnpm dev:api      # 백엔드 http://127.0.0.1:8000  (backend/README.md 참고)
pnpm dev          # 프론트 http://localhost:5173  (/api, /api/ws 는 8000으로 프록시)
pnpm build        # dist/ 생성
pnpm preview      # 빌드 결과 확인 (서비스워커 동작)
```
- **백엔드 연결은 `frontend/.env`**
  | 변수 | 기본값 | 설명 |
  |---|---|---|
  | `VITE_API_TARGET` | `http://127.0.0.1:8000` | 개발 서버·preview 가 `/api`, `/api/ws` 를 넘겨줄 백엔드 주소 |
  | `VITE_API_BASE` | (비움 → 같은 도메인 `/api`) | 프론트·백엔드를 다른 도메인에 배포할 때 API 주소 (`backend/.env` 의 `CORS_ORIGINS` 에 프론트 주소 추가) |
  | `VITE_PORT` | `5173` | 개발 서버 포트 |
  셸 환경변수가 있으면 `.env` 보다 우선합니다 (예: `VITE_API_TARGET=http://127.0.0.1:8001 pnpm dev`).
- 시연용 계정: **`tomaduck` / `duckduck`** (개발자 모드 `?dev=1` 이면 로그인 화면에 시연 계정 버튼이 나와요).
- 같은 와이파이의 휴대폰에서 `http://<PC IP>:5173` 으로 열고 '홈 화면에 추가' 하면 앱처럼 실행됩니다(PWA).

---

## 2. 화면 · 시각 효과

### 앱처럼 보이게 한 것
| 항목 | 내용 |
|---|---|
| 앱 셸 | 모바일: 하단 탭 5칸 + 가운데 **토마 FAB**, 데스크톱(≥900px): 왼쪽 레일 + 넓은 2단 |
| 화면 전환 | 깊이(`meta.depth`)로 방향 결정 — 들어가면 오른쪽에서, 나오면 왼쪽으로 슬라이드. 픽셀 느낌의 `steps()` 이징 |
| 시트·토스트 | 아래에서 올라오는 시트(코스 고르기·일정 담기), 스택 토스트, 확인 대화상자 |
| 고정 입력창 | 댓글·쪽지·대화 입력창이 탭바 위에 붙어 있음(에타·메신저 패턴) |
| 실시간 | 새 댓글이 **민트색으로 반짝이며** 들어오고, 쪽지는 '입력 중…' 점 애니메이션·읽음 표시·접속 상태 점 |
| 다중 선택 | 코스 담기 화면: 픽셀 체크박스 → 아래에서 **선택 바**가 떠서 담기/빼기/일정 만들기 |
| 게스트/회원 | 잠긴 탭(토마·커뮤니티)에 자물쇠 배지, 들어가면 `MemberGate` 가 게스트·회원 비교와 로그인/가입 버튼을 보여 줌 (`lib/access.js`, 라우트 `meta.member`) |
| 테마 | 라이트/다크/자동. 다크에서도 하드 섀도가 보이도록 보라 그림자 |
| 픽셀 아이덴티콘 | 닉네임으로 5×5 대칭 아바타 생성(익명은 `?` 블록) |
| PWA | 매니페스트 + 셸 캐시 서비스워커(`/api`는 절대 캐시하지 않음) |

### 스크린샷 (모바일 390×844)
| 홈 | 도감(대분류 → 소분류) | 코스 상세 | 토마 대화 |
|---|---|---|---|
| ![](../docs/screenshots/m-home.png) | ![](../docs/screenshots/m-dex.png) | ![](../docs/screenshots/m-course.png) | ![](../docs/screenshots/m-chat.png) |

| 커뮤니티 | 코스 게시판 | 챌린지 글(요약 박스·에타 댓글) | 투어 글(촬영지) |
|---|---|---|---|
| ![](../docs/screenshots/m-community.png) | ![](../docs/screenshots/m-board-course.png) | ![](../docs/screenshots/m-post-challenge.png) | ![](../docs/screenshots/m-post-place.png) |

| 덕꾸 글(최애 조합) | 랭킹 | 코스 담기(다중 선택) | 쪽지(실시간) |
|---|---|---|---|
| ![](../docs/screenshots/m-post-dukku.png) | ![](../docs/screenshots/m-ranking.png) | ![](../docs/screenshots/m-saved-select.png) | ![](../docs/screenshots/m-dm.png) |

| 글쓰기(챌린지 박스) | 다크 · 홈 | 다크 · 게시글 | 내 일정 |
|---|---|---|---|
| ![](../docs/screenshots/m-write.png) | ![](../docs/screenshots/m-home-dark.png) | ![](../docs/screenshots/m-post-dark.png) | ![](../docs/screenshots/m-plans.png) |

### 데스크톱 (1280×800)
![데스크톱 커뮤니티](../docs/screenshots/d-community.png)
![데스크톱 대화](../docs/screenshots/d-chat.png)

---

## 3. 요구사항 명세 ↔ 화면

> 사용자 화면에는 개발 용어(Tool·API 키·Agent·로그)를 쓰지 않습니다. 시연·디버깅용 화면은 **개발자 모드**(`?dev=1` 또는 `VITE_DEV_TOOLS=true`)에서만 열립니다 — [docs/dev-guide.md](../docs/dev-guide.md).

### AI 코어 프로젝트 3회차 (필수 ● / 심화 ◆)
| 번호 | 요구사항 | 화면 · 컴포넌트 |
|---|---|---|
| ● F3005·F3010 | 조건 추출·되묻기, 이어지는 대화에서 바뀐 조건만 갱신 | `ChatView` (세션 유지, 빠른 질문 칩) |
| ● F3011 | 답변에 근거·제외 사유·판단 기준 표시 | `ChatMessage` 가능 미션 카드, '판단 근거' 접기 |
| ● F3015·F3016 | 계획 저장·조회·수정·삭제, 같은 날 겹침 알림 | `AddPlanSheet`, `PlansView`, `PlanView` |
| ● F3018 | 대화 화면 / 계획 화면 | `ChatView`, `PlansView` |
| ● F3019 | 실행 단계·Tool 이력·재계획 지점·오류/키 누락 안내 | 사용자: '토마가 한 일'(`StepTimeline`, 쉬운 말 단계) · 개발자 모드: 상세 이력, `KeyBanner`, `LogsView` |
| ◆ F3020 | 이상 징후 판정 + (이상일 때만) 진단 표시 | 개발자 모드: `StepTimeline` 상세·`LogDetailView` |
| ◆ F3021 | 단일 흐름 vs Planner·Worker 비교, Worker LLM on/off | `ChatView` 답변 방식(빠른 답변 / 꼼꼼하게 분석), 커뮤니티에서 물어보면 빠른 답변 · 개발자 모드: Worker LLM 토글, `DevView` |
| ◆ F3022 | 공지 근거·출처·공지일, 충돌 시 '확인 필요' | `ChatMessage` 공지 근거 블록 |
| ◆ F3023 | 계획 확정 → 캘린더 등록 | `PlanView` '캘린더에 등록' |
| NF3001·3002 | 키 값 미노출(존재 여부만), 친화적 오류 문장 | `api/client.js` (서버 원본 오류 비표시) |
| NF3006 | 프론트·디자인 시스템·설정 분리 | `packages/design`, `packages/config` |

### 기획서 기능
| 기능 | 화면 |
|---|---|
| 도감: 대분류 탭(투어·챌린지·코스·덕꾸) → 소분류 칩, 코스 피드·반응·직접 추가(챌린지 기간 입력) | `DexView`, `CourseView`, `CreateCourseView`, `CategoryChip` |
| 코스 이동 경로(도보/버스·지하철, 출발지, 교통비·환승, 카카오맵 길찾기) · 코스 만들기 장소 검색(좌표 저장) | `CourseRoute`, `RouteLegs`, `PlaceSearch` (카카오 로컬 + TMAP, 회원 전용) |
| 토마 길찾기·주변 장소·여행 코스 제안 → 도감에 코스로 저장 | `ChatMessage` 이동 경로·주변·하루 코스 카드 |
| 내 일정으로 담기(원본/내 기록 분리), 오늘의 미션 | `AddPlanSheet`, `PlanView` |
| 성덕 카드(원본·오늘의 미션 이중 진행률), 공유 링크 → 나도 도전 | `SungdeokCard`, `SharedCardView` |
| 도착 카드, 보여주기 카드(EN/JA/ZH) | `PlanView`, `ShowCardView` |

### 커뮤니티 (추가 요구)
| 요구 | 구현 |
|---|---|
| 코스·자랑 공유, 점수 높은 순 랭킹 | `CommunityView`(HOT·주간 성덕 시상대), `RankingView`(글/성덕 × 주간/월간/전체, 점수 산식 공개) |
| 게시판 = 덕질 카테고리 | 코스 · 투어 · 챌린지 · 덕꾸 · 자유 (`BOARDS` in `@duckchive/config`) |
| 글 종류에 맞는 요약 박스 | `PostSummaryBox` → `CourseMiniBox`(장소 흐름 A→B→C) · `PlaceBox`(투어: 필름 스트립·종류·작품·장면·장소) · `ChallengeBox`(기간 배지 당일~장기·난이도·규칙·참여/완료) · `DukkuBox`(최애 조합·손민수·꾸미기, 재료/아이템 태그) |
| 코스 담기 연동 | 글의 '코스 담기' → 보관함 저장, 코스 상세 북마크 버튼, MY 메뉴 |
| 코스만 보는 담기 화면, 다중 선택 담기/빼기 | `SavedCoursesView` (담은 코스 / 커뮤니티 코스, 전체 선택, 선택 바) |
| 에타식 게시판·댓글 | `BoardView`(최신/점수순, 검색, 무한 스크롤), `PostView` + `CommentThread`(익명 번호, 글쓴이 표시, 답글, 삭제 자리 유지) |
| 맨 위 쪽지 | `InboxButton`(안 읽은 수 배지) → `InboxView` → `ThreadView` |
| WebSocket 실시간 | `lib/realtime.js` (재연결·구독 복구), `stores/inbox.js` (쪽지·알림·입력 중·접속 상태) |
| 로그인·회원가입, 게스트/회원 구분 | `AuthView`, `stores/auth.js`, `MemberGate`, `lib/access.js` (`meta.member` · `meta.auth`) |

---

## 4. 구조

```
src/
  main.js · App.vue · router.js       앱 셸, 탭, 로그인 가드
  api/client.js                        fetch 래퍼(토큰·기기 ID·친화적 오류) + 엔드포인트
  lib/realtime.js                      WebSocket 싱글턴 (지수 백오프 재연결, 방 구독 복구, 하트비트)
  lib/format.js · image.js · community.js
  stores/                              app · library · chat · auth · inbox (Pinia)
  components/                          CourseCard · SungdeokCard · StepTimeline · ChatMessage · …
  components/community/                PostSummaryBox · CourseMiniBox · ChallengeBox · PlaceBox · PostListItem · CommentThread · InboxButton
  views/                               홈·도감·코스·대화·일정·MY·로그·개발자
  views/community/                     커뮤니티·게시판·글·글쓰기·랭킹·코스 담기·쪽지함·쪽지방·로그인·프로필
```
- 디자인 시스템: `packages/design` — 토큰(`tokens.css`), 픽셀 스프라이트, `Px*` 컴포넌트(AppShell·Button·Card·Chip·Sheet·Segmented·Field·Toggle·Check·Avatar·…), 테마.
- 에이전트 하네스: [`CLAUDE.md`](CLAUDE.md), 서브 에이전트 [`.claude/agents/`](.claude/agents/).

---

## 5. 프론트엔드 최적화 (전후 측정)

### 첫 화면 로딩 — 라우트 분할 + 홈만 정적 import
같은 앱을 세 가지로 빌드해 `vite preview`에서 측정했습니다. Chrome 헤드리스, **Fast 3G(1.6 Mbps, RTT 150ms) + CPU 4배 감속**, 캐시 끔, 5회 중앙값.

| 빌드 | 첫 화면 JS(gzip) | JS 전송량 | FCP | 홈 화면 표시 |
|---|---:|---:|---:|---:|
| A. 모든 화면 즉시 import | 119.7 KB | 97 KB | 1,288 ms | 1,369 ms |
| B. 모든 화면 지연 로딩 | 75.8 KB | 66 KB | 896 ms | 1,426 ms |
| **C. 홈만 정적 + 나머지 지연 (현재)** | 80.1 KB | **61 KB** | 1,084 ms | **1,156 ms (−15.6%)** |

- B는 첫 페인트는 빠르지만 엔트리를 받은 **뒤에야** 홈 청크를 요청해 왕복이 한 번 더 생겨 정작 홈은 A보다 늦었습니다.
- C는 랜딩 화면만 엔트리에 묶어 왕복을 없애고, 나머지 23개 화면(커뮤니티·대화·로그 등)은 들어갈 때 받습니다.

### 실시간 갱신 — 폴링 대신 WebSocket
안 읽은 쪽지 수·새 댓글을 5초 폴링으로 받는다면 화면 하나당 **분당 12회 HTTP 요청**(헤더·인증 포함)이 생기고 최대 5초 늦습니다. 지금은 연결 1개에 25초 하트비트(분당 2.4프레임)만 오가고 이벤트는 즉시 도착합니다. 백그라운드 탭에서 돌아오거나 온라인이 되면 바로 재연결하고, 끊긴 동안 구독하던 글 방을 자동으로 다시 구독합니다.

### 그 밖에
- 인증 사진은 업로드 전 클라이언트에서 한 변 900px로 축소(`lib/image.js`).
- 서비스워커는 앱 셸만 캐시하고 `/api`는 캐시하지 않아 오래된 데이터를 보여 주지 않음.
- 목록은 키셋 페이지네이션(`before=<id>`) + `IntersectionObserver` 무한 스크롤.
