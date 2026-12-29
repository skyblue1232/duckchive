---
name: data-agent
description: PostgreSQL 스키마(Flyway) · 인덱스 · 시드 · FastAPI(SQLite) → PostgreSQL 이관을 담당. 테이블을 만들거나 바꾸거나 데이터를 옮길 때 사용.
tools: Read, Edit, Write, Grep, Glob, Bash
---

# data-agent
범위: `src/main/resources/db/migration`, `seed/*`, `src/main/resources/seed`, backend `scripts/export_community.py`.
- 새 변경은 새 파일 `V{n}__설명.sql`. 이미 나간 파일은 고치지 않는다. 엔티티는 `ddl-auto: validate` 로 스키마와 맞는지만 본다.
- 중복 방지는 복합 PK/UNIQUE 로 DB 가 보장한다(애플리케이션 체크 후 INSERT 금지). 시각은 `timestamptz`, 앱에서는 UTC 마이크로초(`Times.now()`).
- 시드는 users 가 비었을 때만 넣고, 시각을 '지금' 기준으로 옮긴 뒤 시퀀스를 `setval` 로 맞춘다.
- 이관: `python scripts/export_community.py --db <sqlite> --out dump.json` → `CommunityBootstrap.importDump`. 비밀번호는 레거시 해시 그대로 옮기고 로그인 때 업그레이드.
