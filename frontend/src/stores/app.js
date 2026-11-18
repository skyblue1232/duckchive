import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '../api/client'

export const useAppStore = defineStore('app', () => {
  const meta = ref(null)
  const online = ref(true)
  // AI 동작 설정: basic(단일 흐름) | pw(Planner·Worker + 로깅 Agent 검증), Worker LLM 판단 on/off
  const settings = ref({ mode: 'pw', workerLlm: true })
  try {
    Object.assign(settings.value, JSON.parse(localStorage.getItem('duckchive:ai') || '{}'))
  } catch { /* 기본값 */ }

  async function loadMeta() {
    try {
      meta.value = await api.meta()
      online.value = true
    } catch {
      online.value = false
    }
  }
  function saveSettings() {
    try { localStorage.setItem('duckchive:ai', JSON.stringify(settings.value)) } catch { /* noop */ }
  }
  return { meta, online, settings, loadMeta, saveSettings }
})
