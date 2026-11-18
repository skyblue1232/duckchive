<script setup>
import { computed } from 'vue'

/** 챌린지 요약 박스: 목표 · 장소 · 난이도 · 기간 · 규칙 · 참여/완료 진행률 */
const props = defineProps({
  payload: { type: Object, required: true },
  counts: { type: Object, required: true },
  status: { type: String, default: null },   // joined | done | null
  compact: Boolean,
})
const level = computed(() => ['', '쉬움', '보통', '어려움'][props.payload.difficulty || 1])
</script>

<template>
  <div class="chbox" :class="{ 'chbox--compact': compact }">
    <div class="chbox__top">
      <span class="chbox__ribbon dk-pixel"><PxIcon name="mountain" :size="12" />CHALLENGE</span>
      <span class="chbox__dur dk-pixel" :class="`chbox__dur--${payload.duration || 'day'}`"><PxIcon name="clock" :size="11" />{{ payload.duration_label || payload.duration_kind_label || '당일' }}</span>
    </div>
    <div class="chbox__goal dk-pixel">{{ payload.goal }}</div>
    <div class="chbox__meta dk-small">
      <span v-if="payload.place"><PxIcon name="pin" :size="11" /> {{ payload.place }}</span>
      <span class="chbox__stars" :aria-label="`난이도 ${level}`">
        <PxIcon v-for="i in 3" :key="i" name="star" :size="11" :style="{ opacity: i <= payload.difficulty ? 1 : 0.25 }" />
        {{ level }}
      </span>
      <span v-if="payload.period"><PxIcon name="calendar" :size="11" /> {{ payload.period }}</span>
    </div>
    <ul v-if="!compact && payload.rules?.length" class="chbox__rules dk-ko">
      <li v-for="r in payload.rules" :key="r"><PxIcon name="check" :size="10" />{{ r }}</li>
    </ul>
    <div class="chbox__progress">
      <PxProgress :value="counts.done" :max="Math.max(counts.joins, 1)" tone="green" :show-count="false" />
      <span class="dk-small dk-pixel">참여 {{ counts.joins }} · 완료 {{ counts.done }}</span>
    </div>
    <div v-if="!compact && payload.reward" class="dk-small dk-ko chbox__reward"><PxIcon name="crown" :size="11" /> 완료하면 「{{ payload.reward }}」</div>
    <PxStamp v-if="status === 'done'" class="chbox__stamp" text="완료!" icon="check" />
    <span v-else-if="status === 'joined'" class="chbox__joined dk-small dk-pixel">도전 중</span>
  </div>
</template>

<style scoped>
.chbox { position: relative; background: var(--dk-mint); border: 3px solid var(--dk-line); padding: 12px; overflow: hidden; }
.chbox__top { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; padding-right: 64px; }
.chbox__dur { display: inline-flex; gap: 3px; align-items: center; font-size: 11px; padding: 1px 6px; border: 2px solid var(--dk-line); background: var(--dk-paper); }
.chbox__dur--month, .chbox__dur--week { background: var(--dk-yellow); }
.chbox__dur--long { background: var(--dk-lavender); }
.chbox__ribbon { display: inline-flex; gap: 4px; align-items: center; font-size: 10.5px; letter-spacing: .08em; background: var(--dk-ink); color: var(--dk-paper); padding: 2px 6px; }
.chbox__goal { font-size: 18px; line-height: 1.3; margin: 8px 0 6px; padding-right: 70px; }
.chbox--compact .chbox__goal { font-size: 15px; }
.chbox__meta { display: flex; flex-wrap: wrap; gap: 4px 12px; color: var(--dk-ink-soft); }
.chbox__meta > span { display: inline-flex; align-items: center; gap: 3px; }
.chbox__rules { list-style: none; margin: 10px 0 0; padding: 8px 10px; background: var(--dk-paper); border: 2px dashed var(--dk-line); font-size: 13px; display: grid; gap: 4px; }
.chbox__rules li { display: flex; gap: 6px; align-items: center; }
.chbox__progress { display: grid; grid-template-columns: 1fr auto; gap: 10px; align-items: center; margin-top: 10px; }
.chbox__reward { margin-top: 8px; }
.chbox__stamp { position: absolute; right: 10px; top: 12px; transform: rotate(8deg); }
.chbox__joined { position: absolute; right: 10px; top: 12px; background: var(--dk-yellow); border: 2px solid var(--dk-line); padding: 2px 6px; }
</style>
