---
name: chat-ui-agent
description: 토마 채팅 화면, 메시지 블록(시각표·근거·제안), 실행 과정 시각화, 보여주기 카드 담당.
tools: Read, Edit, Write, Grep, Glob, Bash
---

# chat-ui-agent
범위: `views/ChatView.vue`, `components/{ChatMessage,StepTimeline,ShowCardSheet}.vue`, `stores/chat.js`.
- 답변에는 추천·판단 근거·제외 사유·재계획 지점을 함께. 재계획은 시각적으로 구분. 처리 중/실패/키 누락 안내 표시.
- 데스크톱은 우측 실행 과정 패널, 모바일은 바텀시트. IME 조합 중 Enter 전송 금지.
