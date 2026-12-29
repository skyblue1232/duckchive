<script setup>
import { SCORE_WEIGHTS as W } from '@duckchive/config'
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../../api/client'
import PostListItem from '../../components/community/PostListItem.vue'

/** 이번 주 인기 글 — 조회 · 공감 · 댓글 · 스크랩 · 챌린지 참여를 합한 점수 순 (최근 7일 글) */
const router = useRouter()
const rows = ref([])
const loading = ref(true)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    rows.value = (await api.ranking({ scope: 'posts', period: 'week', limit: 30 })).posts
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}
onMounted(load)
</script>

<template>
  <div class="page">
    <PxNavBar title="이번 주 인기 글" subtitle="최근 7일 · 반응이 많은 순" back @back="router.back()" />
    <p class="dk-small dk-muted dk-ko rule">
      점수 = 공감×{{ W.likes }} + 스크랩×{{ W.saves }} + 댓글×{{ W.comments }} + 챌린지 참여×{{ W.joins }} + 완료×{{ W.done }} + 조회÷{{ W.viewsPer }}
    </p>
    <p v-if="error" class="dk-banner dk-banner--danger dk-small">{{ error }} <PxButton size="sm" @click="load">다시</PxButton></p>
    <PxSkeleton v-if="loading && !rows.length" :height="300" />
    <div v-else class="dk-card dk-card--sm list-card">
      <PostListItem v-for="p in rows" :key="p.id" :post="p" :rank="p.rank" show-board @open="router.push(`/community/p/${p.id}`)" @open-course="router.push(`/course/${$event.id}`)" />
      <PxEmpty v-if="!rows.length" message="이번 주엔 아직 인기 글이 없어요." />
    </div>
  </div>
</template>

<style scoped>
.rule { margin: 0 0 12px; }
.list-card { padding: 0; overflow: hidden; background: var(--dk-paper); }
</style>
