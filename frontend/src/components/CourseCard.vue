<script setup>
import { categoryOf } from '@duckchive/config'
import { computed } from 'vue'
import CategoryChip from './CategoryChip.vue'

const props = defineProps({ course: { type: Object, required: true }, compact: Boolean })
const emit = defineEmits(['open'])
const cat = computed(() => categoryOf(props.course.category))
const minutes = computed(() => props.course.missions.reduce((s, m) => s + (m.dwell_min || 0), 0))
</script>

<template>
  <PxCard press tone="white" class="course-card" :style="compact ? { width: '260px' } : undefined" @click="emit('open', course)">
    <div class="meta-row">
      <CategoryChip :course="course" :tone="cat.tone" />
    </div>
    <h3 class="course-card__title">{{ course.title }}</h3>
    <p v-if="!compact" class="dk-muted dk-ko dk-small" style="margin: 0 0 8px">{{ course.summary }}</p>
    <div class="meta-row dk-small">
      <span>미션 {{ course.missions.length }}개</span>
      <span aria-hidden="true">·</span>
      <span>약 {{ Math.round(minutes / 60 * 10) / 10 }}시간</span>
      <span aria-hidden="true">·</span>
      <span class="dk-ko">by {{ course.creator.name }}</span>
    </div>
    <div class="meta-row dk-small" style="margin-top: 8px">
      <span class="cc-stat"><PxIcon name="heart" mono :size="12" /> {{ course.reactions.want }}</span>
      <span class="cc-stat"><PxIcon name="check" :size="11" /> {{ course.reactions.helpful }}</span>
    </div>
  </PxCard>
</template>

<style scoped>
.cc-stat { display: inline-flex; gap: 3px; align-items: center; color: var(--dk-ink-soft); }
</style>
