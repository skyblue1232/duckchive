<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { timeAgo } from '../../lib/format'
import { connected } from '../../lib/realtime'
import { useInboxStore } from '../../stores/inbox'

const router = useRouter()
const inbox = useInboxStore()
const loading = ref(true)
const error = ref('')
onMounted(async () => {
  try {
    await inbox.loadThreads()
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="page">
    <PxNavBar title="쪽지함" :subtitle="connected ? '실시간 연결됨' : '연결 중…'" back @back="router.back()">
      <template #end><span class="live-dot" :class="{ on: connected }" :title="connected ? '실시간 연결됨' : '재연결 중'" /></template>
    </PxNavBar>
    <p v-if="error" class="dk-banner dk-banner--danger dk-small">{{ error }}</p>
    <PxSkeleton v-if="loading" :height="200" />
    <ul v-else-if="inbox.threads.length" class="threads dk-card dk-card--sm">
      <li v-for="t in inbox.threads" :key="t.peer.id" @click="router.push(`/messages/${t.peer.id}`)">
        <PxAvatar :name="t.peer.nickname" :size="42" :online="t.peer.online" />
        <div class="threads__main">
          <div class="threads__top"><b class="dk-pixel">{{ t.peer.nickname }}</b><time class="dk-small dk-muted">{{ timeAgo(t.last.created_at) }}</time></div>
          <div class="threads__last dk-small dk-ko">
            <span v-if="inbox.typingFrom[t.peer.id]" class="typing">입력 중…</span>
            <template v-else><span v-if="t.last.mine" class="dk-muted">나: </span>{{ t.last.body }}</template>
          </div>
        </div>
        <span v-if="t.unread" class="dk-count">{{ t.unread }}</span>
      </li>
    </ul>
    <PxEmpty v-else title="쪽지가 없어요" message="게시글이나 댓글의 '쪽지' 버튼으로 대화를 시작해 보세요." />
  </div>
</template>

<style scoped>
.threads { list-style: none; margin: 0; padding: 0; overflow: hidden; background: var(--dk-paper); }
.threads li { display: flex; gap: 12px; align-items: center; padding: 12px 14px; cursor: pointer; }
.threads li:hover { background: var(--dk-cream); }
.threads li + li { border-top: 2px dashed var(--dk-line); }
.threads__main { flex: 1; min-width: 0; }
.threads__top { display: flex; justify-content: space-between; gap: 8px; }
.threads__last { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--dk-ink-soft); }
.typing { color: var(--dk-info); }
.live-dot { width: 12px; height: 12px; border: 2px solid var(--dk-line); background: var(--dk-ink-mute); display: inline-block; }
.live-dot.on { background: var(--dk-leaf); }
</style>
