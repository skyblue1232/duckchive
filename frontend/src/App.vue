<script setup>
import { BRAND } from '@duckchive/config'
import { computed, onMounted, ref } from 'vue'
import { RouterView, useRoute, useRouter } from 'vue-router'
import MemberGate from './components/MemberGate.vue'
import { useAccess } from './lib/access'
import { useAppStore } from './stores/app'
import { useAuthStore } from './stores/auth'
import { useChatStore } from './stores/chat'
import { useInboxStore } from './stores/inbox'

const route = useRoute()
const router = useRouter()
const app = useAppStore()
const auth = useAuthStore()
const inbox = useInboxStore()
const chat = useChatStore()
const access = useAccess()
/** 게스트가 회원 전용 화면에 오면 화면 대신 안내를 띄운다. 저장된 토큰을 확인하는 동안은 띄우지 않는다. */
const gate = (r) => ((auth.ready || !auth.token) ? access.gateFor(r) : null)

// 모바일 탭은 5칸(가운데 토마 FAB). '내 덕카이브'는 데스크톱 레일에만, 모바일은 홈 상단 아바타로 들어간다.
const items = computed(() => [
  { id: 'home', label: '홈', icon: 'home' },
  { id: 'dex', label: '도감', icon: 'book' },
  { id: 'chat', label: '토마', icon: 'chat', fab: true, locked: access.locked('chat') },
  { id: 'community', label: '커뮤니티', icon: 'users', locked: access.locked('community'), badge: inbox.unread ? (inbox.unread > 9 ? '9+' : String(inbox.unread)) : '' },
  { id: 'plans', label: '내 일정', icon: 'calendar' },
  { id: 'me', label: '내 덕카이브', icon: 'user', mobile: false },
])
const paths = { home: '/', dex: '/dex', chat: '/chat', community: '/community', plans: '/plans', me: '/me' }
const tab = computed(() => route.meta.tab || 'home')

const transition = ref('dk-fade')
router.beforeEach((to, from) => {
  const a = to.meta.depth ?? 0
  const b = from.meta.depth ?? 0
  transition.value = !from.name ? 'dk-fade' : a > b ? 'dk-slide-left' : a < b ? 'dk-slide-right' : 'dk-fade'
})

function select(id) {
  if (route.meta.tab === id && route.path === paths[id]) window.scrollTo({ top: 0, behavior: 'smooth' })
  else {
    if (id === 'chat') chat.open()          // 탭바로 들어오면 늘 '일반 채팅'부터
    router.push(paths[id])
  }
}

onMounted(() => {
  app.loadMeta()
  if (!auth.ready) auth.init()
})
</script>

<template>
  <PxAppShell :items="items" :model-value="tab" @select="select">
    <template #brand>
      <div class="brand-mini" @click="router.push('/')">
        <PxMascot :size="40" :bob="false" />
        <span class="dk-pixel">{{ BRAND.name }}</span>
      </div>
    </template>
    <template #rail-foot><PxThemeToggle /></template>
    <div v-if="!app.online" class="offline dk-banner dk-banner--danger" role="status">
      <PxIcon name="warn" :size="16" />
      <span class="dk-ko">연결이 불안정해요. 인터넷 연결을 확인하고 다시 시도해 주세요.</span>
      <PxButton size="sm" @click="app.loadMeta()">다시 연결</PxButton>
    </div>
    <RouterView v-slot="{ Component, route: r }">
      <Transition :name="transition" mode="out-in">
        <MemberGate v-if="gate(r)" :key="'gate:' + r.path" :feature="gate(r)" />
        <component :is="Component" v-else :key="r.path" />
      </Transition>
    </RouterView>
  </PxAppShell>
  <PxHost />
</template>

<style>
.brand-mini { display: flex; flex-direction: column; align-items: center; gap: 2px; cursor: pointer; font-size: 12px; }
.offline { margin: calc(var(--dk-safe-top) + 8px) 12px 0; align-items: center; }

/* 화면 전환: 픽셀 느낌의 steps 이징 */
.dk-fade-enter-active, .dk-fade-leave-active { transition: opacity 120ms steps(3); }
.dk-fade-enter-from, .dk-fade-leave-to { opacity: 0; }
.dk-slide-left-enter-active, .dk-slide-left-leave-active, .dk-slide-right-enter-active, .dk-slide-right-leave-active { transition: transform 200ms var(--dk-ease), opacity 160ms; }
.dk-slide-left-enter-from { transform: translateX(28px); opacity: 0; }
.dk-slide-left-leave-to { transform: translateX(-16px); opacity: 0; }
.dk-slide-right-enter-from { transform: translateX(-28px); opacity: 0; }
.dk-slide-right-leave-to { transform: translateX(16px); opacity: 0; }
</style>
