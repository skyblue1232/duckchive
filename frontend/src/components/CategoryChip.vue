<script setup>
import { categoryOf, subOf } from '@duckchive/config'
import { computed } from 'vue'

/** '투어 · 생카 투어' 처럼 대분류·소분류를 한 칩으로. 챌린지는 기간(예: 12개월)을 덧붙인다. */
const props = defineProps({ course: { type: Object, required: true }, small: { type: Boolean, default: true }, tone: { type: String, default: 'white' } })
const cat = computed(() => categoryOf(props.course.category))
const sub = computed(() => subOf(props.course.category, props.course.subcategory))
const extra = computed(() => (props.course.category === 'challenge' && props.course.duration_label && props.course.duration_label !== sub.value.label ? props.course.duration_label : ''))
</script>

<template>
  <PxChip :small="small" :tone="tone" class="cat-chip">
    <PxIcon :name="sub.icon || cat.icon" :size="small ? 11 : 13" />
    <b class="cat-chip__top">{{ cat.label }}</b><span aria-hidden="true">·</span>{{ course.subcategory_label || sub.label }}<template v-if="extra">&nbsp;{{ extra }}</template>
  </PxChip>
</template>

<style scoped>
.cat-chip { gap: 4px; }
.cat-chip__top { font-weight: 700; }
</style>
