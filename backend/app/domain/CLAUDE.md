# app/domain
담당: `plans-agent`. 순수 로직(DB 외 I/O 없음). feasibility 계산식은 테스트로 고정.
`routes.py`(동선·길찾기·주변·여행 제안)는 외부 호출을 직접 하지 않고 주입받은 `call(tool, args, purpose)` 로만 한다 — API 는 `direct_call`, Agent 는 Worker 경유. 좌표·경로는 `geo_cache`·`route_cache` 로 재사용, 예상값은 `estimated=True`.
