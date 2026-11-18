<script setup>
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../../api/client'
import PostListItem from '../../components/community/PostListItem.vue'
import { useAuthStore } from '../../stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const user = ref(null)
const posts = ref([])
const error = ref('')
onMounted(async () => {
  try {
    const r = await api.profile(route.params.id)
    user.value = r.user
    posts.value = r.posts
  } catch (e) {
    error.value = e.message
  }
})
function dm() {
  router.push(auth.loggedIn ? `/messages/${user.value.id}` : { path: '/login', query: { redirect: `/messages/${user.value.id}` } })
}
</script>

<template>
  <div class="page">
    <PxNavBar :title="user?.nickname || '프로필'" :large="false" back @back="router.back()" />
    <PxEmpty v-if="error" :message="error" />
    <PxSkeleton v-else-if="!user" :height="160" />
    <template v-else>
      <PxCard tone="lavender" class="prof">
        <PxAvatar :name="user.nickname" :size="64" />
        <div style="min-width: 0; flex: 1">
          <h1 class="dk-pixel" style="margin: 0; font-size: 22px">{{ user.nickname }}</h1>
          <p class="dk-small dk-ko" style="margin: 4px 0 0">{{ user.bio || '소개가 아직 없어요' }}</p>
        </div>
        <PxButton v-if="!user.is_me" size="sm" icon="mail" @click="dm">쪽지</PxButton>
      </PxCard>
      <div class="prof-stats">
        <div><b class="dk-pixel">{{ user.score }}</b><span class="dk-small">성덕 점수</span></div>
        <div><b class="dk-pixel">{{ user.rank ? `${user.rank}위` : '-' }}</b><span class="dk-small">전체 랭킹</span></div>
        <div><b class="dk-pixel">{{ user.stats.posts }}</b><span class="dk-small">글</span></div>
        <div><b class="dk-pixel">{{ user.stats.challenges_done }}</b><span class="dk-small">챌린지 완료</span></div>
      </div>
      <section class="section">
        <h2 class="dk-subtitle">쓴 글</h2>
        <div class="dk-card dk-card--sm" style="padding: 0; overflow: hidden">
          <PostListItem v-for="p in posts" :key="p.id" :post="p" show-board @open="router.push(`/community/p/${p.id}`)" @open-course="router.push(`/course/${$event.id}`)" />
          <PxEmpty v-if="!posts.length" message="아직 쓴 글이 없어요." />
        </div>
      </section>
    </template>
  </div>
</template>

<style scoped>
.prof { display: flex; gap: 14px; align-items: center; }
.prof-stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-top: 12px; }
.prof-stats > div { display: grid; text-align: center; gap: 2px; padding: 10px 4px; border: 3px solid var(--dk-line); background: var(--dk-paper); }
.prof-stats b { font-size: 18px; }
</style>
