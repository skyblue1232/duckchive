<script setup>
import { computed } from 'vue'

/**
 * 닉네임으로 만드는 5×5 대칭 픽셀 아바타(identicon). 같은 이름은 항상 같은 모양·색.
 * anonymous 면 회색 물음표 블록.
 */
const props = defineProps({
  name: { type: String, default: '' },
  size: { type: Number, default: 36 },
  anonymous: Boolean,
  online: { type: Boolean, default: undefined },
})
const TONES = ['#ffb3cf', '#ffe27a', '#9fe3c0', '#c9bcff', '#ff9e8a', '#a8d8ff']

function hash(s) {
  let h = 2166136261
  for (const ch of s) h = Math.imul(h ^ ch.codePointAt(0), 16777619)
  return h >>> 0
}
const cells = computed(() => {
  if (props.anonymous || !props.name) return []
  const h = hash(props.name)
  const out = []
  for (let y = 0; y < 5; y++) for (let x = 0; x < 3; x++) {
    if ((h >> (y * 3 + x)) & 1) {
      out.push([x, y])
      if (x < 2) out.push([4 - x, y])
    }
  }
  return out
})
const bg = computed(() => (props.anonymous ? 'var(--dk-cream-dot)' : TONES[hash(props.name) % TONES.length]))
</script>

<template>
  <span class="dk-avatar" :style="{ width: size + 'px', height: size + 'px', background: bg }" :title="anonymous ? '익명' : name" aria-hidden="true">
    <svg v-if="!anonymous && name" viewBox="-1 -1 7 7" shape-rendering="crispEdges" width="100%" height="100%">
      <rect v-for="([x, y], i) in cells" :key="i" :x="x" :y="y" width="1" height="1" fill="var(--dk-ink-fixed, #2a2340)" />
    </svg>
    <span v-else class="dk-avatar__q dk-pixel">?</span>
    <i v-if="online !== undefined" class="dk-avatar__dot" :class="{ on: online }" />
  </span>
</template>
