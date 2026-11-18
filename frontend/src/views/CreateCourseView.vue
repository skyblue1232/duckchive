<script setup>
import { CATEGORIES, MISSION_KINDS } from '@duckchive/config'
import { usePxToast } from '@duckchive/design'
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api/client'

const router = useRouter()
const toast = usePxToast()
const form = reactive({ title: '', category: 'daily', artist: '', summary: '', missions: [{ title: '', place_name: '', kind: 'visit', dwell_min: 20 }] })
const busy = ref(false)
const error = ref('')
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
    const c = await api.createCourse({ title: form.title, category: form.category, artist: form.artist, summary: form.summary, missions })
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
      <span class="dk-field__label">덕질 방법</span>
      <div class="pill-scroll" style="margin: 0; padding: 2px 0 6px; flex-wrap: wrap; overflow: visible">
        <PxChip v-for="c in CATEGORIES" :key="c.id" clickable :active="form.category === c.id" :tone="c.tone" @click="form.category = c.id"><PxIcon :name="c.icon" :size="12" />{{ c.label }}</PxChip>
      </div>
    </div>
    <PxField v-model="form.artist" label="최애 (선택)" placeholder="아티스트, 작품, 캐릭터 …" />
    <PxField v-model="form.summary" label="한 줄 소개 (선택)" multiline maxlength="200" />

    <h2 class="dk-subtitle">미션</h2>
    <PxCard v-for="(m, i) in form.missions" :key="i" small>
      <div class="dk-stack">
        <div class="dk-row"><span class="mission-no">{{ i + 1 }}</span><PxField v-model="m.title" class="dk-grow" placeholder="미션 이름" /></div>
        <PxField v-model="m.place_name" placeholder="장소 (선택)" />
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
