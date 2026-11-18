측정 환경: Python 3.12.10, SQLite 3.49.1, win32 · 데이터: 회원 300, 글 4000, 공감 40000, 댓글 60000, 쪽지 29943, 실행 로그 120000 · 중앙값(5회)

| 사례 | 개선 전 | 개선 후 | 배율 | 쿼리 수 (전→후) | 내용 |
|---|---:|---:|---:|---:|---|
| #1 커뮤니티 피드 20개 (N+1) | 46.15 ms | 0.63 ms | ×73.0 | 211→3 | 글마다 작성자·카운트·내 상태·코스 개별 조회 → 상관 서브쿼리 1회 + 코스 IN 일괄 조회 |
| #2 점수 랭킹 Top 20 | 10092.73 ms | 91.33 ms | ×110.5 | 20001→4 | 모든 글을 파이썬 루프로 집계·정렬 → SQL 한 번으로 점수 계산·ORDER BY |
| #5 쪽지함 목록 | 17.36 ms | 6.55 ms | ×2.7 | 499→1 | 상대마다 마지막 쪽지·안 읽은 수 개별 조회 → UNION ALL + GROUP BY 한 번 |
| #3 인덱스 comments(post_id) | 491.43 ms | 8.24 ms | ×59.6 | 200→200 | 글 상세 200회의 댓글 조회 · `SCAN comments` → `SEARCH comments USING INDEX idx_comments_post (post_id=?)` |
| #3 인덱스 run_logs(run_id) | 1185.99 ms | 3.15 ms | ×376.7 | 200→200 | 로깅 Agent 실행 단위 판정 200회 · `SCAN run_logs` → `SEARCH run_logs USING INDEX idx_logs_run (run_id=?)` |
| #3 인덱스 messages(receiver_id, read_at) | 51.42 ms | 0.69 ms | ×74.9 | 200→200 | 안 읽은 쪽지 수 200회 (WebSocket 접속마다) · `SEARCH messages USING INDEX idx_messages_pair (ANY(sender_id) AND receiver_id=?)` → `SEARCH messages USING COVERING INDEX idx_messages_receiver (receiver_id=? AND read_at=?)` |
| #4 로깅 Agent 이벤트 600개 저장 | 1322.6 ms | 7.5 ms | ×176.3 | - | 기본 저널(DELETE)+FULL: 커밋마다 fsync 2~3회 → WAL+NORMAL: 커밋은 WAL append, fsync는 체크포인트 때 |
| #6 WebSocket 200명 브로드캐스트 (느린 소켓 1개 300ms) | 308.3 ms | 0.5 ms | ×584.3 | - | 순차 await → asyncio.gather 동시 전송 + 실패 소켓 정리. 값은 '정상 소켓이 받기까지 걸린 최대 시간' |
