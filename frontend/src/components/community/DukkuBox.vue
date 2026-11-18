<script setup>
/** 덕꾸 요약 박스: 최애 조합 만들어 먹기 · 손민수 · 굿즈 꾸미기 — 무엇을(target), 어디서 봤는지(source), 재료/아이템 목록 */
defineProps({ payload: { type: Object, required: true }, compact: Boolean })
const ICON = { combo: 'apple', sonminsu: 'heart', deco: 'sparkle' }
</script>

<template>
  <div class="dkbox" :class="{ 'dkbox--compact': compact }">
    <div class="dkbox__head">
      <span class="dkbox__kind dk-pixel"><PxIcon :name="ICON[payload.kind] || 'heart'" :size="12" />{{ payload.kind_label }}</span>
      <span v-if="payload.source" class="dk-small dk-muted dkbox__src">출처 · {{ payload.source }}</span>
    </div>
    <div class="dkbox__target dk-pixel">{{ payload.target }}</div>
    <ul v-if="payload.items?.length" class="dkbox__items dk-small" :aria-label="payload.kind === 'combo' ? '재료' : '아이템'">
      <li v-for="(it, i) in compact ? payload.items.slice(0, 4) : payload.items" :key="i">{{ it }}</li>
      <li v-if="compact && payload.items.length > 4" class="dk-muted">+{{ payload.items.length - 4 }}</li>
    </ul>
    <div v-if="payload.tip && !compact" class="dkbox__tip dk-small dk-ko"><PxIcon name="sparkle" :size="11" /> {{ payload.tip }}</div>
  </div>
</template>

<style scoped>
.dkbox { background: var(--dk-coral); border: 3px solid var(--dk-line); padding: 12px; background-image: radial-gradient(var(--dk-paper) 1px, transparent 1.5px); background-size: 10px 10px; }
.dkbox__head { display: flex; gap: 8px; align-items: center; justify-content: space-between; flex-wrap: wrap; }
.dkbox__kind { display: inline-flex; gap: 4px; align-items: center; font-size: 11px; background: var(--dk-ink); color: var(--dk-paper); padding: 2px 7px; }
.dkbox__src { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 60%; }
.dkbox__target { font-size: 18px; margin: 8px 0 8px; line-height: 1.3; }
.dkbox--compact .dkbox__target { font-size: 15px; margin: 6px 0; }
.dkbox__items { list-style: none; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: 6px; }
.dkbox__items li { background: var(--dk-paper); border: 2px solid var(--dk-line); padding: 1px 8px; }
.dkbox__tip { margin-top: 8px; background: var(--dk-paper); border: 2px dashed var(--dk-line); padding: 4px 8px; }
</style>
