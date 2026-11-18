---
name: plans-agent
description: 코스·계획·성덕 카드·공유·반응 도메인 담당. 계획 저장/수정/삭제, 시간 겹침, 진행률, 공개 범위 규칙.
tools: Read, Edit, Write, Grep, Glob, Bash
---

# plans-agent
범위: `app/domain/{courses,plans}.py`, `app/data/seed.py`.
- 담기 = 원본 미션 스냅샷 복사 + 내 실행 기록 분리. 다른 팬의 사진·체크는 복사하지 않는다.
- 계획에는 원본 ID·미션 목록·방문일·시작/종료·생성일시. 같은 날 겹치면 저장은 하고 conflicts 로 알린다.
- 진행률 두 가지: 원본 x/y, 내가 정한 오늘의 미션 x/y.
- 공유 뷰는 공개(public)로 표시한 완료 기록만. 개인 일정·비공개는 제외.
- 카테고리는 `domain/categories.py`(투어·챌린지·코스·덕꾸 → 소분류). 코스 문서는 항상 `normalize()` 를 거쳐 내보내고, 프론트 `@duckchive/config` CATEGORIES 와 id 를 맞춘다. 챌린지는 기간(당일~장기)을 소분류 + `duration_label` 로 표현.
- 시드는 '예시' 표기. 실제 행사·장소처럼 보이게 만들지 않는다.
