import { CHAT_MODES } from '@duckchive/config'
import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { api } from '../api/client'
import { useAppStore } from './app'

/**
 * 토마 대화 — 한 갈래 대화 + '꼼꼼히 탐색' 토글.
 *  토글 끔  일반 답 (서버 mode=basic): 짧게 바로 답한다.
 *  토글 켬  꼼꼼히 탐색 (서버 mode=pw): 할 일을 나눠 찾아보고 한 번 더 확인한다.
 * 메시지마다 어떤 방식으로 답했는지(deep)를 남겨, 꼼꼼히 탐색한 답에만 시각표·근거·확정·토마가 한 일을 보여 준다.
 */
const KEY = 'duckchive:chat:v3'
const OLD_KEYS = ['duckchive:chat:v2', 'duckchive:chat']
const newSession = () => 's-' + Math.random().toString(36).slice(2, 10)
const newId = () => crypto.randomUUID?.() || String(Math.random())

function load() {
  try {
    const v3 = JSON.parse(sessionStorage.getItem(KEY) || 'null')
    if (v3) return v3
    for (const k of OLD_KEYS) {
      const old = JSON.parse(sessionStorage.getItem(k) || 'null')
      if (!old) continue
      // 예전 탭 두 개(general·deep) 대화는 일반 쪽을 이어 간다
      const t = old.threads?.general || old
      return { deep: false, context: old.context || {}, sessionId: t.sessionId, messages: t.messages || [] }
    }
  } catch { /* 깨진 값은 버린다 */ }
  return null
}

export const useChatStore = defineStore('chat', () => {
  const saved = load()
  const deep = ref(Boolean(saved?.deep))               // '꼼꼼히 탐색' 토글
  const context = ref(saved?.context || {})            // { plan_id, course_id, mission_id, label }
  const sessionId = ref(saved?.sessionId || newSession())
  const messages = ref(saved?.messages || [])
  const activeRun = ref(null)                          // 우측 패널/시트에 보여 줄 실행 기록
  const sending = ref(false)
  let controller = null

  const lastAi = computed(() => [...messages.value].reverse().find((m) => m.role === 'ai' && !m.error))
  const lastDeepRun = computed(() => [...messages.value].reverse().find((m) => m.role === 'ai' && m.deep && m.steps?.length))

  function persist() {
    try {
      // steps 는 길어서 최근 8개 메시지만 남긴다
      const slim = messages.value.map((m, i, a) => (m.role === 'ai' && i < a.length - 8 ? { ...m, steps: undefined } : m)).slice(-30)
      sessionStorage.setItem(KEY, JSON.stringify({ deep: deep.value, context: context.value, sessionId: sessionId.value, messages: slim }))
    } catch { /* 용량 초과 등은 무시 */ }
  }

  /** 토글을 바꾸면 토마가 한마디 알려 준다 (서버에는 보내지 않는 안내 말풍선) */
  function setDeep(v) {
    v = Boolean(v)
    if (v === deep.value) return
    deep.value = v
    messages.value.push({ id: newId(), role: 'ai', notice: true, deep: v, text: CHAT_MODES[v ? 'deep' : 'general'].hello })
    persist()
  }

  function setContext(c) {
    const same = JSON.stringify(c) === JSON.stringify(context.value)
    context.value = c
    if (!same) persist()
  }

  /** 다른 화면에서 토마로 들어올 때 */
  function open({ context: c } = {}) {
    if (c) setContext(c)
  }

  async function send(text) {
    const msg = text.trim()
    if (!msg || sending.value) return
    const app = useAppStore()
    const isDeep = deep.value
    messages.value.push({ id: newId(), role: 'user', text: msg, deep: isDeep })
    sending.value = true
    controller = new AbortController()
    try {
      const { label, ...ctx } = context.value
      const r = await api.chat({ session_id: sessionId.value, message: msg, context: ctx, mode: CHAT_MODES[isDeep ? 'deep' : 'general'].mode, worker_llm: app.settings.workerLlm }, { signal: controller.signal })
      const m = { id: r.meta?.run_id || newId(), role: 'ai', text: r.reply, data: r, steps: r.steps, deep: isDeep, question: msg }
      messages.value.push(m)
      if (isDeep) activeRun.value = m
    } catch (e) {
      if (e?.name === 'AbortError') return
      messages.value.push({ id: newId(), role: 'ai', error: true, retry: msg, text: e.message || '지금은 답을 만들지 못했어요.' })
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
    sessionId.value = newSession()
    messages.value = []
    activeRun.value = null
    persist()
  }

  return { deep, context, sessionId, messages, activeRun, lastAi, lastDeepRun, sending, send, cancel, reset, setContext, setDeep, open }
})
