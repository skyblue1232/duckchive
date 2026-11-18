<script setup>
import { CATEGORIES } from '@duckchive/config'
import { computed } from 'vue'

/** 게시글 안의 '짧은 코스 박스'. 장소 흐름(A → B → C)과 미션 수·소요 시간만 보여 준다. */
const props = defineProps({
  course: { type: Object, required: true },
  compact: Boolean,
  savable: { type: Boolean, default: true },
  busy: Boolean,
})
const emit = defineEmits(['open', 'toggle-save'])
const cat = computed(() => CATEGORIES.find((c) => c.id === props.course.category) || CATEGORIES[0])
const hours = computed(() => Math.round((props.course.total_min / 60) * 10) / 10)
</script>

<template>
  <div class="cbox" :class="[`dk-tone-${cat.tone}`, { 'cbox--compact': compact }]" @click.stop="emit('open', course)">
    <div class="cbox__head">
      <PxChip small tone="white"><PxIcon :name="cat.icon" :size="11" />{{ course.category_label }}</PxChip>
      <span class="dk-small dk-pixel cbox__meta">미션 {{ course.mission_count }} · 약 {{ hours }}h</span>
    </div>
    <div class="cbox__title dk-ko">{{ course.title }}</div>
    <ol v-if="course.places.length" class="cbox__route" aria-label="장소 순서">
      <li v-for="(p, i) in course.places.slice(0, compact ? 3 : 4)" :key="p"><span class="cbox__no">{{ i + 1 }}</span>{{ p }}</li>
      <li v-if="course.place_count > (compact ? 3 : 4)" class="dk-muted">+{{ course.place_count - (compact ? 3 : 4) }}</li>
    </ol>
    <div v-if="!compact" class="cbox__foot">
      <span class="dk-small dk-muted dk-ko">by {{ course.creator }}<template v-if="course.sample"> · 예시</template></span>
      <PxButton v-if="savable" size="sm" :tone="course.saved ? 'ink' : 'white'" :loading="busy" :icon="course.saved ? 'check' : 'bookmark'"
        @click.stop="emit('toggle-save', course)">{{ course.saved ? '담음' : '코스 담기' }}</PxButton>
    </div>
  </div>
</template>

<style scoped>
.cbox { background: var(--tone, var(--dk-paper)); border: 3px solid var(--dk-line); padding: 10px 12px; cursor: pointer; position: relative; }
.cbox::before { content: ''; position: absolute; left: -3px; top: 10px; bottom: 10px; width: 6px; background: repeating-linear-gradient(var(--dk-line) 0 4px, transparent 4px 8px); }
.cbox__head { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.cbox__meta { white-space: nowrap; }
.cbox__title { font-weight: 700; margin: 6px 0 6px; line-height: 1.35; }
.cbox--compact .cbox__title { font-size: 14px; display: -webkit-box; -webkit-line-clamp: 1; line-clamp: 1; -webkit-box-orient: vertical; overflow: hidden; }
.cbox__route { list-style: none; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: 4px 2px; font-size: 12.5px; }
.cbox__route li { display: inline-flex; align-items: center; gap: 4px; }
.cbox__route li + li::before { content: '→'; margin: 0 4px 0 2px; color: var(--dk-ink-soft); }
.cbox__no { display: inline-grid; place-items: center; width: 16px; height: 16px; background: var(--dk-ink); color: var(--dk-paper); font-size: 10px; font-family: var(--dk-font-pixel); }
.cbox__foot { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-top: 10px; }
</style>
