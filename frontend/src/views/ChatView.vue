<script setup>
import { CHAT_MODES } from '@duckchive/config'
import { usePxConfirm, usePxToast } from '@duckchive/design'
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api/client'
import ChatMessage from '../components/ChatMessage.vue'
import StepTimeline from '../components/StepTimeline.vue'
import { devMode } from '../lib/devmode'
import { useAppStore } from '../stores/app'
import { useChatStore } from '../stores/chat'
import { useLibraryStore } from '../stores/library'

const route = useRoute()
const router = useRouter()
const chat = useChatStore()
const app = useAppStore()
const lib = useLibraryStore()
const toast = usePxToast()
const confirm = usePxConfirm()

const text = ref('')
const runSheet = ref(false)
const settingsSheet = ref(false)
const ta = ref(null)

/** 대화는 하나. 입력창 옆 '꼼꼼히 탐색' 토글을 켜면 토마가 하나씩 찾아보고 확인한 뒤 답한다 */
const deep = computed({ get: () => chat.deep, set: (v) => chat.setDeep(v) })
const cur = computed(() => CHAT_MODES[chat.deep ? 'deep' : 'general'])
const run = computed(() => chat.activeRun || chat.lastDeepRun)

function toBottom() {
  nextTick(() => window.scrollTo({ top: document.body.scrollHeight, behavior: 'smooth' }))
}
watch(() => [chat.messages.length, chat.sending], toBottom)

async function submit(t) {
  const v = (t ?? text.value).trim()
  if (!v) return
  text.value = ''
  autosize()
  await chat.send(v)
}
function onKey(e) {
  if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
    e.preventDefault()
    submit()
  }
}
function autosize() {
  nextTick(() => {
    if (!ta.value) return
    ta.value.style.height = 'auto'
    ta.value.style.height = Math.min(ta.value.scrollHeight, 120) + 'px'
  })
}
function openRun(m) {
  chat.activeRun = m
  runSheet.value = true
}
async function confirmProposal(p) {
  try {
    const r = await api.createPlan({
      course_id: p.course_id, visit_date: p.visit_date, start_time: p.start_time, end_time: p.end_time,
      selected_ids: p.mission_ids, pinned_id: p.pinned?.[0] || null, concert: p.concert, margin_min: p.margin_min,
    })
    lib.upsertPlan(r.plan)
    chat.messages.push({ id: String(Math.random()), role: 'ai', text: `저장했어요: ${p.visit_date} ${p.start_time}~${p.end_time}.${r.conflicts.length ? ` 같은 날 겹치는 일정이 ${r.conflicts.length}개 있어요.` : ''}`, data: { saved_plan: r } })
    toast.ok('내 일정에 저장했어요')
  } catch (e) {
    toast.err(e.message)
  }
}
async function resetChat() {
  if (!chat.messages.length || (await confirm({ title: '대화를 새로 시작할까요?', message: '토마와 나눈 대화와 조건이 지워져요.', okText: '새로 시작' }))) {
    await chat.reset()
    settingsSheet.value = false
  }
}

onMounted(() => {
  app.loadMeta()
  const { plan, course, mission, q, tab: t } = route.query
  if (t === 'deep' || t === 'general') chat.setDeep(t === 'deep')   // 예전 주소(?tab=deep)도 받는다
  if (plan || course) {
    // 계획·미션 문맥 (예: 현장에서 "대기가 30분이래")
    chat.setContext({ plan_id: plan || undefined, course_id: course || undefined, mission_id: mission || undefined, label: route.query.label || undefined })
  }
  if (q || t) router.replace({ path: '/chat' })
  if (q) submit(String(q))
  else toBottom()
})

const ctxLabel = computed(() => chat.context.label || (chat.context.plan_id ? '담아 둔 계획' : chat.context.course_id ? '선택한 코스' : ''))
</script>

<template>
  <PxNavBar title="토마" :large="false">
    <template #start><PxMascot :size="30" :bob="false" /></template>
    <template #end>
      <PxButton tone="ghost" icon-only label="설정" icon="gear" @click="settingsSheet = true" />
    </template>
  </PxNavBar>

  <div class="chat" :class="{ 'chat--deep': deep }">
    <div class="chat__main">
      <div class="page chat__page">
        <div v-if="ctxLabel" class="ctx">
          <PxChip small tone="lavender"><PxIcon name="pin" :size="10" />{{ ctxLabel }}
            <button aria-label="문맥 해제" class="ctx__x" @click="chat.setContext({})"><PxIcon name="close" :size="9" /></button>
          </PxChip>
          <PxChip v-if="chat.context.mission_id" small>미션 {{ chat.context.mission_id }}</PxChip>
        </div>

        <div v-if="!chat.messages.length" class="chat__hello">
          <PxMascot :size="96" :bubble="deep ? '구체적으로 탐색해 줄게!' : '무엇이든 물어봐!'" mood="wink" />
          <p class="hello__mode dk-muted dk-ko dk-small">{{ cur.hello }}</p>
          <div class="dk-stack" style="width: 100%">
            <PxCard v-for="q in cur.prompts" :key="q" press small tone="yellow" @click="submit(q)"><div class="dk-row"><PxIcon name="send" :size="14" /><span class="dk-ko">{{ q }}</span></div></PxCard>
          </div>
        </div>

        <ChatMessage
          v-for="(m, i) in chat.messages" :key="m.id" :msg="m" :latest="i === chat.messages.length - 1" :deep="!!m.deep"
          @send="submit" @confirm="confirmProposal" @run="openRun" @retry="submit"
        />

        <div v-if="chat.sending" class="msg-typing" role="status" aria-live="polite">
          <PxMascot :size="34" :bob="true" />
          <div class="dk-card dk-card--pad dk-card--sm"><span class="dk-small dk-muted dk-ko">{{ deep ? '토마가 하나씩 찾아보고 확인하는 중' : '토마가 답하는 중' }}</span> <span class="dk-ticker"><i /><i /><i /></span>
            <PxButton size="sm" tone="ghost" style="margin-left: 6px" @click="chat.cancel()">취소</PxButton></div>
        </div>
      </div>

      <form class="composer" @submit.prevent="submit()">
        <div class="composer__mode">
          <PxToggle v-model="deep"><span class="dk-small dk-ko"><b>꼼꼼히 탐색</b> <span class="dk-muted">{{ deep ? '· 하나씩 찾아보고 확인해요' : '· 끄면 짧게 바로 답해요' }}</span></span></PxToggle>
        </div>
        <div class="composer__inner">
          <textarea ref="ta" v-model="text" class="dk-input composer__ta" rows="1" :placeholder="cur.placeholder" aria-label="메시지" enterkeyhint="send" @keydown="onKey" @input="autosize" />
          <PxButton type="submit" tone="tomato" icon-only label="보내기" icon="send" :disabled="!text.trim() || chat.sending" />
        </div>
      </form>
    </div>

    <!-- 데스크톱 · 꼼꼼히 탐색을 켰을 때: 토마가 한 일 패널 -->
    <aside v-if="deep" class="chat__side" aria-label="토마가 한 일">
      <h2 class="dk-subtitle" style="margin-bottom: 10px">토마가 한 일</h2>
      <StepTimeline v-if="run" :steps="run.steps" :verdict="run.data?.verdict" :meta="run.data?.meta" />
      <p v-else class="dk-muted dk-small dk-ko">꼼꼼히 탐색으로 물어보면 토마가 무엇을 찾아보고 어떻게 판단했는지 여기에 보여 줘요.</p>
    </aside>
  </div>

  <PxSheet v-model="runSheet" title="토마가 한 일">
    <StepTimeline v-if="run" :steps="run.steps" :verdict="run.data?.verdict" :meta="run.data?.meta" />
  </PxSheet>

  <PxSheet v-model="settingsSheet" title="토마 설정">
    <div class="dk-stack">
      <div class="dk-field"><span class="dk-field__label">꼼꼼히 탐색</span>
        <span class="dk-field__hint dk-ko"><b>끔</b>: 길·맛집·하루 코스처럼 궁금한 걸 짧게 바로 답해요.</span>
        <span class="dk-field__hint dk-ko"><b>켬</b>: 공연 시간·이동 시간·공지를 하나씩 찾아 맞춰 보고, 한 번 더 확인한 뒤 답해요. 판단 근거와 토마가 한 일도 같이 보여 주고, 마음에 들면 바로 일정으로 확정할 수 있어요.</span>
      </div>
      <PxToggle v-if="devMode" v-model="app.settings.workerLlm" :disabled="!deep" @update:model-value="app.saveSettings()">
        [개발자] Worker 재시도 판단에 LLM 사용 (꼼꼼히 탐색)
      </PxToggle>
      <PxButton icon="trash" @click="resetChat">대화 새로 시작</PxButton>
    </div>
  </PxSheet>
</template>

<style scoped>
.chat { display: grid; grid-template-columns: minmax(0, 1fr); min-height: calc(100dvh - var(--dk-navbar-h) - var(--dk-tabbar-h)); }
.chat__main { display: flex; flex-direction: column; min-height: 100%; min-width: 0; }
.chat__page { flex: 1; padding-bottom: 12px; }
.chat__side { display: none; }
.chat__hello { display: flex; flex-direction: column; align-items: center; gap: 12px; padding-top: 16px; }
.hello__mode { text-align: center; max-width: 34ch; margin: 0; }
.ctx { display: flex; gap: 6px; padding-top: 6px; }
.ctx__x { margin-left: 4px; display: inline-grid; place-items: center; }
.msg-typing { display: flex; gap: 8px; align-items: center; margin: 12px 0; }
.composer { position: sticky; bottom: calc(var(--dk-tabbar-h) + var(--dk-safe-bottom)); z-index: 12; background: color-mix(in srgb, var(--dk-cream) 94%, transparent); backdrop-filter: blur(6px); border-top: 3px solid var(--dk-line); padding: 10px var(--dk-4); }
.composer__mode { max-width: var(--dk-content-max); margin: 0 auto 8px; }
.composer__inner { max-width: var(--dk-content-max); margin: 0 auto; display: flex; gap: 8px; align-items: flex-end; }
.composer__ta { resize: none; min-height: 46px; max-height: 120px; line-height: 1.4; }
@media (min-width: 900px) { .composer { bottom: 0; } .chat { min-height: calc(100dvh - var(--dk-navbar-h)); } }
@media (min-width: 1180px) {
  .chat--deep { grid-template-columns: minmax(0, 1fr) 360px; }
  .chat__side { display: block; position: sticky; top: calc(var(--dk-safe-top) + var(--dk-navbar-h)); align-self: start; height: calc(100dvh - var(--dk-safe-top) - var(--dk-navbar-h)); overflow-y: auto; padding: 16px; border-left: 3px solid var(--dk-line); background: var(--dk-paper); }
}
</style>
