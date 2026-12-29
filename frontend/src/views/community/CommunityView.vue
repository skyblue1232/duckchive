<script setup>
import { BOARDS } from '@duckchive/config'
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../../api/client'
import AskTomaButton from '../../components/AskTomaButton.vue'
import InboxButton from '../../components/community/InboxButton.vue'
import PostListItem from '../../components/community/PostListItem.vue'
import { timeAgo } from '../../lib/format'
import { useAuthStore } from '../../stores/auth'

const router = useRouter()
const auth = useAuthStore()
const boards = ref([])
const hot = ref([])
const latest = ref([])
const loading = ref(true)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    const [b, h, l] = await Promise.all([
      api.boards(), api.ranking({ scope: 'posts', period: 'week', limit: 3 }), api.posts({ limit: 8 }),
    ])
    boards.value = b.boards
    hot.value = h.posts
    latest.value = l.posts
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}
onMounted(load)

function write() {
  router.push(auth.loggedIn ? '/community/write' : { path: '/login', query: { redirect: '/community/write' } })
}
const openPost = (p) => router.push(`/community/p/${p.id}`)
const openCourse = (c) => router.push(`/course/${c.id}`)
</script>

<template>
  <div class="page page--wide comm">
    <header class="comm__head">
      <div>
        <div class="dk-label">DUCK SQUARE</div>
        <h1 class="dk-title" style="margin: 2px 0 0">커뮤니티</h1>
      </div>
      <div class="comm__head-acts">
        <AskTomaButton size="sm" label="커뮤니티" text="토마" />
        <InboxButton />
      </div>
    </header>

    <p v-if="error" class="dk-banner dk-banner--danger dk-small">{{ error }} <PxButton size="sm" @click="load">다시</PxButton></p>

    <!-- 게시판 타일 (에타 메인처럼 최신 글 2개 미리보기) -->
    <section class="board-grid" aria-label="게시판">
      <template v-if="loading && !boards.length"><PxSkeleton v-for="i in 4" :key="i" :height="112" /></template>
      <PxCard v-for="b in boards" :key="b.id" press small tone="white" class="board-tile" @click="router.push(`/community/b/${b.id}`)">
        <div class="board-tile__head">
          <PxChip small :tone="BOARDS[b.id]?.tone"><PxIcon :name="BOARDS[b.id]?.icon || 'chat'" mono :size="12" /><b>{{ b.name }}</b></PxChip>
          <span class="dk-small dk-muted" style="margin-left: auto">{{ b.total }}</span>
        </div>
        <ul class="board-tile__latest dk-small dk-ko">
          <li v-for="p in b.latest" :key="p.id"><span>{{ p.title }}</span><time class="dk-muted">{{ timeAgo(p.created_at) }}</time></li>
          <li v-if="!b.latest.length" class="dk-muted">{{ b.description }}</li>
        </ul>
      </PxCard>
    </section>

    <section class="section">
      <div class="section__head">
        <h2 class="dk-subtitle"><PxIcon name="fire" :size="16" /> 이번 주 인기 글</h2>
        <router-link to="/community/popular" class="section__more">더 보기 ›</router-link>
      </div>
      <div class="dk-card dk-card--sm list-card">
        <PxSkeleton v-if="loading && !hot.length" :height="160" />
        <PostListItem v-for="p in hot" :key="p.id" :post="p" :rank="p.rank" show-board @open="openPost" @open-course="openCourse" />
        <PxEmpty v-if="!loading && !hot.length" message="이번 주엔 아직 인기 글이 없어요." />
      </div>
    </section>

    <section class="section">
      <div class="section__head"><h2 class="dk-subtitle">방금 올라온 글</h2><router-link to="/community/b/all" class="section__more">전체 ›</router-link></div>
      <div class="dk-card dk-card--sm list-card">
        <PxSkeleton v-if="loading && !latest.length" :height="200" />
        <PostListItem v-for="p in latest" :key="p.id" :post="p" show-board @open="openPost" @open-course="openCourse" />
      </div>
    </section>

    <button class="write-fab" aria-label="글쓰기" @click="write"><PxIcon name="edit" :size="22" /><span class="dk-pixel">글쓰기</span></button>
  </div>
</template>

<style scoped>
.comm { padding-top: calc(var(--dk-safe-top) + 16px); }
.comm__head { display: flex; align-items: flex-end; justify-content: space-between; gap: 12px; margin-bottom: 16px; }
.comm__head-acts { display: flex; gap: 10px; align-items: center; }
.board-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; }
.board-grid > :last-child:nth-child(odd) { grid-column: span 2; }
.board-tile { padding: 12px !important; min-width: 0; }
.board-tile__head { display: flex; gap: 6px; align-items: center; }
.board-tile__latest { list-style: none; margin: 8px 0 0; padding: 0; display: grid; gap: 4px; }
.board-tile__latest li { display: flex; gap: 6px; justify-content: space-between; min-width: 0; }
.board-tile__latest li span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.board-tile__latest time { flex: none; font-size: 11px; }
.list-card { padding: 0; overflow: hidden; background: var(--dk-paper); }
.write-fab { position: fixed; right: 16px; bottom: calc(var(--dk-tabbar-h) + var(--dk-safe-bottom) + 16px); z-index: 20; display: inline-flex; gap: 6px; align-items: center; padding: 12px 16px; background: var(--dk-ink); color: var(--dk-paper); border: 3px solid var(--dk-line); box-shadow: var(--dk-shadow-sm); cursor: pointer; }
/* 폰: 아이콘만 남겨 글 카드를 덜 가리게 */
@media (max-width: 480px) { .write-fab { padding: 12px; } .write-fab span { display: none; } }
.write-fab:active { transform: translate(2px, 2px); box-shadow: var(--dk-shadow-press); }
@media (min-width: 900px) {
  .board-grid { grid-template-columns: repeat(5, 1fr); }
  .board-grid > :last-child:nth-child(odd) { grid-column: auto; }
  .write-fab { bottom: 28px; right: 28px; }
}
</style>
