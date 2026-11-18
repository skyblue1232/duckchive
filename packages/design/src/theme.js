import { ref } from 'vue'

const KEY = 'duckchive:theme'
/** 'auto' | 'light' | 'dark' */
export const theme = ref('auto')

export function setTheme(mode) {
  theme.value = mode
  const root = document.documentElement
  if (mode === 'auto') root.removeAttribute('data-theme')
  else root.setAttribute('data-theme', mode)
  const dark = mode === 'dark' || (mode === 'auto' && matchMedia('(prefers-color-scheme: dark)').matches)
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content', dark ? '#1c1730' : '#fff4e5')
  try { localStorage.setItem(KEY, mode) } catch { /* 저장 불가 환경 */ }
}

export function initTheme() {
  let m = 'auto'
  try { m = localStorage.getItem(KEY) || 'auto' } catch { /* noop */ }
  setTheme(m)
}
