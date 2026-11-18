import { computed, ref } from 'vue'

const KEY = 'duckchive:theme'
/** 'auto' | 'light' | 'dark' */
export const theme = ref('auto')
const systemDark = ref(typeof matchMedia === 'function' && matchMedia('(prefers-color-scheme: dark)').matches)

/** 지금 실제로 보이는 모드 (auto 면 시스템 설정을 따른다) */
export const isDark = computed(() => theme.value === 'dark' || (theme.value === 'auto' && systemDark.value))

function apply() {
  const root = document.documentElement
  if (theme.value === 'auto') root.removeAttribute('data-theme')
  else root.setAttribute('data-theme', theme.value)
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content', isDark.value ? '#1c1730' : '#fff4e5')
}

export function setTheme(mode) {
  theme.value = mode
  apply()
  try { localStorage.setItem(KEY, mode) } catch { /* 저장 불가 환경 */ }
}

/** 라이트 ↔ 다크 즉시 전환 (자동이었다면 현재 보이는 모드의 반대로) */
export function toggleTheme() {
  setTheme(isDark.value ? 'light' : 'dark')
}

export function initTheme() {
  let m = 'auto'
  try { m = localStorage.getItem(KEY) || 'auto' } catch { /* noop */ }
  if (!['auto', 'light', 'dark'].includes(m)) m = 'auto'
  theme.value = m
  if (typeof matchMedia === 'function') {
    matchMedia('(prefers-color-scheme: dark)').addEventListener?.('change', (e) => { systemDark.value = e.matches; apply() })
  }
  apply()
}
