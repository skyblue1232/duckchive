<script setup>
/** 성지·촬영지 요약 박스: 필름 스트립 + 작품 · 장면 · 장소 · 팁 */
defineProps({ payload: { type: Object, required: true }, compact: Boolean })
</script>

<template>
  <div class="plbox" :class="{ 'plbox--compact': compact }">
    <div class="plbox__film" aria-hidden="true" />
    <div class="plbox__body">
      <div class="plbox__head">
        <PxChip small tone="ink"><PxIcon name="film" :size="11" />{{ payload.work_type_label }}</PxChip>
        <span class="plbox__work dk-pixel">{{ payload.work }}</span>
      </div>
      <p v-if="payload.scene" class="plbox__scene dk-ko">“{{ payload.scene }}”</p>
      <div class="plbox__place dk-small">
        <PxIcon name="pin" :size="12" />
        <b class="dk-ko">{{ payload.place_name }}</b>
        <span v-if="payload.address && !compact" class="dk-muted">· {{ payload.address }}</span>
      </div>
      <div v-if="payload.tip && !compact" class="plbox__tip dk-small dk-ko"><PxIcon name="sparkle" :size="11" /> {{ payload.tip }}</div>
    </div>
    <div class="plbox__film" aria-hidden="true" />
  </div>
</template>

<style scoped>
.plbox { display: grid; grid-template-columns: 12px 1fr 12px; background: var(--dk-pink); border: 3px solid var(--dk-line); }
.plbox__film { background: var(--dk-ink-fixed, #2a2340) repeating-linear-gradient(transparent 0 5px, var(--dk-paper) 5px 9px, transparent 9px 14px) center / 6px 100% no-repeat; }
.plbox__body { padding: 10px 12px; min-width: 0; }
.plbox__head { display: flex; gap: 8px; align-items: center; min-width: 0; }
.plbox__work { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.plbox__scene { margin: 6px 0; font-style: italic; font-size: 14px; }
.plbox--compact .plbox__scene { font-size: 13px; margin: 4px 0; }
.plbox__place { display: flex; flex-wrap: wrap; align-items: center; gap: 4px; }
.plbox__tip { margin-top: 6px; background: var(--dk-paper); border: 2px dashed var(--dk-line); padding: 4px 8px; }
</style>
