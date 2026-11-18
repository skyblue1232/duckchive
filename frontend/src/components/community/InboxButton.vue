<script setup>
import { useRouter } from 'vue-router'
import { useAuthStore } from '../../stores/auth'
import { useInboxStore } from '../../stores/inbox'

/** 화면 맨 위 쪽지 버튼 (안 읽은 쪽지 수 배지, WebSocket 으로 실시간 갱신) */
const router = useRouter()
const auth = useAuthStore()
const inbox = useInboxStore()
function go() {
  router.push(auth.loggedIn ? '/messages' : { path: '/login', query: { redirect: '/messages' } })
}
</script>

<template>
  <button class="inbox-btn" :aria-label="`쪽지함${inbox.unread ? `, 안 읽은 쪽지 ${inbox.unread}개` : ''}`" @click="go">
    <PxIcon name="mail" :size="20" />
    <span v-if="inbox.unread" class="dk-count inbox-btn__badge">{{ inbox.unread > 99 ? '99+' : inbox.unread }}</span>
  </button>
</template>

<style scoped>
.inbox-btn { position: relative; width: 44px; height: 44px; display: grid; place-items: center; background: var(--dk-paper); border: 3px solid var(--dk-line); box-shadow: var(--dk-shadow-sm); cursor: pointer; color: var(--dk-ink); }
.inbox-btn:active { transform: translate(2px, 2px); box-shadow: var(--dk-shadow-press); }
.inbox-btn__badge { position: absolute; top: -9px; right: -10px; }
</style>
