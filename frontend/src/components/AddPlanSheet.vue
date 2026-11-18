<script setup>
import { APP, MISSION_KINDS } from '@duckchive/config'
import { usePxToast } from '@duckchive/design'
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api/client'
import { nextSaturday } from '../lib/format'
import { useLibraryStore } from '../stores/library'

/** '내 일정으로 담기': 원본과 내 실행 기록을 분리해 복사한다 (다른 팬의 사진·체크는 가져오지 않는다). */
const props = defineProps({ modelValue: Boolean, course: { type: Object, default: null } })
const emit = defineEmits(['update:modelValue'])
const router = useRouter()
const toast = usePxToast()
const lib = useLibraryStore()

const date = ref(nextSaturday())
const start = ref('12:00')
const entry = ref('17:30')
const margin = ref(APP.defaultMarginMin)
const selected = ref([])
const pinned = ref('')
const busy = ref(false)
const error = ref('')

const hasShow = computed(() => !!props.course?.performance_id)
watch(
  () => [props.modelValue, props.course?.id],
  () => {
    if (!props.course) return
    selected.value = props.course.missions.map((m) => m.id)
    pinned.value = ''
    error.value = ''
    if (!hasShow.value) { start.value = '10:00'; entry.value = '' }
  },
  { immediate: true },
)
watch(selected, (s) => { if (pinned.value && !s.includes(pinned.value)) pinned.value = '' })

async function submit() {
  error.value = ''
  if (!date.value) return (error.value = '방문일을 골라 주세요.')
  if (!selected.value.length) return (error.value = '미션을 하나 이상 골라 주세요.')
  busy.value = true
  try {
    const body = {
      course_id: props.course.id, visit_date: date.value, start_time: start.value || null,
      selected_ids: selected.value, pinned_id: pinned.value || null, margin_min: Number(margin.value) || 0,
    }
    if (hasShow.value && entry.value) {
      body.concert = { performance_id: props.course.performance_id, name: props.course.title, entry_time: entry.value }
      body.end_time = entry.value   // 끝내야 할 시각 = 공연 입장
    } else if (entry.value) body.end_time = entry.value
    const r = await api.createPlan(body)
    lib.upsertPlan(r.plan)
    emit('update:modelValue', false)
    toast.ok(r.conflicts.length ? `담았어요. 같은 날 겹치는 일정이 ${r.conflicts.length}개 있어요.` : '내 일정에 담았어요!')
    router.push(`/plans/${r.plan.id}`)
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <PxSheet :model-value="modelValue" title="내 일정으로 담기" @update:model-value="emit('update:modelValue', $event)">
    <div v-if="course" class="dk-stack">
      <p class="dk-muted dk-ko dk-small" style="margin: 0">
        원본 코스는 그대로 두고, 내 방문일과 미션 선택을 담아요. 다른 팬의 사진·완료 체크는 가져오지 않아요.
      </p>
      <PxField v-model="date" label="방문일" type="date" />
      <div class="dk-row">
        <PxField v-model="start" class="dk-grow" label="출발 가능 시각" type="time" />
        <PxField v-model="entry" class="dk-grow" :label="hasShow ? '공연 입장 마감' : '끝내야 할 시각'" type="time" />
      </div>
      <PxField v-model="margin" label="내 여유 시간(분)" type="number" inputmode="numeric" hint="입장 마감에서 이 시간만큼 앞서 끝내도록 계산해요." />

      <div class="dk-field">
        <span class="dk-field__label">할 미션 고르기</span>
        <div class="dk-rows">
          <label v-for="m in course.missions" :key="m.id" class="dk-row-item" style="cursor: pointer">
            <input v-model="selected" type="checkbox" :value="m.id" style="width: 20px; height: 20px; accent-color: #ff5b4a" />
            <PxIcon :name="MISSION_KINDS[m.kind]?.icon || 'pin'" :size="18" />
            <div class="dk-grow"><div class="dk-row-item__title dk-ko">{{ m.title }}</div><div class="dk-row-item__sub">{{ m.dwell_min }}분 머무르기</div></div>
          </label>
        </div>
      </div>

      <div class="dk-field">
        <span class="dk-field__label">꼭 하고 싶은 미션 하나 <span class="dk-muted">(일정이 짧아져도 지켜요)</span></span>
        <div class="pill-scroll" style="margin: 0; padding: 2px 0 6px; flex-wrap: wrap; overflow: visible">
          <PxChip v-for="m in course.missions.filter((x) => selected.includes(x.id))" :key="m.id" clickable :active="pinned === m.id" tone="yellow" @click="pinned = pinned === m.id ? '' : m.id">
            <PxIcon v-if="pinned === m.id" name="flag" :size="12" />{{ m.title.split('·').pop().trim() }}
          </PxChip>
        </div>
      </div>
      <div v-if="error" class="dk-banner dk-banner--danger" role="alert"><PxIcon name="warn" :size="14" />{{ error }}</div>
    </div>
    <template #footer>
      <PxButton block tone="tomato" size="lg" :loading="busy" @click="submit">내 도감에 담기</PxButton>
    </template>
  </PxSheet>
</template>
