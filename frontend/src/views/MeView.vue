<script setup>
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

// MY 도감 스티커 8칸 (기획서) — 완주한 카테고리 · 일정만큼 채움. 카테고리별 진행률 막대 대신 이것 하나로 보여 준다.
const SLOT_ICONS = ['heart', 'star', 'cat', 'apple', 'note', 'film', 'dog', 'cup']
const earned = computed(() => Object.values(lib.badges).filter((b) => b.completed > 0).length + lib.completedPlans.length)
const slots = computed(() => SLOT_ICONS.map((ic, i) => ({ ic, on: i < Math.min(8, earned.value) })))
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
      <div class="me-account__actions">
        <PxButton size="sm" @click="router.push(`/community/u/${auth.user.id}`)">내 프로필</PxButton>
        <PxButton size="sm" tone="ghost" @click="auth.logout(); inbox.reset()">로그아웃</PxButton>
      </div>
    </PxCard>
    <PxCard v-else dashed class="me-account">
      <PxIcon name="user" :size="28" />
      <div class="dk-ko" style="flex: 1"><b class="dk-pixel">지금은 게스트 모드예요</b><div class="dk-small dk-muted">로그인하면 토마 AI 대화 · 커뮤니티 · 쪽지</div></div>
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
        <div class="section__head"><h2 class="dk-subtitle">MY 도감</h2><span class="dk-small dk-muted">{{ Math.min(8, earned) }}/8</span></div>
        <div class="slot-grid">
          <div v-for="(s, i) in slots" :key="i" class="slot" :class="{ 'slot--empty': !s.on }"><PxIcon v-if="s.on" :name="s.ic" :size="38" /><span v-else>?</span></div>
        </div>
        <p class="dk-muted dk-small dk-ko" style="margin: 8px 0 0">코스를 끝까지 해내면 스티커가 하나씩 채워져요.</p>

        <div class="section__head" style="margin-top: 24px"><h2 class="dk-subtitle">설정</h2></div>
        <div class="dk-rows">
          <div class="dk-row-item"><div class="dk-grow"><div class="dk-row-item__title">화면 테마</div><div class="dk-row-item__sub">자동은 기기 설정을 따라가요</div></div><PxSegmented :model-value="theme" :options="themes" @update:model-value="setTheme" /></div>
        </div>
        <div class="dk-rows" style="margin-top: 16px">
          <PxListRow clickable chevron icon="mail" title="쪽지함" :sub="inbox.unread ? `안 읽은 쪽지 ${inbox.unread}개` : '실시간 1:1 쪽지'" @click="router.push(auth.loggedIn ? '/messages' : { path: '/login', query: { redirect: '/messages' } })" />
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
.me-grid { display: grid; gap: var(--dk-8); }
@media (min-width: 860px) { .me-grid { grid-template-columns: 1fr 1fr; align-items: start; } }
.me-account { display: flex; gap: 12px 14px; align-items: center; flex-wrap: wrap; margin-bottom: var(--dk-8); }
.me-account__actions { display: flex; gap: 8px; }
/* 폰: 버튼은 이름 아래 한 줄로 내려 이름을 가리지 않게 */
@media (max-width: 480px) { .me-account__actions { flex-basis: 100%; } .me-account__actions > * { flex: 1; } }
</style>
