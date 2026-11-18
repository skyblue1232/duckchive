import { reactive } from 'vue'

/** 토스트·확인 대화상자 전역 상태. <PxHost /> 가 렌더링한다. */
export const feedback = reactive({
  toasts: [],
  confirm: null,
})

let seq = 0

export function usePxToast() {
  function show(message, tone = 'info', ms = 2600) {
    const id = ++seq
    feedback.toasts.push({ id, message, tone })
    setTimeout(() => {
      const i = feedback.toasts.findIndex((t) => t.id === id)
      if (i >= 0) feedback.toasts.splice(i, 1)
    }, ms)
  }
  return {
    show,
    ok: (m) => show(m, 'ok'),
    err: (m) => show(m, 'err', 4200),
    info: (m) => show(m, 'info'),
  }
}

/** const ok = await usePxConfirm()({ title, message, okText, danger }) */
export function usePxConfirm() {
  return (opts) =>
    new Promise((resolve) => {
      feedback.confirm = { ...opts, resolve: (v) => { feedback.confirm = null; resolve(v) } }
    })
}
