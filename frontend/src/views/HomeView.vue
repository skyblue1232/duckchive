<script setup>
import { BRAND, CATEGORIES, QUICK_PROMPTS } from '@duckchive/config'
import { computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import CourseCard from '../components/CourseCard.vue'
import KeyBanner from '../components/KeyBanner.vue'
import InboxButton from '../components/community/InboxButton.vue'
import { useAccess } from '../lib/access'
import { useAuthStore } from '../stores/auth'
import { useChatStore } from '../stores/chat'
import { useLibraryStore } from '../stores/library'

const router = useRouter()
const lib = useLibraryStore()
const chat = useChatStore()
const auth = useAuthStore()
const access = useAccess()

onMounted(() => {
  lib.loadCourses()
  lib.loadPlans()
})
const next = computed(() => lib.activePlans[0])
const hot = computed(() => [...lib.courses].sort((a, b) => b.challengers - a.challengers).slice(0, 6))
const bubble = computed(() => (lib.completedPlans.length ? '오늘도 덕질 완료!' : next.value ? '오늘도 덕질 가자!' : '무슨 덕질 할래?'))

function ask(q) {
  chat.open({ context: {} })
  router.push({ path: '/chat', query: { q } })
}
</script>

<template>
  <div class="page" style="padding-top: calc(var(--dk-safe-top) + 20px)">
    <header class="hero">
      <div class="dk-label hero__top">K-CULTURE DEOKJIL ARCHIVE</div>
      <div class="hero__theme">
        <InboxButton />
        <button class="hero__me" :aria-label="auth.loggedIn ? '내 덕카이브' : '로그인'" @click="router.push(auth.loggedIn ? '/me' : '/login')">
          <PxAvatar v-if="auth.loggedIn" :name="auth.user.nickname" :size="38" /><PxIcon v-else name="user" :size="20" />
        </button>
        <PxThemeToggle />
      </div>
      <h1 class="logo">{{ BRAND.name }}</h1>
      <p class="hero__copy dk-pixel" style="font-size: 17px; margin: 10px 0 4px">{{ BRAND.tagline }}</p>
      <p class="hero__copy dk-muted dk-small dk-ko" style="margin: 0">{{ BRAND.sub }}</p>
      <div class="hero__mascot"><PxMascot :size="120" :bubble="bubble" mood="wink" /></div>
    </header>

    <div class="pill-scroll" role="list" aria-label="덕질 방법">
      <PxChip v-for="c in CATEGORIES" :key="c.id" clickable :tone="c.tone" role="listitem" @click="router.push({ path: '/dex', query: { cat: c.id } })">
        <PxIcon :name="c.icon" :size="14" />{{ c.label }}
      </PxChip>
    </div>

    <KeyBanner class="section" style="margin-top: 8px" />

    <section class="section">
      <div class="section__head"><h2 class="dk-subtitle">지금 인기 코스</h2><router-link to="/dex" class="section__more">도감 ›</router-link></div>
      <div v-if="lib.loading.courses && !hot.length" class="dk-stack"><PxSkeleton :height="120" /></div>
      <div v-else class="dk-scroll-x"><CourseCard v-for="c in hot" :key="c.id" compact :course="c" @open="router.push(`/course/${c.id}`)" /></div>
      <p v-if="lib.error" class="dk-banner dk-banner--danger dk-small">{{ lib.error }}</p>
    </section>

    <section class="section">
      <div class="section__head"><h2 class="dk-subtitle">토마에게 물어보기</h2><PxChip v-if="access.locked('chat')" small tone="ink"><PxIcon name="lock" :size="10" />회원 전용</PxChip></div>
      <div class="dk-stack">
        <PxCard v-for="q in QUICK_PROMPTS" :key="q" press small tone="yellow" @click="ask(q)">
          <div class="dk-row"><PxIcon name="chat" :size="16" /><span class="dk-ko">{{ q }}</span></div>
        </PxCard>
      </div>
    </section>
  </div>
</template>

<style scoped>
.hero { position: relative; padding: 4px 0 var(--dk-4); min-height: 250px; }
.hero__mascot { position: absolute; right: -4px; top: 70px; }
.hero__theme { position: absolute; right: 0; top: -6px; display: flex; gap: 8px; align-items: center; }
.hero__top { max-width: calc(100% - 160px); }
.hero__me { width: 44px; height: 44px; display: grid; place-items: center; padding: 0; background: var(--dk-paper); border: 3px solid var(--dk-line); box-shadow: var(--dk-shadow-sm); cursor: pointer; color: var(--dk-ink); }
.hero__me .dk-avatar { border: 0; }
.hero__copy { word-break: keep-all; }
/* 폰: 토마가 오른쪽 자리를 차지하니 문구는 왼쪽에서 줄바꿈 */
@media (max-width: 520px) { .hero__copy { max-width: calc(100% - 150px); } }
@media (max-width: 420px) { .logo { font-size: 38px; } .hero__mascot { transform: scale(.85); transform-origin: top right; } .hero__copy { max-width: calc(100% - 128px); } }
@media (min-width: 900px) { .hero { min-height: 260px; } .hero__mascot { right: 20px; } }
</style>
