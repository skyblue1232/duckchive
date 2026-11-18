<script setup>
import { computed } from 'vue'
import { SPRITES, spriteRects, spriteSize } from '../sprites.js'

const props = defineProps({
  name: { type: String, required: true },
  size: { type: [Number, String], default: 24 },   // 긴 변의 px
  color: { type: String, default: '' },
  label: { type: String, default: '' },
  mono: Boolean,   // 컬러 스프라이트도 글자색 한 가지로 (카드 안 부수 정보용)
})
const dims = computed(() => spriteSize(props.name))
const rects = computed(() => spriteRects(props.name))
const isColor = computed(() => !props.mono && !rects.value.some((r) => r.fill === 'currentColor') && !!SPRITES[props.name])
const w = computed(() => {
  const [sw, sh] = dims.value
  const s = Number(props.size)
  return sw >= sh ? s : Math.round((s * sw) / sh)
})
const h = computed(() => {
  const [sw, sh] = dims.value
  const s = Number(props.size)
  return sh >= sw ? s : Math.round((s * sh) / sw)
})
</script>

<template>
  <svg
    class="dk-icon"
    :class="{ 'dk-icon--color': isColor }"
    :viewBox="`0 0 ${dims[0]} ${dims[1]}`"
    :width="w"
    :height="h"
    :style="color ? { color } : undefined"
    :role="label ? 'img' : undefined"
    :aria-label="label || undefined"
    :aria-hidden="label ? undefined : 'true'"
    shape-rendering="crispEdges"
  >
    <rect v-for="(r, i) in rects" :key="i" :x="r.x" :y="r.y" :width="r.w" height="1.02" :fill="mono ? 'currentColor' : r.fill" />
  </svg>
</template>
