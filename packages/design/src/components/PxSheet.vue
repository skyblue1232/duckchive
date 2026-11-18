<script setup>
import { onBeforeUnmount, ref, watch } from 'vue'
import PxIcon from './PxIcon.vue'

const props = defineProps({
  modelValue: Boolean,
  title: { type: String, default: '' },
})
const emit = defineEmits(['update:modelValue', 'close'])

const sheet = ref(null)
let startY = 0
let dragging = false

function close() {
  emit('update:modelValue', false)
  emit('close')
}
function onKey(e) {
  if (e.key === 'Escape') close()
}
function dragStart(e) {
  dragging = true
  startY = e.clientY
  e.currentTarget.setPointerCapture?.(e.pointerId)
}
function dragMove(e) {
  if (!dragging || !sheet.value) return
  const dy = Math.max(0, e.clientY - startY)
  sheet.value.style.transform = `translateY(${dy}px)`
  sheet.value.style.animation = 'none'
}
function dragEnd(e) {
  if (!dragging || !sheet.value) return
  dragging = false
  const dy = e.clientY - startY
  sheet.value.style.transform = ''
  if (dy > 110) close()
}

watch(
  () => props.modelValue,
  (open) => {
    document.documentElement.style.overflow = open ? 'hidden' : ''
    if (open) window.addEventListener('keydown', onKey)
    else window.removeEventListener('keydown', onKey)
  },
  { immediate: true },
)
onBeforeUnmount(() => {
  document.documentElement.style.overflow = ''
  window.removeEventListener('keydown', onKey)
})
</script>

<template>
  <Teleport to="body">
    <div v-if="modelValue" class="dk-scrim" @click.self="close">
      <section ref="sheet" class="dk-sheet" role="dialog" aria-modal="true" :aria-label="title || '시트'">
        <div class="dk-sheet__handle" @pointerdown="dragStart" @pointermove="dragMove" @pointerup="dragEnd" @pointercancel="dragEnd">
          <i />
        </div>
        <header class="dk-sheet__head">
          <h2 class="dk-subtitle">{{ title }}</h2>
          <button class="dk-btn dk-btn--ghost dk-btn--icon dk-btn--sm" aria-label="닫기" @click="close">
            <PxIcon name="close" :size="16" />
          </button>
        </header>
        <div class="dk-sheet__body"><slot /></div>
        <footer v-if="$slots.footer" class="dk-sheet__foot"><slot name="footer" /></footer>
      </section>
    </div>
  </Teleport>
</template>
