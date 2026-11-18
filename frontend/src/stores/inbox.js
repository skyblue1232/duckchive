import { usePxToast } from '@duckchive/design'
import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '../api/client'
import { on } from '../lib/realtime'

/** 쪽지·알림 상태. WebSocket 이벤트로 바로 갱신한다(폴링 없음). */
export const useInboxStore = defineStore('inbox', () => {
  const unread = ref(0)
  const threads = ref([])
  const notices = ref([])          // 최근 알림 (세션 동안)
  const typingFrom = ref({})       // peer_id -> 마지막 입력 시각
  const activePeer = ref(null)     // 지금 열어 둔 쪽지방 상대
  const toast = usePxToast()

  async function loadThreads() {
    const r = await api.threads()
    threads.value = r.threads
    unread.value = r.unread
  }

  function upsertThread(peer, msg, bumpUnread) {
    const i = threads.value.findIndex((t) => t.peer.id === peer.id)
    const prev = i >= 0 ? threads.value.splice(i, 1)[0] : { peer: { ...peer, online: true }, unread: 0 }
    threads.value.unshift({ ...prev, last: { id: msg.id, body: msg.body, created_at: msg.created_at, mine: msg.mine },
      unread: bumpUnread ? prev.unread + 1 : prev.unread })
  }

  on('hello', (e) => { unread.value = e.unread })
  on('dm:unread', (e) => { unread.value = e.unread })
  on('dm:new', (e) => {
    const m = e.message
    if (m.mine) {
      const peerId = m.receiver_id
      const t = threads.value.find((x) => x.peer.id === peerId)
      upsertThread(t?.peer || { id: peerId, nickname: '' }, m, false)
      return
    }
    const reading = activePeer.value === e.from.id
    if (!reading) {
      unread.value = e.unread ?? unread.value + 1
      toast.info(`✉ ${e.from.nickname}: ${m.body.slice(0, 28)}`)
    }
    upsertThread(e.from, m, !reading)
    delete typingFrom.value[e.from.id]
  })
  on('dm:typing', (e) => {
    typingFrom.value = { ...typingFrom.value, [e.from]: Date.now() }
    setTimeout(() => {
      if (Date.now() - (typingFrom.value[e.from] || 0) >= 2900) {
        const n = { ...typingFrom.value }
        delete n[e.from]
        typingFrom.value = n
      }
    }, 3000)
  })
  on('presence', (e) => {
    const t = threads.value.find((x) => x.peer.id === e.user_id)
    if (t) t.peer.online = e.online
  })
  on('notify', (e) => {
    notices.value.unshift({ ...e, at: Date.now() })
    notices.value = notices.value.slice(0, 30)
    toast.info(`🔔 ${e.text}`)
  })

  function markThreadRead(peerId) {
    const t = threads.value.find((x) => x.peer.id === peerId)
    if (t && t.unread) {
      unread.value = Math.max(0, unread.value - t.unread)
      t.unread = 0
    }
  }

  function reset() {
    unread.value = 0
    threads.value = []
    notices.value = []
  }

  return { unread, threads, notices, typingFrom, activePeer, loadThreads, markThreadRead, upsertThread, reset }
})
