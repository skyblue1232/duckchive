# 개발자 가이드 (앱 화면에는 나오지 않는 것들)

사용자 화면에는 개발 용어(Tool·API 키·Agent·로그·LLM)를 보이지 않습니다. 과제 시연·디버깅에 필요한 화면과 정보는 **개발자 모드**에서만 열립니다.

## 1. 개발자 모드 켜기
| 방법 | 범위 |
|---|---|
| 아무 주소 뒤에 `?dev=1` (끄기 `?dev=0`) | 이 브라우저에 기억 |
| `frontend/.env` 에 `VITE_DEV_TOOLS=true` | 그 빌드 전체 |

개발자 모드에서 추가로 보이는 것:
- **내 덕카이브 › 개발자 도구**: 키 상태(LLM·KOPIS·카카오·TMAP), 실행 로그(`/logs`), Tool·Agent 구조(`/dev`)
- **토마가 한 일** 시트 아래 '개발자 · 상세 실행 이력': Tool 이름·결과·재시도, LLM/Worker 판단, 로깅 Agent 판정·진단, 호출 수·시간
- **토마 설정**: Worker 재시도 판단에 LLM 사용 토글
- **홈**: 키 없음/예시 데이터 모드 배너
- **로그인 화면**: 시연 계정 버튼 (`tomaduck` / `duckduck`)

`/logs`, `/dev` 는 개발자 모드가 아니면 홈으로 돌아갑니다(라우트 `meta.dev`). 실행 로그 API 자체는 회원 전용입니다(`MEMBER_ONLY`).

## 2. 사용자 화면의 말 ↔ 내부 이름
| 사용자에게 보이는 말 | 내부 |
|---|---|
| 대화 탭: **일반 채팅** / **깊게 탐색하기** (`CHAT_TABS` in `@duckchive/config`) | `mode=basic` (단일 흐름) / `mode=pw` (Planner·Worker + 로깅 Agent 검증). 탭마다 `session_id` 가 따로라 대화 맥락도 따로 |
| 어디서든 '토마에게 물어보기'(게시판·글·코스·일정·홈) · 탭바 토마 버튼 | `chat.open()` → 항상 일반 채팅 탭으로 연다. `/chat?tab=deep` 이면 깊게 탐색하기 |
| 일반 채팅 답 아래 '깊게 탐색하기로 다시 알아보기' | `chat.deepen(question)` — 같은 질문을 `mode=pw` 로 다시 보냄 (의도가 동선·줄이기·공지·길찾기·주변·여행일 때만) |
| '토마가 한 일' 데스크톱 오른쪽 패널 | 깊게 탐색하기 탭에서만. 일반 채팅은 답 아래 '토마가 한 일 보기' 시트로 |
| 토마가 한 일: 질문 이해하기 · 공연 회차·공연장 확인 · 장소 위치 찾기 · 이동 시간 계산 · 버스·지하철 경로 찾기 · 주변 장소 찾기 · 주최 공지 확인 · 내 일정과 겹치는지 확인 · 시간 맞춰 보기 · 코스 다시 짜기 · 답변 정리하기 | `analyze` · `kopis_*` · `kakao_search_places` · `tmap_walk_route` · `tmap_transit_route` · `kakao_category_search` · `notice_search` · `calendar_list_events` · `judge` · `replan` · `respond` |
| 이동 경로: 알아서 / 걷기 / 대중교통, '예상' 칩 | `mode=auto\|walk\|transit`, `estimated` (직선거리 계산) |
| "지금 일부 정보를 불러올 수 없어서, 확인된 내용만 알려 드렸어요." | `setup_hint` (KEY_MISSING / KEY_INVALID) |
| 근거 출처: 공연 정보 · 길찾기 · 장소 정보 · 주최 공지 · 내 캘린더 · 거리로 계산 | `basis[].source` |
| "이동 시간은 직선거리로 계산한 예상 시간이라…" | TMAP 키 없음 → 직선거리 추정 |

요구사항 대응: F3019(실행 단계·Tool 이력·재계획 지점·오류/키 안내)는 사용자용 '토마가 한 일' + 개발자 모드 상세 이력으로, F3014(로그 조회·삭제)·F3020(이상 징후)은 개발자 모드의 `/logs` 로 확인합니다.

## 3. 시드 데이터
- 키가 없을 때 쓰는 기본 데이터(`backend/app/data/seed.py`, `backend/app/community/seed.py`)는 화면에 '예시'로 표시하지 않고 실제 데이터처럼 다룹니다. 공연 회차·공지·장소는 시연용으로 만든 값입니다.
- 아티스트: 리센느(공연 전 동선 시나리오·테스트 기준), 한로로, 윤마치, 아이브, BTS. 아티스트 코스는 '팬이 만든 코스' 설정입니다.
- 새 시드를 받으려면 `backend/data/duckchive.sqlite3` 를 지우고 서버를 다시 켭니다.

## 4. 테스트·측정
```bash
pnpm test:api      # 백엔드 83개
pnpm bench:api     # 트러블슈팅 전후 측정 → docs/bench-result.md
pnpm check:api     # 외부 API 연결 확인 (키 필요) — 카카오 키워드·카테고리, TMAP 도보·대중교통 포함
pnpm compare:api   # 일반 채팅(basic) vs 깊게 탐색하기(pw) 비교
pnpm verify:api    # 대표 시나리오 8건 실행 → docs/verification.md (실행 로그 샘플·재계획 사례 포함)
```
