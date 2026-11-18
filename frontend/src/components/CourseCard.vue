<script setup>
import { CATEGORIES } from '@duckchive/config'
import { computed } from 'vue'

const props = defineProps({ course: { type: Object, required: true }, compact: Boolean })
const emit = defineEmits(['open'])
const cat = computed(() => CATEGORIES.find((c) => c.id === props.course.category) || CATEGORIES[0])
const minutes = computed(() => props.course.missions.reduce((s, m) => s + (m.dwell_min || 0), 0))
</script>

<template>
  <PxCard press :tone="cat.tone" class="course-card" :style="compact ? { width: '260px' } : undefined" @click="emit('open', course)">
    <div class="meta-row">
      <PxChip small tone="white"><PxIcon :name="cat.icon" :size="12" />{{ course.category_label }}</PxChip>
      <span v-if="course.sample" class="sample-tag">예시</span>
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
      <span><PxIcon name="heart" :size="12" /> {{ course.reactions.want }}</span>
      <span><PxIcon name="check" :size="11" /> {{ course.reactions.helpful }}</span>
    </div>
  </PxCard>
</template>
