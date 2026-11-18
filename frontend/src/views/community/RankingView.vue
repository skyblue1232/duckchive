<script setup>
import { SCORE_WEIGHTS as W } from '@duckchive/config'
import { onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../../api/client'
import PostListItem from '../../components/community/PostListItem.vue'

const route = useRoute()
const router = useRouter()
const scope = ref(route.query.scope === 'users' ? 'users' : 'posts')
const period = ref('week')
const rows = ref([])
const loading = ref(false)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    const r = await api.ranking({ scope: scope.value, period: period.value, limit: 30 })
    rows.value = scope.value === 'users' ? r.users : r.posts
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}
watch([scope, period], () => {
  router.replace({ query: { scope: scope.value } })
  load()
})
onMounted(load)
</script>

<template>
  <div class="page">
    <PxNavBar title="랭킹" subtitle="점수 높은 순" back @back="router.back()" />
    <div class="rank-tools">
      <PxSegmented v-model="scope" block :options="[{ value: 'posts', label: '자랑 글' }, { value: 'users', label: '성덕' }]" />
      <PxSegmented v-model="period" block :options="[{ value: 'week', label: '주간' }, { value: 'month', label: '월간' }, { value: 'all', label: '전체' }]" />
    </div>
    <details class="rank-rule dk-small">
      <summary class="dk-pixel">점수는 어떻게 매겨요?</summary>
      <p class="dk-ko" style="margin: 6px 0 0">글 점수 = 공감×{{ W.likes }} + 담기×{{ W.saves }} + 댓글×{{ W.comments }} + 챌린지 참여×{{ W.joins }} + 완료×{{ W.done }} + 조회÷{{ W.viewsPer }}<br />
        성덕 점수 = 익명이 아닌 내 글 점수 합 + 내가 완료한 챌린지×{{ W.done }}</p>
    </details>
    <p v-if="error" class="dk-banner dk-banner--danger dk-small">{{ error }}</p>
    <PxSkeleton v-if="loading && !rows.length" :height="300" />

    <div v-else-if="scope === 'posts'" class="dk-card dk-card--sm list-card">
      <PostListItem v-for="p in rows" :key="p.id" :post="p" :rank="p.rank" show-board @open="router.push(`/community/p/${p.id}`)" @open-course="router.push(`/course/${$event.id}`)" />
      <PxEmpty v-if="!rows.length" message="이 기간엔 아직 랭킹이 없어요." />
    </div>

    <ol v-else class="user-rank dk-card dk-card--sm">
      <li v-for="u in rows" :key="u.id" :class="{ me: u.is_me }" @click="router.push(`/community/u/${u.id}`)">
        <span class="user-rank__no dk-pixel" :class="`r${Math.min(u.rank, 4)}`">{{ u.rank }}</span>
        <PxAvatar :name="u.nickname" :size="36" />
        <div class="user-rank__who">
          <b class="dk-pixel">{{ u.nickname }}<span v-if="u.is_me" class="dk-small"> (나)</span></b>
          <span class="dk-small dk-muted dk-ko">글 {{ u.posts }} · 공감 {{ u.likes }} · 챌린지 완료 {{ u.challenges_done }}</span>
        </div>
        <span class="user-rank__score dk-pixel">{{ u.score }}</span>
      </li>
      <PxEmpty v-if="!rows.length" message="이 기간엔 아직 랭킹이 없어요." />
    </ol>
  </div>
</template>

<style scoped>
.rank-tools { display: grid; gap: 8px; margin-bottom: 10px; }
.rank-rule { margin-bottom: 12px; border: 2px dashed var(--dk-line); padding: 8px 10px; background: var(--dk-paper); }
.rank-rule summary { cursor: pointer; }
.list-card { padding: 0; overflow: hidden; background: var(--dk-paper); }
.user-rank { list-style: none; margin: 0; padding: 0; overflow: hidden; }
.user-rank li { display: flex; align-items: center; gap: 12px; padding: 12px 14px; cursor: pointer; background: var(--dk-paper); }
.user-rank li + li { border-top: 2px dashed var(--dk-line); }
.user-rank li.me { background: var(--dk-yellow); }
.user-rank__no { width: 32px; height: 32px; flex: none; display: grid; place-items: center; border: 3px solid var(--dk-line); }
.user-rank__no.r1 { background: var(--dk-star); } .user-rank__no.r2 { background: #e4e4ee; } .user-rank__no.r3 { background: #f3c79a; }
.user-rank__who { flex: 1; min-width: 0; display: grid; }
.user-rank__score { font-size: 18px; }
</style>
