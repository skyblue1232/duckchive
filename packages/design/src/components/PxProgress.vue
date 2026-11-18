<script setup>
import { computed } from 'vue'

const props = defineProps({
  value: { type: Number, default: 0 },
  max: { type: Number, default: 1 },
  tone: { type: String, default: 'pink' },   // pink | yellow | green | lavender
  label: { type: String, default: '' },
  showCount: { type: Boolean, default: true },
})
const pct = computed(() => (props.max > 0 ? Math.min(100, Math.round((props.value / props.max) * 100)) : 0))
</script>

<template>
  <div class="dk-progress" :class="`dk-progress--${tone}`">
    <div v-if="label || showCount" class="dk-progress__head">
      <span>{{ label }}</span>
      <span v-if="showCount" class="dk-pixel">{{ value }}/{{ max }}</span>
    </div>
    <div class="dk-progress__track" role="progressbar" :aria-valuenow="value" :aria-valuemax="max" :aria-label="label || '진행률'">
      <div class="dk-progress__bar" :style="{ width: pct + '%' }" />
    </div>
  </div>
</template>
