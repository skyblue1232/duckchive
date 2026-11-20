import { CHAT_TABS } from '@duckchive/config'
import { defineStore } from 'pinia'
import { computed, reactive, ref } from 'vue'
import { api } from '../api/client'
import { useAppStore } from './app'

/**
 * 토마 대화 — 탭 두 개가 각자 대화를 이어 간다.
 *  general (일반 채팅)      어디서 들어와도 기본. 서버 mode=basic
 *  deep    (깊게 탐색하기)  할 일을 나눠 찾아보고 한 번 더 확인. 서버 mode=pw
 * 문맥(코스·계획)은 두 탭이 함께 쓴다.
 */
const KEY = 'duckchive:chat:v2'
const OLD_KEY = 'duckchive:chat'
const newSession = () => 's-' + Math.random().toString(36).slice(2, 10)
const newId = () => crypto.randomUUID?.() || String(Math.random())

function load() {
  try {
    const v2 = JSON.parse(sessionStorage.getItem(KEY) || 'null')
    if (v2) return v2
    const old = JSON.parse(sessionStorage.getItem(OLD_KEY) || 'null')   // 예전 한 갈래 대화 → 일반 채팅으로
    if (old) return { tab: 'general', context: {}, threads: { general: { sessionId: old.sessionId, messages: old.messages || [] } } }
  } catch { /* 깨진 값은 버린다 */ }
  return null
}

export const useChatStore = defineStore('chat', () => {
  const saved = load()
  const tab = ref(saved?.tab in CHAT_TABS ? saved.tab : 'general')
  const context = ref(saved?.context || {})          // { plan_id, course_id, mission_id, label }
  const threads = reactive(Object.fromEntries(Object.keys(CHAT_TABS).map((k) => [k, {
    sessionId: saved?.threads?.[k]?.sessionId || newSession(),
    messages: saved?.threads?.[k]?.messages || [],
    activeRun: null,                                   // 우측 패널/시트에 보여 줄 실행 기록
  }])))
  const sending = ref(false)
  const sendingTab = ref(null)
  let controller = null

  const thread = computed(() => threads[tab.value])
  const messages = computed(() => thread.value.messages)
  const sessionId = computed(() => thread.value.sessionId)
  const activeRun = computed({ get: () => thread.value.activeRun, set: (v) => { thread.value.activeRun = v } })
  const lastAi = computed(() => [...messages.value].reverse().find((m) => m.role === 'ai' && !m.error))

  function persist() {
    try {
      // steps 는 길어서 최근 8개 메시지만 남긴다
      const slim = (list) => list.map((m, i, a) => (m.role === 'ai' && i < a.length - 8 ? { ...m, steps: undefined } : m)).slice(-30)
      sessionStorage.setItem(KEY, JSON.stringify({
        tab: tab.value, context: context.value,
        threads: Object.fromEntries(Object.entries(threads).map(([k, t]) => [k, { sessionId: t.sessionId, messages: slim(t.messages) }])),
      }))
    } catch { /* 용량 초과 등은 무시 */ }
  }

  function setTab(t) {
    if (!(t in CHAT_TABS) || t === tab.value) return
    tab.value = t
    persist()
  }

  function setContext(c) {
    const same = JSON.stringify(c) === JSON.stringify(context.value)
    context.value = c
    if (!same) persist()
  }

  /** 다른 화면에서 토마로 들어올 때: 기본은 일반 채팅 */
  function open({ context: c, tab: t = 'general' } = {}) {
    if (c) setContext(c)
    setTab(t)
  }

  async function send(text, { to = tab.value } = {}) {
    const msg = text.trim()
    if (!msg || sending.value) return
    const app = useAppStore()
    const th = threads[to]
    th.messages.push({ id: newId(), role: 'user', text: msg })
    sending.value = true
    sendingTab.value = to
    controller = new AbortController()
    try {
      const { label, ...ctx } = context.value
      const r = await api.chat({ session_id: th.sessionId, message: msg, context: ctx, mode: CHAT_TABS[to].mode, worker_llm: app.settings.workerLlm }, { signal: controller.signal })
      const m = { id: r.meta?.run_id || newId(), role: 'ai', text: r.reply, data: r, steps: r.steps, tab: to, question: msg }
      th.messages.push(m)
      th.activeRun = m
    } catch (e) {
      if (e?.name === 'AbortError') return
      th.messages.push({ id: newId(), role: 'ai', error: true, retry: msg, text: e.message || '지금은 답을 만들지 못했어요.' })
    } finally {
      sending.value = false
      sendingTab.value = null
      persist()
    }
  }

  /** 일반 채팅에서 받은 질문을 깊게 탐색하기에서 다시 알아본다 */
  async function deepen(question) {
    setTab('deep')
    await send(question, { to: 'deep' })
  }

  function cancel() {
    controller?.abort()
    sending.value = false
    sendingTab.value = null
  }

  /** 지금 탭의 대화만 새로 시작한다 */
  async function reset() {
    cancel()
    const th = thread.value
    try { await api.resetMemory(th.sessionId) } catch { /* 서버 기억이 없어도 무방 */ }
    th.sessionId = newSession()
    th.messages = []
    th.activeRun = null
    persist()
  }

  return { tab, threads, thread, sessionId, messages, context, sending, sendingTab, activeRun, lastAi, send, deepen, cancel, reset, setContext, setTab, open }
})
