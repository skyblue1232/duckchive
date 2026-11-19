<script setup>
import { ref } from 'vue'
import { api } from '../api/client'

/**
 * 장소 검색 입력 (카카오 장소 검색). 고르면 { name, address, lat, lng } 를 select 로 돌려준다.
 * 회원 전용 기능이라 게스트에게는 일반 입력칸으로만 동작한다(disabled-search).
 */
const props = defineProps({
  modelValue: { type: String, default: '' },
  placeholder: { type: String, default: '장소 이름 (예: 롤링홀)' },
  searchable: { type: Boolean, default: true },
  label: { type: String, default: '' },
})
const emit = defineEmits(['update:modelValue', 'select'])
const results = ref([])
const open = ref(false)
const busy = ref(false)
const msg = ref('')
const picked = ref(false)

async function search() {
  const q = props.modelValue.trim()
  if (!q || !props.searchable) return
  busy.value = true
  msg.value = ''
  try {
    results.value = (await api.placesSearch(q)).places
    open.value = true
    if (!results.value.length) msg.value = '찾는 장소가 없어요. 이름을 조금 바꿔 보세요.'
  } catch (e) {
    msg.value = e.message
    open.value = true
  } finally {
    busy.value = false
  }
}
function choose(p) {
  emit('update:modelValue', p.name)
  emit('select', p)
  picked.value = true
  open.value = false
}
function onInput(v) {
  emit('update:modelValue', v)
  if (picked.value) {
    picked.value = false
    emit('select', null)        // 이름을 고치면 고른 위치는 풀린다
  }
}
</script>

<template>
  <div class="psearch">
    <span v-if="label" class="dk-field__label">{{ label }}</span>
    <div class="psearch__row">
      <input class="dk-input" :value="modelValue" :placeholder="placeholder" :aria-label="label || placeholder"
        @input="onInput($event.target.value)" @keydown.enter.prevent="search" />
      <PxButton v-if="searchable" type="button" icon="search" icon-only label="장소 찾기" :loading="busy" @click="search" />
    </div>
    <span v-if="picked" class="psearch__ok dk-small"><PxIcon name="check" :size="10" /> 위치 확인됨</span>
    <ul v-if="open" class="psearch__list" role="listbox">
      <li v-for="p in results" :key="p.name + p.lat" role="option" @click="choose(p)">
        <b class="dk-ko">{{ p.name }}</b><span class="dk-small dk-muted dk-ko">{{ p.road_address || p.address }}</span>
      </li>
      <li v-if="msg" class="psearch__msg dk-small dk-muted">{{ msg }}</li>
    </ul>
  </div>
</template>

<style scoped>
.psearch { position: relative; display: grid; gap: 4px; }
.psearch__row { display: flex; gap: 6px; }
.psearch__row .dk-input { min-height: 44px; flex: 1; }
.psearch__ok { color: var(--dk-ink-soft); display: inline-flex; gap: 3px; align-items: center; }
.psearch__list { list-style: none; margin: 0; padding: 0; border: 3px solid var(--dk-line); background: var(--dk-paper); box-shadow: var(--dk-shadow-sm); max-height: 240px; overflow-y: auto; z-index: 5; }
.psearch__list li { display: grid; gap: 1px; padding: 8px 10px; cursor: pointer; }
.psearch__list li + li { border-top: 2px dashed var(--dk-cream-dot); }
.psearch__list li:hover { background: var(--dk-cream); }
.psearch__msg { cursor: default !important; }
</style>
