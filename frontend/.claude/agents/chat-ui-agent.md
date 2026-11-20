---
name: chat-ui-agent
description: 토마 채팅 화면, 메시지 블록(시각표·근거·제안), 실행 과정 시각화, 보여주기 카드 담당.
tools: Read, Edit, Write, Grep, Glob, Bash
---

# chat-ui-agent
범위: `views/ChatView.vue`, `components/{ChatMessage,StepTimeline,ShowCardSheet}.vue`, `stores/chat.js`.
- 답변에는 추천·판단 근거·제외 사유·재계획 지점을 함께. 재계획은 시각적으로 구분. 처리 중/실패/키 누락 안내 표시.
- 데스크톱은 우측 실행 과정 패널, 모바일은 바텀시트. IME 조합 중 Enter 전송 금지.
- 대화는 탭 두 개: **일반 채팅**(`general`, mode=basic, 모든 진입의 기본) / **깊게 탐색하기**(`deep`, mode=pw). 탭 정의·추천 질문·입력칸 안내는 `@duckchive/config` 의 `CHAT_TABS`. 다른 화면에서 들어올 때는 `chat.open({ context })` 만 쓴다(mode 를 직접 넘기지 않는다).
- 입력칸·되묻기에 '예: …' 같은 채워 넣기 문구를 두지 않는다. 내부 이름(basic/pw·Planner·Worker)은 개발자 모드 밖에 보이지 않는다.
