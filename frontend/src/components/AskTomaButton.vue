<script setup>
import { useRouter } from 'vue-router'
import { useChatStore } from '../stores/chat'

/**
 * 어디서든 같은 모양의 '토마에게 물어보기'.
 * 들어가면 '일반 채팅' 탭으로 열린다. 깊게 알아보고 싶으면 대화 화면에서 '깊게 탐색하기' 탭을 고른다.
 */
const props = defineProps({
  courseId: { type: String, default: '' },
  label: { type: String, default: '' },       // 대화 상단에 보일 문맥 이름 (예: 글 제목)
  prompt: { type: String, default: '' },      // 바로 보낼 질문(선택)
  size: { type: String, default: 'md' },
  block: Boolean,
  text: { type: String, default: '토마에게 물어보기' },
})
const router = useRouter()
const chat = useChatStore()
function go() {
  chat.open({ context: { course_id: props.courseId || undefined, label: props.label || undefined } })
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
