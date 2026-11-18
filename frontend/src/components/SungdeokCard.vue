<script setup>
import { fmtDate } from '../lib/format'

/** 성덕 카드: 원본 미션 x/y 와 내가 정한 오늘의 미션 x/y 를 따로 보여 준다. */
defineProps({
  title: { type: String, required: true },
  progress: { type: Object, required: true },
  date: { type: String, default: '' },
  sample: Boolean,
  creator: { type: String, default: '' },
})
</script>

<template>
  <PxCard tone="pink" class="sd-card">
    <div class="dk-label" style="text-align: center">★ SUNGDEOK CARD ★</div>
    <div class="sd-card__frame">
      <PxMascot :size="96" :mood="progress.origin_complete || progress.personal_complete ? 'wink' : 'idle'" />
    </div>
    <div class="sd-card__status">
      <PxStamp v-if="progress.origin_complete" text="원본 완주" />
      <PxStamp v-else-if="progress.personal_complete" text="오늘의 미션 완주" icon="check" />
      <span v-else class="dk-pixel dk-muted">도전 중</span>
    </div>
    <h3 class="dk-subtitle dk-ko" style="text-align: center; margin: 6px 0 2px">{{ title }}</h3>
    <div class="sd-card__rows">
      <div><span class="dk-muted">원본 미션</span><b class="dk-pixel">{{ progress.origin_done }}/{{ progress.origin_total }}</b></div>
      <div><span class="dk-muted">내가 정한 오늘의 미션</span><b class="dk-pixel">{{ progress.personal_done }}/{{ progress.personal_total }}</b></div>
    </div>
    <div class="dk-label" style="text-align: center; margin-top: 8px">
      {{ fmtDate(date, true) }}<template v-if="sample"> · 예시</template><template v-if="creator"> · 원작 {{ creator }}</template>
    </div>
  </PxCard>
</template>

<style scoped>
.sd-card__frame { margin: 10px auto; width: 100%; background: var(--dk-paper); border: 3px solid var(--dk-line); display: grid; place-items: center; padding: 14px 0; }
.sd-card__status { display: flex; justify-content: center; min-height: 34px; align-items: center; }
.sd-card__rows { display: grid; gap: 4px; margin-top: 8px; font-size: 13.5px; }
.sd-card__rows > div { display: flex; justify-content: space-between; gap: 8px; border-bottom: 2px dashed var(--dk-line); padding-bottom: 3px; }
</style>
