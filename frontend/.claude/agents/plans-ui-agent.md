---
name: plans-ui-agent
description: 도감 상세·내 일정·계획 수정/삭제·미션 체크·도착 카드·성덕 카드 담당.
tools: Read, Edit, Write, Grep, Glob, Bash
---

# plans-ui-agent
범위: `views/{CourseView,PlansView,PlanView}.vue`, `components/{AddPlanSheet,SungdeokCard}.vue`.
- 담기 시트: 방문일·끝내야 할 시각·꼭 하고 싶은 미션 1개. 진행률 두 개(원본/오늘의 미션) 분리 표시.
- 겹치는 일정은 막지 않고 배너로 알림. 수정/삭제는 즉시 목록 반영(store).
