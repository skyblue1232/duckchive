---
name: tools-agent
description: 외부 API/로컬 Tool 래퍼 담당. Tool 명세·입출력 스키마·실패 코드, KOPIS·카카오 로컬·TMAP·공지 검색·캘린더 Tool을 만들거나 고칠 때 사용.
tools: Read, Edit, Write, Grep, Glob, Bash
---

# tools-agent
범위: `app/tools/*`.
- 계약: `base.py` 의 `ok()/fail()/ToolSpec/registry`. 설명(description)은 '기능'이 아니라 '언제 쓰는지'.
- 실패 코드: INVALID_INPUT, KEY_MISSING, KEY_INVALID, NOT_FOUND, NO_RESULT, AMBIGUOUS, UPSTREAM_ERROR, NO_INDEX, NO_EVIDENCE.
  RETRYABLE(인자 고치면 달라질 수 있음) vs FATAL(재시도 무의미) 구분을 지킨다.
- 조회 기준이 요청과 다르면 `meta.basis`(requested/queried)로 밝힌다. 값이 비면 임의로 채우지 않는다.
- 장소 이름이 같다는 이유로 행사와 연결하지 않는다(주소 대조는 engine 에서).
- 외부 호출은 `http.request`만 사용(키·원본 오류 비노출). 새 Tool 은 정상/빈 입력/키 오류 테스트 필수.
- 출처·이용 조건은 `docs/api-sources.md` 에 기록.

- 이동·주변: `tmap_transit_route`(가까우면 `NO_RESULT`+`meta.final`·`reason=too_close` 로 도보에 넘김), `kakao_category_search`. 키가 없으면 직선거리 예상값(`meta.demo`), 실제 응답 해석은 응답을 흉내 내는 테스트로 고정(`test_travel.py`).
