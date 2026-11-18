<script setup>
import { useRouter } from 'vue-router'
import { useChatStore } from '../stores/chat'

/**
 * 어디서든 같은 모양의 '토마에게 물어보기'.
 * 커뮤니티(게시판·글)에서 물어보면 '빠른 답변' 모드로 대화한다 — mode="basic".
 */
const props = defineProps({
  courseId: { type: String, default: '' },
  label: { type: String, default: '' },       // 대화 상단에 보일 문맥 이름 (예: 글 제목)
  prompt: { type: String, default: '' },      // 바로 보낼 질문(선택)
  mode: { type: String, default: '' },        // basic = 빠른 답변
  size: { type: String, default: 'md' },
  block: Boolean,
  text: { type: String, default: '토마에게 물어보기' },
})
const router = useRouter()
const chat = useChatStore()
function go() {
  chat.setContext({ course_id: props.courseId || undefined, label: props.label || undefined, mode: props.mode || undefined })
  router.push({ path: '/chat', query: props.prompt ? { q: props.prompt } : {} })
}
</script>

<template>
  <PxButton class="ask-toma" :size="size" :block="block" tone="white" @click="go">
    <PxMascot :size="size === 'sm' ? 18 : 22" :bob="false" />{{ text }}
  </PxButton>
</template>

<style scoped>
.ask-toma :deep(.dk-mascot) { margin-right: 2px; }
</style>
