# 외부 API 출처와 이용 조건 (NF3007)

| API | 출처 | 용도 | 이용 조건·한도 (발급처 안내를 따름) |
|---|---|---|---|
| KOPIS 공연목록·상세·시설상세 | 공연예술통합전산망 Open API (kopis.or.kr) | 공연 후보·회차·공연장 좌표 | 서비스키 발급 필수, 일일 호출 한도·재배포 조건은 KOPIS 약관 확인. 출처 표기 필요 |
| 카카오 로컬 키워드 검색 | developers.kakao.com/docs/ko/local/dev-guide | 장소 검색·좌표 | REST API 키, 일일 호출 쿼터와 서비스 약관 준수 |
| 카카오 로컬 카테고리 검색 | developers.kakao.com/docs/ko/local/dev-guide | 주변 카페·맛집·관광지 찾기 | 키워드 검색과 같은 REST API 키·쿼터를 함께 씀 |
| TMAP 보행자 경로 | SK Open API (TMAP) | 보행 시간 | appKey, 호출 한도·상업 이용 조건은 플랜별 상이 |
| TMAP 대중교통 경로 | SK Open API (TMAP 대중교통) | 버스·지하철 경로·요금 | 보행자 경로와 별도 상품 신청 필요, 일일 호출 한도가 작아 같은 구간은 7일 캐시(`route_cache`) |
| Google Calendar API (선택) | developers.google.com/workspace/calendar | 일정 조회·등록 | OAuth 동의, `token.json` 필요 |
| OpenAI 호환 LLM (선택) | OpenAI / SSAFY GMS | 분석·Tool 선택·판단·진단 | 키·요금·한도는 제공처 정책 |

- 행사 기간·촬영 허용·특전은 **주최 공지 문장에서만** 가져오고 작성 시각(공지일)을 함께 표시한다. 팬 기록에는 작성 시각을 붙인다.
- 호출 한도·약관은 키 발급 후 각 콘솔에서 확인해 이 표를 갱신한다(작성 시점에는 키 미발급).
- 호출을 줄이는 장치: 장소 좌표 `geo_cache`·구간 경로 `route_cache`(7일), 한 실행 안에서는 같은 Tool·같은 입력을 다시 부르지 않음(Worker 캐시).
- 화면에는 출처를 쉬운 말(공연 정보 · 길찾기 · 장소 정보 · 주최 공지 · 내 캘린더)로 표시한다.
