<script setup>
import { CATEGORIES, MISSION_KINDS } from '@duckchive/config'
import { usePxToast } from '@duckchive/design'
import { computed, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api/client'
import PlaceSearch from '../components/PlaceSearch.vue'
import { useAccess } from '../lib/access'

const router = useRouter()
const toast = usePxToast()
const form = reactive({ subcategory: 'day', duration_label: '', title: '', category: 'challenge', artist: '', summary: '', missions: [{ title: '', place_name: '', kind: 'visit', dwell_min: 20 }] })
const busy = ref(false)
const access = useAccess()
/** 장소 검색으로 고르면 주소·좌표까지 저장 → 코스 상세에서 이동 경로를 바로 계산할 수 있다 */
function pickPlace(m, p) {
  Object.assign(m, p ? { place_name: p.name, address: p.road_address || p.address, lat: p.lat, lng: p.lng } : { address: null, lat: null, lng: null })
}
const error = ref('')
const current = computed(() => CATEGORIES.find((c) => c.id === form.category))
watch(() => form.category, () => { form.subcategory = current.value.subs[0].id })
const kinds = Object.entries(MISSION_KINDS).map(([value, v]) => ({ value, label: v.label }))

function addMission() {
  if (form.missions.length < 12) form.missions.push({ title: '', place_name: '', kind: 'visit', dwell_min: 20 })
}
async function submit() {
  error.value = ''
  if (!form.title.trim()) return (error.value = '코스 이름을 적어 주세요.')
  const missions = form.missions.filter((m) => m.title.trim()).map((m) => ({ ...m, dwell_min: Number(m.dwell_min) || 20 }))
  if (!missions.length) return (error.value = '미션을 하나 이상 적어 주세요.')
  busy.value = true
  try {
    const c = await api.createCourse({ title: form.title, category: form.category, subcategory: form.subcategory, duration_label: form.category === 'challenge' ? form.duration_label : '', artist: form.artist, summary: form.summary, missions })
    toast.ok('코스를 도감에 올렸어요!')
    router.replace(`/course/${c.id}`)
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <PxNavBar title="코스 만들기" subtitle="도감에 없으면 내가 만든다." back @back="router.back()" />
  <div class="page dk-stack">
    <PxField v-model="form.title" label="코스 이름" placeholder="예: 최애 생일 주간 카페 4곳" maxlength="80" />
    <div class="dk-field">
      <span class="dk-field__label">카테고리</span>
      <PxSegmented v-model="form.category" block :options="CATEGORIES.map((c) => ({ value: c.id, label: c.label }))" />
      <p class="dk-small dk-muted dk-ko" style="margin: 2px 0 0">{{ current.desc }}</p>
      <div class="pill-scroll" style="margin: 4px 0 0; padding: 2px 0 6px; flex-wrap: wrap; overflow: visible">
        <PxChip v-for="s in current.subs" :key="s.id" small clickable :active="form.subcategory === s.id" :tone="current.tone" @click="form.subcategory = s.id"><PxIcon :name="s.icon" :size="11" />{{ s.label }}</PxChip>
      </div>
    </div>
    <PxField v-if="form.category === 'challenge'" v-model="form.duration_label" label="기간 (선택)" maxlength="20"
      :placeholder="{ day: '예: 하루, 오늘 안에', week: '예: 7일 연속', month: '예: 30일', long: '예: 100일, 6개월, 1년' }[form.subcategory]" />
    <PxField v-model="form.artist" label="최애 (선택)" placeholder="아티스트, 작품, 캐릭터 …" />
    <PxField v-model="form.summary" label="한 줄 소개 (선택)" multiline maxlength="200" />

    <h2 class="dk-subtitle">미션</h2>
    <PxCard v-for="(m, i) in form.missions" :key="i" small>
      <div class="dk-stack">
        <div class="dk-row"><span class="mission-no">{{ i + 1 }}</span><PxField v-model="m.title" class="dk-grow" placeholder="미션 이름" /></div>
        <PlaceSearch v-model="m.place_name" :searchable="!access.locked('chat')" placeholder="장소 (선택 · 검색하면 위치까지 저장)" @select="pickPlace(m, $event)" />
        <div class="dk-row">
          <PxSegmented v-model="m.kind" :options="kinds" class="dk-grow" />
        </div>
        <div class="dk-row"><PxField v-model="m.dwell_min" class="dk-grow" label="머무는 시간(분)" type="number" inputmode="numeric" /><PxButton v-if="form.missions.length > 1" size="sm" icon="trash" @click="form.missions.splice(i, 1)">삭제</PxButton></div>
      </div>
    </PxCard>
    <PxButton icon="plus" tone="yellow" @click="addMission">미션 추가</PxButton>
    <p class="dk-small dk-muted dk-ko" style="margin: 0">사적 공간, 실시간 추적, 위험한 인증은 미션이 될 수 없어요. 최애와의 관계는 확인된 것만, 출처와 함께 적어 주세요.</p>
    <div v-if="error" class="dk-banner dk-banner--danger" role="alert">{{ error }}</div>
    <PxButton block size="lg" tone="tomato" :loading="busy" @click="submit">도감에 올리기</PxButton>
  </div>
</template>
