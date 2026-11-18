<script setup>
import { BOARDS } from '@duckchive/config'
import { usePxConfirm, usePxToast } from '@duckchive/design'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../../api/client'
import AskTomaButton from '../../components/AskTomaButton.vue'
import CommentThread from '../../components/community/CommentThread.vue'
import PostSummaryBox from '../../components/community/PostSummaryBox.vue'
import { timeAgo } from '../../lib/format'
import { on, subscribePost } from '../../lib/realtime'
import { useAuthStore } from '../../stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const toast = usePxToast()
const confirm = usePxConfirm()
const id = Number(route.params.id)

const post = ref(null)
const comments = ref([])
const error = ref('')
const busy = ref('')
const busyCourse = ref('')
const draft = ref('')
const anonymous = ref(true)
const replyTo = ref(null)
const fresh = ref({})
const input = ref(null)
const board = computed(() => BOARDS[post.value?.board_id] || BOARDS.free)

async function load() {
  try {
    const r = await api.getPost(id)
    post.value = r.post
    comments.value = r.comments
  } catch (e) {
    error.value = e.message
  }
}

function needLogin() {
  if (auth.loggedIn) return false
  router.push({ path: '/login', query: { redirect: route.fullPath } })
  return true
}

// ---- 실시간: 새 댓글 · 삭제 · 카운트 ----
function flash(cid) {
  fresh.value = { ...fresh.value, [cid]: true }
  setTimeout(() => { const n = { ...fresh.value }; delete n[cid]; fresh.value = n }, 1500)
}
function upsertComment(c) {
  if (c.parent_id) {
    const parent = comments.value.find((x) => x.id === c.parent_id)
    if (!parent) return load()
    const i = parent.replies.findIndex((x) => x.id === c.id)
    i >= 0 ? (parent.replies[i] = c) : parent.replies.push(c)
  } else {
    const i = comments.value.findIndex((x) => x.id === c.id)
    i >= 0 ? (comments.value[i] = { ...c, replies: comments.value[i].replies }) : comments.value.push({ ...c, replies: [] })
  }
}
const offs = []
let unsub = () => {}
onMounted(async () => {
  await load()
  unsub = subscribePost(id)
  offs.push(on('comment:new', (e) => {
    if (e.post_id !== id) return
    const exists = comments.value.some((c) => c.id === e.comment.id || c.replies?.some((r) => r.id === e.comment.id))
    if (exists) return
    upsertComment(e.comment)
    flash(e.comment.id)
    if (post.value) post.value.counts.comments += 1
  }))
  offs.push(on('comment:deleted', (e) => e.post_id === id && load()))
  offs.push(on('post:counts', (e) => {
    if (e.post_id === id && post.value) {
      post.value.counts = e.counts
      post.value.score = e.score
    }
  }))
})
onBeforeUnmount(() => {
  unsub()
  offs.forEach((f) => f())
})

// ---- 반응 ----
async function act(kind) {
  if (needLogin()) return
  busy.value = kind
  try {
    if (kind === 'like') post.value = await api.likePost(id)
    if (kind === 'save') {
      post.value = await api.savePost(id)
      if (post.value.courses.length) toast.ok(post.value.me.saved ? `코스 ${post.value.courses.length}개를 담았어요` : '담기를 취소했어요')
    }
  } catch (e) {
    toast.err(e.message)
  } finally {
    busy.value = ''
  }
}
async function challenge(status) {
  if (needLogin()) return
  busy.value = 'challenge'
  try {
    post.value = { ...(await api.challenge(id, status)), participants: post.value.participants }
    toast.ok(status === 'done' ? '챌린지 완료! 성덕 점수 +5' : status ? '챌린지 참여!' : '참여를 취소했어요')
    load()
  } catch (e) {
    toast.err(e.message)
  } finally {
    busy.value = ''
  }
}
async function toggleCourse(c) {
  if (needLogin()) return
  busyCourse.value = c.id
  try {
    if (c.saved) await api.removeSaved([c.id])
    else await api.addSaved([c.id], id)
    c.saved = !c.saved
    toast.ok(c.saved ? '내 코스 보관함에 담았어요' : '보관함에서 뺐어요')
  } catch (e) {
    toast.err(e.message)
  } finally {
    busyCourse.value = ''
  }
}

// ---- 댓글 ----
function startReply(c) {
  replyTo.value = c
  input.value?.focus()
}
async function submit() {
  if (needLogin() || !draft.value.trim()) return
  busy.value = 'comment'
  try {
    const c = await api.addComment(id, { body: draft.value, anonymous: anonymous.value, parent_id: replyTo.value?.id })
    upsertComment(c)
    flash(c.id)
    post.value.counts.comments += 1
    draft.value = ''
    replyTo.value = null
  } catch (e) {
    toast.err(e.message)
  } finally {
    busy.value = ''
  }
}
async function removeComment(c) {
  if (!(await confirm({ title: '댓글 삭제', message: '이 댓글을 지울까요?', okText: '삭제', danger: true }))) return
  try {
    await api.deleteComment(c.id)
    await load()
  } catch (e) {
    toast.err(e.message)
  }
}

async function removePost() {
  if (!(await confirm({ title: '글 삭제', message: '댓글·공감도 함께 사라져요. 지울까요?', okText: '삭제', danger: true }))) return
  try {
    await api.deletePost(id)
    toast.ok('글을 지웠어요')
    router.replace(`/community/b/${post.value.board_id}`)
  } catch (e) {
    toast.err(e.message)
  }
}

function message(author) {
  if (needLogin()) return
  router.push(`/messages/${author.id}`)
}
</script>

<template>
  <div class="page post-page">
    <PxNavBar :title="board.label" :large="false" back @back="router.back()">
      <template #end>
        <template v-if="post?.author.is_me">
          <PxButton size="sm" icon="edit" icon-only label="수정" @click="router.push({ path: '/community/write', query: { edit: id } })" />
          <PxButton size="sm" icon="trash" icon-only label="삭제" tone="danger" @click="removePost" />
        </template>
      </template>
    </PxNavBar>

    <PxEmpty v-if="error" title="글을 열 수 없어요" :message="error"><PxButton @click="router.push('/community')">커뮤니티로</PxButton></PxEmpty>
    <PxSkeleton v-else-if="!post" :height="320" />

    <template v-else>
      <article class="dk-card dk-card--pad post">
        <header class="post__author">
          <PxAvatar :name="post.author.nickname" :anonymous="post.author.anonymous" :size="40" />
          <div style="min-width: 0">
            <router-link v-if="post.author.id" :to="`/community/u/${post.author.id}`" class="dk-pixel post__nick">{{ post.author.nickname }}</router-link>
            <b v-else class="dk-pixel">{{ post.author.nickname }}</b>
            <div class="dk-small dk-muted">{{ timeAgo(post.created_at) }} · 조회 {{ post.views }}<template v-if="post.updated_at !== post.created_at"> · 수정됨</template></div>
          </div>
          <PxButton v-if="post.author.id && !post.author.is_me" size="sm" icon="mail" style="margin-left: auto" @click="message(post.author)">쪽지</PxButton>
        </header>
        <h1 class="post__title dk-ko">
          <span v-if="post.hot" class="post__hot dk-pixel"><PxIcon name="fire" :size="12" />HOT</span>{{ post.title }}
        </h1>
        <p class="post__body dk-ko">{{ post.body }}</p>
        <PostSummaryBox :post="post" :busy-course="busyCourse" @open-course="router.push(`/course/${$event.id}`)" @toggle-course="toggleCourse" />

        <div v-if="post.type === 'challenge'" class="post__challenge">
          <template v-if="!post.me.joined"><PxButton tone="mint" block icon="flag" :loading="busy === 'challenge'" @click="challenge('joined')">나도 도전</PxButton></template>
          <template v-else-if="post.me.joined === 'joined'">
            <PxButton tone="yellow" icon="check" :loading="busy === 'challenge'" @click="challenge('done')">완료 인증</PxButton>
            <PxButton tone="ghost" size="sm" @click="challenge(null)">참여 취소</PxButton>
          </template>
          <template v-else><PxStamp text="챌린지 완료" icon="check" /><PxButton tone="ghost" size="sm" @click="challenge('joined')">완료 취소</PxButton></template>
          <div v-if="post.participants?.length" class="post__joiners dk-small">
            <span v-for="p in post.participants" :key="p.nickname" class="post__joiner" :class="{ done: p.status === 'done' }">
              <PxAvatar :name="p.nickname" :size="18" />{{ p.nickname }}
            </span>
          </div>
        </div>

        <footer class="post__acts">
          <PxButton :tone="post.me.liked ? 'pink' : 'white'" icon="heart" :loading="busy === 'like'" @click="act('like')">공감 {{ post.counts.likes }}</PxButton>
          <PxButton :tone="post.me.saved ? 'ink' : 'white'" icon="bookmark" :loading="busy === 'save'" @click="act('save')">
            {{ post.courses.length ? (post.me.saved ? '코스 담음' : '코스 담기') : (post.me.saved ? '스크랩됨' : '스크랩') }} {{ post.counts.saves }}
          </PxButton>
          <AskTomaButton size="sm" mode="basic" :course-id="post.courses[0]?.id || ''" :label="post.title" />
          <span class="post__score dk-pixel" title="공감×3 + 담기×4 + 댓글×2 + 참여×3 + 완료×5 + 조회÷10">{{ post.score }}점</span>
        </footer>
      </article>

      <section class="section">
        <h2 class="dk-subtitle">댓글 {{ post.counts.comments }}</h2>
        <div class="dk-card dk-card--sm" style="padding: 0 12px">
          <CommentThread :comments="comments" :reply-to="replyTo?.id || 0" :fresh="fresh" @reply="startReply" @delete="removeComment" @message="message" />
          <PxEmpty v-if="!comments.length" message="첫 댓글을 남겨 보세요." />
        </div>
      </section>

      <form class="composer" @submit.prevent="submit">
        <div v-if="replyTo" class="composer__reply dk-small">
          <PxIcon name="reply" :size="11" /> <b>{{ replyTo.author.nickname }}</b>에게 답글
          <button type="button" class="composer__x" aria-label="답글 취소" @click="replyTo = null"><PxIcon name="close" :size="11" /></button>
        </div>
        <div class="composer__row">
          <PxCheck v-model="anonymous" label="익명"><span class="dk-small dk-pixel">익명</span></PxCheck>
          <input ref="input" v-model="draft" class="dk-input" maxlength="500" :placeholder="auth.loggedIn ? '댓글을 입력하세요' : '로그인하고 댓글 달기'" aria-label="댓글" @focus="needLogin()" />
          <PxButton type="submit" tone="tomato" icon="send" icon-only label="등록" :loading="busy === 'comment'" :disabled="!draft.trim()" />
        </div>
      </form>
    </template>
  </div>
</template>

<style scoped>
.post-page { padding-bottom: calc(var(--dk-tabbar-h) + var(--dk-safe-bottom) + 96px); }
.post { display: grid; gap: 12px; }
.post__author { display: flex; gap: 10px; align-items: center; }
.post__nick { color: inherit; text-decoration: none; }
.post__title { margin: 4px 0 0; font-size: 21px; line-height: 1.35; }
.post__hot { display: inline-flex; gap: 2px; align-items: center; margin-right: 8px; color: var(--dk-tomato); font-size: 12px; vertical-align: middle; }
.post__body { margin: 0; white-space: pre-wrap; line-height: 1.65; }
.post__challenge { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.post__joiners { display: flex; flex-wrap: wrap; gap: 6px; width: 100%; }
.post__joiner { display: inline-flex; align-items: center; gap: 4px; padding: 2px 6px 2px 2px; border: 2px solid var(--dk-line); background: var(--dk-paper); }
.post__joiner.done { background: var(--dk-mint); }
.post__acts { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; border-top: 3px dashed var(--dk-line); padding-top: 12px; }
.post__score { margin-left: auto; background: var(--dk-yellow); border: 3px solid var(--dk-line); padding: 4px 10px; }
.composer { position: fixed; left: 0; right: 0; bottom: calc(var(--dk-tabbar-h) + var(--dk-safe-bottom)); z-index: 25; background: var(--dk-paper); border-top: 3px solid var(--dk-line); padding: 8px 12px; }
.composer__row { display: flex; gap: 8px; align-items: center; max-width: var(--dk-content-max); margin: 0 auto; }
.composer__row .dk-input { min-height: 44px; flex: 1; }
.composer__reply { display: flex; gap: 4px; align-items: center; max-width: var(--dk-content-max); margin: 0 auto 6px; }
.composer__x { margin-left: auto; background: none; border: 0; cursor: pointer; color: var(--dk-ink); }
@media (min-width: 900px) {
  .post-page { padding-bottom: 110px; }
  .composer { left: var(--dk-rail-w); bottom: 0; }
}
</style>
