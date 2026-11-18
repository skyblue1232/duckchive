import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { api } from '../api/client'
import { useAppStore } from './app'

const KEY = 'duckchive:chat'

function load() {
  try {
    return JSON.parse(sessionStorage.getItem(KEY) || 'null')
  } catch {
    return null
  }
}

export const useChatStore = defineStore('chat', () => {
  const saved = load()
  const sessionId = ref(saved?.sessionId || 's-' + Math.random().toString(36).slice(2, 10))
  const messages = ref(saved?.messages || [])
  const context = ref(saved?.context || {})          // { plan_id, course_id, mission_id, label }
  const sending = ref(false)
  const activeRun = ref(null)                         // 우측 패널/시트에 보여 줄 실행 기록
  let controller = null

  function persist() {
    try {
      // 사진 등 큰 값이 없는 대화만 저장 (steps 는 길어서 최근 4개만)
      const slim = messages.value.map((m, i, a) => (m.role === 'ai' && i < a.length - 8 ? { ...m, steps: undefined } : m))
      sessionStorage.setItem(KEY, JSON.stringify({ sessionId: sessionId.value, messages: slim.slice(-30), context: context.value }))
    } catch { /* 용량 초과 등은 무시 */ }
  }

  const lastAi = computed(() => [...messages.value].reverse().find((m) => m.role === 'ai' && !m.error))

  function setContext(c) {
    const same = JSON.stringify(c) === JSON.stringify(context.value)
    context.value = c
    if (!same) persist()
  }

  async function send(text) {
    const msg = text.trim()
    if (!msg || sending.value) return
    const app = useAppStore()
    messages.value.push({ id: crypto.randomUUID?.() || String(Math.random()), role: 'user', text: msg })
    sending.value = true
    controller = new AbortController()
    try {
      const { label, mode, ...ctx } = context.value   // mode: 커뮤니티에서 온 대화는 basic(빠른 답변)
      const r = await api.chat({ session_id: sessionId.value, message: msg, context: ctx, mode: mode || app.settings.mode, worker_llm: app.settings.workerLlm }, { signal: controller.signal })
      const m = { id: r.meta?.run_id || String(Math.random()), role: 'ai', text: r.reply, data: r, steps: r.steps }
      messages.value.push(m)
      activeRun.value = m
    } catch (e) {
      if (e?.name === 'AbortError') return
      messages.value.push({ id: String(Math.random()), role: 'ai', error: true, retry: msg, text: e.message || '지금은 답을 만들지 못했어요.' })
    } finally {
      sending.value = false
      persist()
    }
  }

  function cancel() {
    controller?.abort()
    sending.value = false
  }

  async function reset() {
    cancel()
    try { await api.resetMemory(sessionId.value) } catch { /* 서버 기억이 없어도 무방 */ }
    sessionId.value = 's-' + Math.random().toString(36).slice(2, 10)
    messages.value = []
    activeRun.value = null
    persist()
  }

  return { sessionId, messages, context, sending, activeRun, lastAi, send, cancel, reset, setContext }
})
