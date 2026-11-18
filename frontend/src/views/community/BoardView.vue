<script setup>
import { BOARDS } from '@duckchive/config'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../../api/client'
import AskTomaButton from '../../components/AskTomaButton.vue'
import InboxButton from '../../components/community/InboxButton.vue'
import PostListItem from '../../components/community/PostListItem.vue'
import { useAuthStore } from '../../stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const boardId = computed(() => route.params.board)
const meta = computed(() => (boardId.value === 'all' ? { label: '전체 글', icon: 'list' } : boardId.value === 'hot' ? { label: 'HOT 게시판', icon: 'fire' } : BOARDS[boardId.value] || { label: '게시판', icon: 'chat' }))
const sort = ref(route.query.sort === 'popular' ? 'popular' : 'latest')
const q = ref('')
const posts = ref([])
const next = ref(null)
const loading = ref(false)
const error = ref('')
const sentinel = ref(null)
let observer

async function load(reset = true) {
  if (loading.value) return
  loading.value = true
  error.value = ''
  try {
    const params = { sort: sort.value, q: q.value, limit: 15, ...(reset ? {} : next.value) }
    if (boardId.value === 'hot') params.hot = true
    else if (boardId.value !== 'all') params.board = boardId.value
    const r = await api.posts(params)
    posts.value = reset ? r.posts : [...posts.value, ...r.posts]
    next.value = r.next
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

watch([boardId, sort], () => load(true))
onMounted(() => {
  load(true)
  // 무한 스크롤: 목록 끝이 보이면 다음 페이지
  observer = new IntersectionObserver((es) => es[0].isIntersecting && next.value && load(false), { rootMargin: '300px' })
  if (sentinel.value) observer.observe(sentinel.value)
})
onBeforeUnmount(() => observer?.disconnect())

function write() {
  const target = { path: '/community/write', query: BOARDS[boardId.value] ? { board: boardId.value } : {} }
  router.push(auth.loggedIn ? target : { path: '/login', query: { redirect: router.resolve(target).fullPath } })
}
</script>

<template>
  <div class="page">
    <PxNavBar :title="meta.label" back @back="router.back()">
      <template #end><InboxButton /></template>
    </PxNavBar>
    <div class="board-tools">
      <PxSegmented v-model="sort" :options="[{ value: 'latest', label: '최신순' }, { value: 'popular', label: '점수순' }]" />
      <AskTomaButton size="sm" mode="basic" :label="`${meta.label} 게시판`" />
      <form class="board-search" role="search" @submit.prevent="load(true)">
        <input v-model="q" class="dk-input" placeholder="제목·내용 검색" aria-label="게시글 검색" />
        <PxButton type="submit" icon="search" icon-only label="검색" />
      </form>
    </div>
    <p v-if="error" class="dk-banner dk-banner--danger dk-small">{{ error }}</p>

    <div class="dk-card dk-card--sm list-card">
      <PostListItem v-for="p in posts" :key="p.id" :post="p" :show-board="boardId === 'all' || boardId === 'hot'"
        @open="router.push(`/community/p/${p.id}`)" @open-course="router.push(`/course/${$event.id}`)" />
      <div v-if="loading" style="padding: 12px"><PxSkeleton :height="90" /></div>
      <PxEmpty v-if="!loading && !posts.length" title="아직 글이 없어요" message="첫 글의 주인공이 되어 보세요!">
        <PxButton tone="yellow" icon="edit" @click="write">글쓰기</PxButton>
      </PxEmpty>
    </div>
    <div ref="sentinel" aria-hidden="true" style="height: 1px" />
    <p v-if="!next && posts.length" class="dk-small dk-muted dk-pixel" style="text-align: center; margin: 16px 0">— 끝 —</p>

    <button class="write-fab" aria-label="글쓰기" @click="write"><PxIcon name="edit" :size="22" /></button>
  </div>
</template>

<style scoped>
.board-tools { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; margin: 4px 0 12px; }
.board-search { flex: 1; min-width: 180px; display: flex; gap: 6px; }
.board-search .dk-input { min-height: 44px; }
.list-card { padding: 0; overflow: hidden; background: var(--dk-paper); }
.write-fab { position: fixed; right: 16px; bottom: calc(var(--dk-tabbar-h) + var(--dk-safe-bottom) + 16px); z-index: 20; width: 56px; height: 56px; display: grid; place-items: center; background: var(--dk-tomato); color: #fff; border: 3px solid var(--dk-line); box-shadow: var(--dk-shadow-sm); cursor: pointer; }
.write-fab:active { transform: translate(2px, 2px); box-shadow: var(--dk-shadow-press); }
@media (min-width: 900px) { .write-fab { bottom: 28px; right: 28px; } }
</style>
