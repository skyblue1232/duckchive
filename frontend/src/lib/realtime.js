/**
 * WebSocket 클라이언트 (싱글턴).
 * - 로그인 토큰이 바뀌면 다시 연결한다.
 * - 끊기면 1s → 2s → 4s … 최대 15s 간격으로 재연결 (지수 백오프 + 지터).
 * - 백그라운드 탭에서 돌아오거나 온라인이 되면 즉시 재연결.
 * - 글 방 구독(sub)은 재연결 시 자동으로 다시 보낸다.
 */
import { ref } from 'vue'
import { API_BASE } from '../api/client'

const listeners = new Map()   // type -> Set<fn>
const rooms = new Map()       // post_id -> 구독 수
export const connected = ref(false)

let ws = null
let token = ''
let retry = 0
let timer = null
let heartbeat = null
let closedByUs = false

function url() {
  // API_BASE 가 http(s)://… 면 ws(s)://… 로, 상대 경로(/api)면 지금 도메인 기준
  const base = API_BASE.startsWith('http') ? API_BASE.replace(/^http/, 'ws') : `${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}${API_BASE}`
  return `${base}/ws${token ? `?token=${encodeURIComponent(token)}` : ''}`
}

function emit(ev) {
  for (const fn of listeners.get(ev.type) || []) fn(ev)
  for (const fn of listeners.get('*') || []) fn(ev)
}

function send(obj) {
  if (ws?.readyState === WebSocket.OPEN) ws.send(JSON.stringify(obj))
}

function open() {
  clearTimeout(timer)
  if (typeof WebSocket === 'undefined') return
  closedByUs = false
  const sock = new WebSocket(url())
  ws = sock
  sock.onopen = () => {
    retry = 0
    connected.value = true
    for (const id of rooms.keys()) send({ type: 'sub', post_id: id })
    clearInterval(heartbeat)
    heartbeat = setInterval(() => send({ type: 'ping' }), 25000)
  }
  sock.onmessage = (e) => {
    try { emit(JSON.parse(e.data)) } catch { /* 형식 오류 무시 */ }
  }
  sock.onclose = () => {
    if (ws !== sock) return
    connected.value = false
    clearInterval(heartbeat)
    if (closedByUs) return
    const delay = Math.min(15000, 1000 * 2 ** retry++) + Math.random() * 400
    timer = setTimeout(open, delay)
  }
  sock.onerror = () => sock.close()
}

export function connect(nextToken = '') {
  if (ws && token === nextToken && ws.readyState <= 1) return
  token = nextToken
  if (ws) {
    closedByUs = true
    ws.close()
  }
  open()
}

export function disconnect() {
  closedByUs = true
  clearTimeout(timer)
  ws?.close()
  ws = null
}

/** const off = on('dm:new', fn) */
export function on(type, fn) {
  if (!listeners.has(type)) listeners.set(type, new Set())
  listeners.get(type).add(fn)
  return () => listeners.get(type)?.delete(fn)
}

export function subscribePost(id) {
  rooms.set(id, (rooms.get(id) || 0) + 1)
  send({ type: 'sub', post_id: id })
  return () => {
    const n = (rooms.get(id) || 1) - 1
    if (n <= 0) {
      rooms.delete(id)
      send({ type: 'unsub', post_id: id })
    } else rooms.set(id, n)
  }
}

export function typing(to) {
  send({ type: 'typing', to })
}

if (typeof window !== 'undefined') {
  const wake = () => {
    if (!closedByUs && (!ws || ws.readyState === WebSocket.CLOSED)) {
      retry = 0
      open()
    }
  }
  window.addEventListener('online', wake)
  document.addEventListener('visibilitychange', () => document.visibilityState === 'visible' && wake())
}
