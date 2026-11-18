<script setup>
import { CATEGORIES } from '@duckchive/config'
import { setTheme, theme } from '@duckchive/design'
import { computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import SungdeokCard from '../components/SungdeokCard.vue'
import { devMode } from '../lib/devmode'
import { useAppStore } from '../stores/app'
import { useAuthStore } from '../stores/auth'
import { useInboxStore } from '../stores/inbox'
import { useLibraryStore } from '../stores/library'

const router = useRouter()
const lib = useLibraryStore()
const app = useAppStore()
const auth = useAuthStore()
const inbox = useInboxStore()
onMounted(() => {
  lib.loadPlans()
  app.loadMeta()
})

const rows = computed(() =>
  CATEGORIES.map((c) => {
    const b = lib.badges[c.id]
    return { ...c, plans: b?.plans || 0, done: b?.completed || 0 }
  }).filter((r) => r.plans),
)
const themes = [{ value: 'auto', label: '자동' }, { value: 'light', label: '라이트' }, { value: 'dark', label: '다크' }]
const keyNames = { llm: 'LLM', kopis: 'KOPIS', kakao: '카카오', tmap: 'TMAP' }
</script>

<template>
  <PxNavBar title="내 덕카이브" subtitle="해낸 덕질이 한곳에 쌓여요. 여기가 자랑하는 곳이에요." />
  <div class="page page--wide">
    <PxCard v-if="auth.loggedIn" tone="lavender" class="me-account">
      <PxAvatar :name="auth.user.nickname" :size="48" />
      <div style="flex: 1; min-width: 0">
        <b class="dk-pixel" style="font-size: 18px">{{ auth.user.nickname }}</b>
        <div class="dk-small dk-muted">@{{ auth.user.username }}</div>
      </div>
      <PxButton size="sm" @click="router.push(`/community/u/${auth.user.id}`)">내 프로필</PxButton>
      <PxButton size="sm" tone="ghost" @click="auth.logout(); inbox.reset()">로그아웃</PxButton>
    </PxCard>
    <PxCard v-else dashed class="me-account">
      <PxIcon name="user" :size="28" />
      <div class="dk-ko" style="flex: 1"><b class="dk-pixel">지금은 게스트 모드예요</b><div class="dk-small dk-muted">로그인하면 토마 AI 대화 · 커뮤니티 · 코스 담기 · 쪽지</div></div>
      <PxButton tone="tomato" size="sm" @click="router.push({ path: '/login', query: { redirect: '/me' } })">로그인</PxButton>
    </PxCard>
    <div class="me-grid">
      <section>
        <div class="section__head"><h2 class="dk-subtitle">성덕 카드</h2><span class="dk-small dk-muted">{{ lib.completedPlans.length }}장</span></div>
        <div v-if="lib.completedPlans.length" class="dk-stack">
          <router-link v-for="p in lib.completedPlans" :key="p.id" :to="`/plans/${p.id}`">
            <SungdeokCard :title="p.title" :progress="p.progress" :date="p.visit_date" :sample="p.origin.sample" />
          </router-link>
        </div>
        <PxEmpty v-else title="아직 성덕 카드가 없어요" message="코스를 끝까지 해내면 카드가 생겨요." mood="wink"><PxButton tone="yellow" @click="router.push('/dex')">코스 고르러 가기</PxButton></PxEmpty>
      </section>

      <section>
        <div class="section__head"><h2 class="dk-subtitle">도감 진행률</h2></div>
        <PxCard v-if="rows.length" class="dk-stack">
          <PxProgress v-for="(r, i) in rows" :key="r.id" :value="r.done" :max="r.plans" :tone="['pink', 'yellow', 'green', 'lavender'][i % 4]" :label="r.label" />
        </PxCard>
        <p v-else class="dk-muted dk-small">담은 코스가 생기면 카테고리별 진행률이 보여요.</p>

        <div class="section__head" style="margin-top: 24px"><h2 class="dk-subtitle">설정</h2></div>
        <div class="dk-rows">
          <div class="dk-row-item"><div class="dk-grow"><div class="dk-row-item__title">화면 테마</div><div class="dk-row-item__sub">자동은 기기 설정을 따라가요</div></div><PxSegmented :model-value="theme" :options="themes" @update:model-value="setTheme" /></div>
        </div>
        <div class="dk-rows" style="margin-top: 16px">
          <PxListRow clickable chevron icon="bookmark" title="코스 담기 보관함" sub="커뮤니티에서 담은 코스 · 여러 개 골라 담기/빼기" @click="router.push('/community/saved')" />
          <PxListRow clickable chevron icon="mail" title="쪽지함" :sub="inbox.unread ? `안 읽은 쪽지 ${inbox.unread}개` : '실시간 1:1 쪽지'" @click="router.push(auth.loggedIn ? '/messages' : { path: '/login', query: { redirect: '/messages' } })" />
          <PxListRow clickable chevron icon="globe" title="보여주기 카드" sub="큰 한국어 문장 + 내 언어" @click="router.push('/show')" />
        </div>

        <!-- 개발자 모드(?dev=1 또는 VITE_DEV_TOOLS=true)에서만: 과제 시연·디버깅용 -->
        <template v-if="devMode">
          <div class="section__head" style="margin-top: 24px"><h2 class="dk-subtitle">개발자 도구</h2></div>
          <div class="dk-rows">
            <div class="dk-row-item" style="align-items: flex-start"><div class="dk-grow"><div class="dk-row-item__title">키 상태</div>
              <div class="meta-row" style="margin-top: 6px"><PxChip v-for="(ok, k) in app.meta?.keys || {}" :key="k" small :tone="ok ? 'mint' : 'coral'"><PxIcon :name="ok ? 'check' : 'close'" :size="9" />{{ keyNames[k] }}</PxChip></div>
              <div class="dk-small dk-muted dk-ko" style="margin-top: 6px">{{ app.meta?.setup_hint || (app.online ? '모든 키가 설정돼 있어요.' : '서버에 연결되지 않았어요.') }}</div></div></div>
            <PxListRow clickable chevron icon="list" title="실행 로그" sub="로깅 Agent 세션별 이벤트·판정" @click="router.push('/logs')" />
            <PxListRow clickable chevron icon="gear" title="Tool·Agent 구조" sub="등록된 Tool 명세와 실행 그래프" @click="router.push('/dev')" />
          </div>
        </template>
      </section>
    </div>
  </div>
</template>

<style scoped>
.me-grid { display: grid; gap: var(--dk-6); }
@media (min-width: 860px) { .me-grid { grid-template-columns: 1fr 1fr; align-items: start; } }
.me-account { display: flex; gap: 12px; align-items: center; flex-wrap: wrap; margin-bottom: 8px; }
</style>
