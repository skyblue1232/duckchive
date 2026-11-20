# 덕카이브 (DUCKCHIVE)

> 덕질을 잘하면, 성덕이 된다. — 나의 덕질을 기록하고 · 자랑하고 · 퍼뜨리는 곳

덕질을 **코스(미션 묶음)** 로 만들어 담고, 해내고, 성덕 카드로 자랑하고, 커뮤니티에서 코스·챌린지·성지를 나누며 점수로 랭킹을 겨루는 모바일 우선 웹앱입니다. 현장에서는 **토마(AI 도우미)** 가 "공연 전에 어디까지 갈 수 있어?" 같은 질문에 Tool 결과와 제약을 비교해 답합니다. (AI 코어 프로젝트 3회차 요구사항 F3001–F3023, NF3001–NF3007 구현)

## 구성
| 경로 | 내용 |
|---|---|
| `frontend/` | Vue 3 + Vite + Pinia 앱 (PWA, 반응형: 모바일 탭바 ↔ 데스크톱 레일·2단) — [frontend/README.md](frontend/README.md) |
| `packages/design` | `@duckchive/design` — 토큰·픽셀 스프라이트·컴포넌트·테마 (앱은 `@duckchive/design`으로만 가져옴) |
| `packages/config` | `@duckchive/config` — 브랜드·카테고리·상수·Vite 프리셋 |
| `backend/` | FastAPI + LangGraph Agent, Tool, 로깅 Agent, 커뮤니티·WebSocket, SQLite — [backend/README.md](backend/README.md) (ERD·아키텍처·트러블슈팅) |
| `docs/` | 요구사항 대응, Agent/Tool 설계, API 명세, 외부 API 출처, [개발자 가이드](docs/dev-guide.md)(개발자 모드·내부 용어 대응·시드·테스트) |
| `*/CLAUDE.md`, `*/.claude/agents` | 프론트·백엔드 루트 에이전트 하네스 + 도메인별 서브 에이전트 |

## 실행
```bash
pnpm install                                  # 워크스페이스 설치 (pnpm 10+, `corepack enable` 로도 가능)
cd backend
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt  # (macOS/Linux: .venv/bin/pip)
cp .env.example .env                           # GMS_KEY 등 키 입력 (없어도 예시 모드로 동작)
cd ../frontend && cp .env.example .env         # 프론트 ↔ 백엔드 주소 (기본 127.0.0.1:8000)
cd .. && pnpm dev:api                          # http://127.0.0.1:8000  (Swagger /docs)
pnpm dev                                        # http://localhost:5173
pnpm test:api                                  # 백엔드 테스트 (83개)
pnpm bench:api                                 # 트러블슈팅 전후 측정 → docs/bench-result.md
```

## 게스트 / 회원
| | 게스트 (로그인 없이) | 회원 |
|---|---|---|
| 홈 · 도감 · 코스 보기/만들기 | ● | ● |
| 내 일정 담기 (기기에 저장) · 성덕/공유/보여주기 카드 | ● | ● |
| 토마 AI 대화 (LLM·외부 API **비용**) | 🔒 | ● (1시간 `CHAT_PER_HOUR`회) |
| 캘린더 연동 · 실행 로그 | 🔒 | ● |
| 커뮤니티 글·댓글·랭킹 (게스트는 게시판 이름·글 수만) | 🔒 | ● |
| 글쓰기 · 코스 담기 보관함 · 쪽지 | 🔒 | ● |

서버가 막고(`401`), 화면은 잠긴 탭에 자물쇠를 표시하고 회원 안내 화면을 보여 줍니다. `backend/.env` 의 `MEMBER_ONLY=false` 면 게스트도 AI 대화·커뮤니티 읽기를 쓸 수 있습니다(글쓰기·쪽지는 항상 로그인).

### API 키 발급·설정 (`backend/.env`)
| 키 | 발급처 | 용도 |
|---|---|---|
| `KOPIS_API_KEY` | [KOPIS Open API](https://www.kopis.or.kr) 서비스키 | 공연 후보·회차·공연장 좌표 |
| `KAKAO_REST_API_KEY` | [카카오 디벨로퍼스](https://developers.kakao.com/docs/ko/local/dev-guide) REST 키 | 장소 검색 · 주변 카페/맛집/볼거리 |
| `TMAP_APP_KEY` | [TMAP API](https://tmapapi.sktelecom.com) appKey (+ [대중교통 API](https://transit.tmapmobility.com/guide/procedure) 사용 신청) | 보행 시간 · 버스·지하철 경로 |
| `GMS_KEY` | **SSAFY GMS** 에서 받은 키 하나만 넣으면 됨 (엔드포인트는 GMS 가 기본값) | 의도 분석·Tool 선택·Worker 판단·진단 |
| `SECRET_KEY` | 임의의 긴 문자열 | 로그인 토큰 서명 (운영 시 필수 변경) |
| `MEMBER_ONLY` / `CHAT_PER_HOUR` | 기본 `true` / `60` | 게스트·회원 구분, 회원당 시간당 AI 대화 상한 |

프론트 연결(`frontend/.env`): `VITE_API_TARGET`(개발 서버가 넘겨줄 백엔드 주소, 기본 `http://127.0.0.1:8000`) · `VITE_API_BASE`(다른 도메인에 배포할 때 API 주소, 이때 `CORS_ORIGINS` 에 프론트 주소 추가) · `VITE_PORT`.

- 키가 없고 `DEMO_MODE=true`(기본)이면 **예시 데이터와 직선거리 추정**으로 동작하며 화면에 '예시/추정'으로 표시됩니다. `DEMO_MODE=false`면 키 없는 Tool은 `KEY_MISSING`을 반환하고 화면이 설정 안내를 보여 줍니다.
- LLM 키가 없으면 조건 추출·Tool 선택은 규칙 경로로, Worker 판단은 규칙 대체, 진단은 건너뜁니다.
- 연결 점검: `pnpm check:api`
- 구조 비교(단일 흐름 vs Planner·Worker): `pnpm compare:api`

### 덕질 카테고리 (대분류 → 소분류)
| 대분류 | 뜻 | 소분류 |
|---|---|---|
| **투어** | 장소를 도는 것 | 생카 투어 · 성지순례 · 촬영지 · 팝업·전시 |
| **챌린지** | 목표를 정해 해내는 것 — 당일만이 아니라 몇 달·몇 년짜리도 | 당일 · 한 주 · 한 달 · 장기 (+ 기간 직접 표기: 100일, 12개월 …) |
| **코스** | 하루~며칠 동선을 짠 것 (안에 투어 장소가 들어갈 수 있음) | 공연 날 동선 · 하루 코스 · 덕질 여행 |
| **덕꾸** | 최애를 따라 하고 꾸미는 것 | 최애 조합(만들어 먹기) · 손민수 · 굿즈 꾸미기 |

도감·홈·코스 만들기·커뮤니티 게시판이 모두 이 체계를 씁니다. 예전 6분류(생카 투어·성지순례·당일 챌린지·손민수·최애 조합·덕질 여행)로 저장된 데이터는 서버 시작 시 자동으로 새 체계로 바뀝니다.

## 기능 (필수 ● / 심화 ◆)
- ● Tool 9종 등록(외부 API 툴 6 + 로컬 서버 툴 3), 공통 `ok/data | ok=false/error` 응답
- ● 카카오 로컬 + TMAP 연동: 코스 상세 **이동 경로**(구간마다 도보/버스·지하철, 출발지 지정, 교통비·환승, 카카오맵 길찾기 링크), 코스 만들기 **장소 검색**(좌표 저장), 토마 **길찾기·주변 장소·여행 코스 제안**(도감에 코스로 저장)
- ● 메인 Agent: 분석 → 계획 → 실행 → 판단 → (재계획) → 응답 (LangGraph), 대화 맥락 유지, 재계획 상한 3
- ● 이벤트 발행 + 로깅 Agent(LLM 없이 세션별 SQLite 저장), 로그 목록·상세·삭제(수정 API 없음)
- ● 계획 저장·조회·수정·삭제, 같은 날 겹침은 저장하되 알림
- ● 대화/계획/로그 FastAPI, 대화·계획 화면, 실행 단계·Tool 이력·재계획 지점·오류/키 누락 안내
- ● 토마 대화 탭 두 개 — **일반 채팅**(어디서 들어와도 기본, 바로 답함 · `mode=basic`) / **깊게 탐색하기**(할 일을 나눠 찾아보고 한 번 더 확인 · `mode=pw`, 데스크톱에서 '토마가 한 일' 패널). 탭마다 대화가 따로 이어지고, 일반 채팅의 답에서 '깊게 탐색하기로 다시 알아보기'로 같은 질문을 넘길 수 있음
- ◆ F3020 이상 징후 판정(규칙) + 이상 시에만 LLM 진단(판정과 분리)
- ◆ F3021 Planner·Worker 구조(Worker는 재시도 가능한 실패에서만 LLM), 로깅 Agent 검증→Planner 재구성, 전후 비교 스크립트
- ◆ F3022 공지 근거 검색 Tool(Chroma + 해시 임베딩; 근거·출처·공지일, `NO_INDEX`/`NO_EVIDENCE`/충돌 시 '확인 필요')
- ◆ F3023 캘린더 Tool(로컬 저장소 → Google Calendar 구현체 교체, `plan_id` 하나만 입력)
- ● 커뮤니티: 회원가입/로그인, 게시판 5종(코스·투어·챌린지·덕꾸·자유 — 덕질 카테고리와 같음), 글 타입별 요약 박스(코스 동선·투어 장소/장면·챌린지 기간/규칙·덕꾸 재료/아이템), 에타식 익명 댓글·답글, 공감·담기·챌린지 참여, 점수 랭킹(글/성덕 × 주간/월간/전체), 코스만 모아 여러 개 담기/빼기, 쪽지, WebSocket 실시간(새 댓글·쪽지·입력 중·읽음·접속 상태·알림). 예시 계정 `tomaduck` / `duckduck`
- 기획서 기능: 도감(대분류·소분류 필터, 코스 피드·반응·직접 추가), 내 일정으로 담기(원본/내 기록 분리), 성덕 카드(원본·오늘의 미션 이중 진행률), 공유 링크→나도 도전, 도착 카드, 보여주기 카드(EN/JA/ZH)

## 제출 문서
| 산출물 | 위치 |
|---|---|
| 요구사항 정의서(도메인 근거·요구사항 대응표·기획 검증) | [docs/requirements.md](docs/requirements.md) |
| Agent 설계 문서 · Tool 정의서 | [docs/agent-and-tools.md](docs/agent-and-tools.md) |
| API 명세서 | [docs/api-spec.md](docs/api-spec.md) (+ 서버 `/docs`) |
| 검증 결과(대표 시나리오 8건 · 전체 실행 로그 샘플 · 재계획 사례) | [docs/verification.md](docs/verification.md) — `pnpm verify:api` 로 다시 생성 |
| 셀프 체크리스트 결과 | [docs/self-checklist.md](docs/self-checklist.md) |
| 외부 API 출처·이용 조건 | [docs/api-sources.md](docs/api-sources.md) |
| 성능 전후 측정 | [docs/bench-result.md](docs/bench-result.md) |

## 개발자 모드
앱 화면에는 개발 용어(Tool·API 키·Agent·로그)를 보이지 않습니다. 실행 로그·Tool 구조·키 상태·상세 실행 이력·시연 계정은 `?dev=1`(또는 `frontend/.env` 의 `VITE_DEV_TOOLS=true`)로 켜는 **개발자 모드**에서만 보입니다. 자세한 내용: [docs/dev-guide.md](docs/dev-guide.md)

## 알려진 한계
- 시드(코스·공연·공지)는 시연용 **예시 데이터**입니다. 실제 행사 정보가 아닙니다.
- 공연 회차·공지는 외부 API로 확인 불가한 값(대기 시간, 운영 여부)을 단정하지 않고 '조건부 가능/확인 필요'로 안내합니다.
- 2회차 Vector DB 자체는 저장소에 없어, 공지 색인을 이 프로젝트에서 새로 구축했습니다(`NoticeIndex` 교체로 이식 가능).
- 내 일정(계획)·코스 반응은 아직 기기 ID 기준이고, 커뮤니티·코스 담기·쪽지는 로그인 계정 기준입니다.
- WebSocket 허브는 단일 프로세스 메모리에 있습니다. 서버를 여러 대로 늘리면 Redis pub/sub 같은 브로커가 필요합니다.
