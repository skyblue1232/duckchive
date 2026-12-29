---
name: chat-ui-agent
description: 토마 채팅 화면, 메시지 블록(시각표·근거·제안), 실행 과정 시각화 담당.
tools: Read, Edit, Write, Grep, Glob, Bash
---

# chat-ui-agent
범위: `views/ChatView.vue`, `components/{ChatMessage,StepTimeline}.vue`, `stores/chat.js`.
- 답변에는 추천·판단 근거·제외 사유·재계획 지점을 함께. 재계획은 시각적으로 구분. 처리 중/실패/키 누락 안내 표시.
- 데스크톱은 우측 실행 과정 패널, 모바일은 바텀시트. IME 조합 중 Enter 전송 금지.
- 대화는 하나, 입력창 옆 **꼼꼼히 탐색** 토글(`chat.deep`)로 방식을 고른다: 끔=`general`(mode=basic) / 켬=`deep`(mode=pw). 안내 말·추천 질문·입력칸 문구는 `@duckchive/config` 의 `CHAT_MODES`. 메시지마다 `deep` 을 남기고, 시각표·근거·확정·토마가 한 일은 `deep` 답에만 그린다. 다른 화면에서 들어올 때는 `chat.open({ context })` 만 쓴다(mode 를 직접 넘기지 않는다).
- 입력칸·되묻기에 '예: …' 같은 채워 넣기 문구를 두지 않는다. 내부 이름(basic/pw·Planner·Worker)은 개발자 모드 밖에 보이지 않는다.
