<script setup>
import { usePxToast } from '@duckchive/design'
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../../api/client'
import { clock, timeAgo } from '../../lib/format'
import { on, typing } from '../../lib/realtime'
import { useInboxStore } from '../../stores/inbox'

const route = useRoute()
const router = useRouter()
const toast = usePxToast()
const inbox = useInboxStore()
const peerId = route.params.peer
const peer = ref(null)
const msgs = ref([])
const hasMore = ref(false)
const draft = ref('')
const sending = ref(false)
const error = ref('')
const list = ref(null)
const peerTyping = computed(() => !!inbox.typingFrom[peerId])
const lastMineRead = computed(() => [...msgs.value].reverse().find((m) => m.mine)?.read_at)

function scrollEnd() {
  nextTick(() => list.value?.scrollTo({ top: list.value.scrollHeight }))
}
async function load(older = false) {
  try {
    const r = await api.thread(peerId, older ? msgs.value[0]?.id : undefined)
    peer.value = r.peer
    msgs.value = older ? [...r.messages, ...msgs.value] : r.messages
    hasMore.value = r.has_more
    inbox.markThreadRead(peerId)
    if (!older) scrollEnd()
  } catch (e) {
    error.value = e.message
  }
}

const offs = []
onMounted(() => {
  inbox.activePeer = peerId
  load()
  offs.push(on('dm:new', (e) => {
    const m = e.message
    const mine = m.mine && m.receiver_id === peerId
    const theirs = !m.mine && e.from.id === peerId
    if ((mine || theirs) && !msgs.value.some((x) => x.id === m.id)) {
      msgs.value.push(m)
      scrollEnd()
      if (theirs) api.readThread(peerId).catch(() => {})
    }
  }))
  offs.push(on('dm:read', (e) => {
    if (e.peer_id === peerId) msgs.value = msgs.value.map((m) => (m.mine && !m.read_at ? { ...m, read_at: new Date().toISOString() } : m))
  }))
  offs.push(on('presence', (e) => { if (e.user_id === peerId && peer.value) peer.value.online = e.online }))
})
onBeforeUnmount(() => {
  inbox.activePeer = null
  offs.forEach((f) => f())
})

let lastTyping = 0
function onInput() {
  if (Date.now() - lastTyping > 1500) {
    lastTyping = Date.now()
    typing(peerId)
  }
}
async function send() {
  const body = draft.value.trim()
  if (!body) return
  sending.value = true
  try {
    const m = await api.sendMessage(peerId, body)
    if (!msgs.value.some((x) => x.id === m.id)) msgs.value.push(m)
    inbox.upsertThread({ id: peerId, nickname: peer.value?.nickname || '', online: peer.value?.online }, m, false)
    draft.value = ''
    scrollEnd()
  } catch (e) {
    toast.err(e.message)
  } finally {
    sending.value = false
  }
}
const dayOf = (iso) => new Date(iso).toDateString()
</script>

<template>
  <div class="page thread-page">
    <PxNavBar :title="peer?.nickname || '쪽지'" :subtitle="peer ? (peerTyping ? '입력 중…' : peer.online ? '접속 중' : '오프라인') : ''" :large="false" back @back="router.back()">
      <template #end><PxAvatar v-if="peer" :name="peer.nickname" :size="32" :online="peer.online" @click="router.push(`/community/u/${peerId}`)" /></template>
    </PxNavBar>
    <PxEmpty v-if="error" title="대화를 열 수 없어요" :message="error" />
    <div v-else ref="list" class="bubbles" aria-live="polite">
      <PxButton v-if="hasMore" size="sm" tone="ghost" style="align-self: center" @click="load(true)">이전 쪽지 더 보기</PxButton>
      <template v-for="(m, i) in msgs" :key="m.id">
        <div v-if="i === 0 || dayOf(msgs[i - 1].created_at) !== dayOf(m.created_at)" class="bubbles__day dk-small dk-pixel">{{ timeAgo(m.created_at) }}</div>
        <div class="bubble" :class="m.mine ? 'bubble--me' : 'bubble--them'">
          <p class="dk-ko">{{ m.body }}</p>
          <span class="bubble__meta dk-small">{{ clock(m.created_at) }}<template v-if="m.mine && !m.read_at"> · 1</template></span>
        </div>
      </template>
      <div v-if="peerTyping" class="bubble bubble--them bubble--typing" aria-label="상대가 입력 중"><span /><span /><span /></div>
      <p v-if="lastMineRead" class="dk-small dk-muted dk-pixel" style="align-self: flex-end; margin: 0">읽음</p>
    </div>
    <form class="dm-composer" @submit.prevent="send">
      <input v-model="draft" class="dk-input" maxlength="500" placeholder="쪽지 보내기" aria-label="쪽지 내용" @input="onInput" />
      <PxButton type="submit" tone="tomato" icon="send" icon-only label="보내기" :loading="sending" :disabled="!draft.trim()" />
    </form>
  </div>
</template>

<style scoped>
.thread-page { display: flex; flex-direction: column; height: calc(100dvh - var(--dk-tabbar-h) - var(--dk-safe-bottom)); padding-bottom: 0; }
.bubbles { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 8px; padding: 8px 2px 12px; }
.bubbles__day { align-self: center; background: var(--dk-paper); border: 2px solid var(--dk-line); padding: 2px 8px; }
.bubble { max-width: 78%; padding: 8px 12px; border: 3px solid var(--dk-line); position: relative; }
.bubble p { margin: 0; white-space: pre-wrap; word-break: break-word; }
.bubble--me { align-self: flex-end; background: var(--dk-yellow); box-shadow: 3px 3px 0 var(--dk-ink); }
.bubble--them { align-self: flex-start; background: var(--dk-paper); }
.bubble__meta { display: block; text-align: right; color: var(--dk-ink-soft); font-size: 10.5px; margin-top: 2px; }
.bubble--typing { display: flex; gap: 4px; padding: 12px; }
.bubble--typing span { width: 6px; height: 6px; background: var(--dk-ink); animation: blink 1s steps(2) infinite; }
.bubble--typing span:nth-child(2) { animation-delay: .2s; } .bubble--typing span:nth-child(3) { animation-delay: .4s; }
@keyframes blink { 50% { opacity: .2; } }
.dm-composer { display: flex; gap: 8px; padding: 10px 0 12px; border-top: 3px solid var(--dk-line); background: var(--dk-cream); }
.dm-composer .dk-input { min-height: 46px; flex: 1; }
@media (min-width: 900px) { .thread-page { height: 100dvh; } }
</style>
