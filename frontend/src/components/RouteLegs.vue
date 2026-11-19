<script setup>
/**
 * 이동 구간 목록 (코스 상세 '이동 경로', 토마 답변 공용).
 * 구간마다 도보/대중교통 칩 · 시간 · 노선 흐름 · 카카오맵 길찾기 링크. 예상값이면 '예상' 표시.
 */
defineProps({
  legs: { type: Array, required: true },
  points: { type: Array, default: () => [] },   // 있으면 장소 이름 줄을 사이사이에 보여 준다
  compact: Boolean,
})
const ICON = { walk: 'walk', transit: 'bus', same: 'pin', long: 'train' }
const STEP_ICON = { WALK: 'walk', BUS: 'bus', SUBWAY: 'train', TRAIN: 'train', EXPRESSBUS: 'bus' }
const won = (n) => (n ? `${Number(n).toLocaleString()}원` : '')
/** 카카오맵 길찾기 링크 (실시간 경로·지도는 카카오맵에서) */
function mapLink(lg, points) {
  const a = points.find((p) => p.id === lg.from_id) || {}
  const b = points.find((p) => p.id === lg.to_id) || {}
  if (a.lat == null || b.lat == null) return null
  return `https://map.kakao.com/link/from/${encodeURIComponent(lg.from)},${a.lat},${a.lng}/to/${encodeURIComponent(lg.to)},${b.lat},${b.lng}`
}
</script>

<template>
  <ol class="rlegs" :class="{ 'rlegs--compact': compact }">
    <template v-for="(lg, i) in legs" :key="i">
      <li v-if="points.length && i === 0" class="rlegs__pt dk-ko"><span class="rlegs__no">{{ points[0].id === 'origin' ? '출' : 1 }}</span>{{ lg.from }}</li>
      <li class="rlegs__leg" :class="`rlegs__leg--${lg.mode}`">
        <span class="rlegs__icon" aria-hidden="true"><PxIcon :name="ICON[lg.mode] || 'route'" :size="12" /></span>
        <div class="rlegs__body">
          <div class="rlegs__head dk-small">
            <b v-if="lg.mode === 'walk'">도보 {{ lg.minutes ?? '?' }}분</b>
            <b v-else-if="lg.mode === 'transit'">대중교통 {{ lg.minutes ?? '?' }}분</b>
            <b v-else-if="lg.mode === 'same'">같은 장소</b>
            <b v-else>장거리 이동</b>
            <span v-if="lg.mode === 'walk' && lg.distance_m" class="dk-muted">{{ lg.distance_m.toLocaleString() }}m</span>
            <span v-if="lg.transfers" class="dk-muted">환승 {{ lg.transfers }}번</span>
            <span v-if="lg.fare" class="dk-muted">{{ won(lg.fare) }}</span>
            <PxChip v-if="lg.estimated" small tone="white">예상</PxChip>
            <a v-if="!compact && points.length && mapLink(lg, points)" class="rlegs__map" :href="mapLink(lg, points)" target="_blank" rel="noopener">카카오맵 ›</a>
          </div>
          <div v-if="lg.mode === 'transit' && lg.steps?.some((s) => s.mode !== 'WALK' && s.mode !== 'TRANSIT')" class="rlegs__steps dk-small">
            <template v-for="(st, k) in lg.steps.filter((s) => s.mode !== 'TRANSIT')" :key="k">
              <span class="rlegs__step" :class="{ 'rlegs__step--walk': st.mode === 'WALK' }"><PxIcon :name="STEP_ICON[st.mode] || 'route'" :size="10" />{{ st.label }} {{ st.minutes }}분</span>
            </template>
          </div>
          <div v-if="lg.note" class="dk-small dk-muted dk-ko">{{ lg.note }}</div>
        </div>
      </li>
      <li v-if="points.length" class="rlegs__pt dk-ko"><span class="rlegs__no">{{ points[0].id === 'origin' ? i + 1 : i + 2 }}</span>{{ lg.to }}</li>
    </template>
  </ol>
</template>

<style scoped>
.rlegs { list-style: none; margin: 0; padding: 0; display: grid; gap: 6px; }
.rlegs__pt { display: flex; align-items: center; gap: 8px; font-weight: 700; font-size: 14px; }
.rlegs__no { width: 22px; height: 22px; display: grid; place-items: center; flex: none; background: var(--dk-ink); color: var(--dk-paper); font-family: var(--dk-font-pixel); font-size: 11px; }
.rlegs__leg { display: flex; gap: 10px; margin-left: 10px; padding: 6px 0 6px 18px; border-left: 3px dashed var(--dk-cream-dot); }
.rlegs--compact .rlegs__leg { margin-left: 0; padding-left: 0; border-left: 0; }
.rlegs__icon { width: 24px; height: 24px; display: grid; place-items: center; flex: none; border: 2px solid var(--dk-line); background: var(--dk-paper); }
.rlegs__leg--transit .rlegs__icon { background: var(--dk-mint); }
.rlegs__body { min-width: 0; flex: 1; display: grid; gap: 4px; }
.rlegs__head { display: flex; flex-wrap: wrap; gap: 4px 8px; align-items: center; }
.rlegs__map { margin-left: auto; color: var(--dk-ink-soft); font-family: var(--dk-font-pixel); text-decoration: none; }
.rlegs__steps { display: flex; flex-wrap: wrap; gap: 4px; }
.rlegs__step { display: inline-flex; gap: 3px; align-items: center; padding: 1px 6px; border: 2px solid var(--dk-line); background: var(--dk-cream); }
.rlegs__step--walk { border-style: dashed; background: transparent; color: var(--dk-ink-soft); }
</style>
