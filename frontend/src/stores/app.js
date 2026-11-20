import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api } from '../api/client'

export const useAppStore = defineStore('app', () => {
  const meta = ref(null)
  const online = ref(true)
  // 답변 방식은 대화 탭(일반 채팅=basic / 깊게 탐색하기=pw)이 정한다. 여기에는 개발자용 Worker LLM 판단 on/off 만.
  const settings = ref({ workerLlm: true })
  try {
    const { workerLlm } = JSON.parse(localStorage.getItem('duckchive:ai') || '{}')
    if (typeof workerLlm === 'boolean') settings.value.workerLlm = workerLlm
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
