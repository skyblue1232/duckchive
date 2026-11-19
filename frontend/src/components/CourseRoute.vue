<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api/client'
import { useAccess } from '../lib/access'
import PlaceSearch from './PlaceSearch.vue'
import RouteLegs from './RouteLegs.vue'

/** 코스 상세 '이동 경로': 미션 장소 사이 도보·대중교통 (카카오 장소 + TMAP). 회원 전용. */
const props = defineProps({ courseId: { type: String, required: true } })
const route = useRoute()
const router = useRouter()
const access = useAccess()
const locked = computed(() => access.locked('chat'))   // 외부 길찾기 = 회원 전용(비용)

const mode = ref('auto')
const origin = ref('')
const data = ref(null)
const busy = ref(false)
const error = ref('')
const MODES = [{ value: 'auto', label: '알아서' }, { value: 'walk', label: '걷기' }, { value: 'transit', label: '대중교통' }]

async function load() {
  if (locked.value) return router.push({ path: '/login', query: { redirect: route.fullPath } })
  busy.value = true
  error.value = ''
  try {
    data.value = await api.courseRoute(props.courseId, { mode: mode.value, origin: origin.value.trim() || undefined })
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}
const won = (n) => (n ? `${Number(n).toLocaleString()}원` : '')
</script>

<template>
  <section class="croute dk-card dk-card--pad">
    <div class="croute__head">
      <h2 class="dk-subtitle"><PxIcon name="route" :size="16" /> 이동 경로</h2>
      <PxChip v-if="locked" small tone="ink"><PxIcon name="lock" :size="10" />회원 전용</PxChip>
    </div>
    <p class="dk-small dk-muted dk-ko" style="margin: 0">장소 사이를 걸어서 갈지, 버스·지하철을 탈지 알려 줘요.</p>

    <PxSegmented v-model="mode" block :options="MODES" />
    <PlaceSearch v-model="origin" :searchable="!locked" placeholder="출발지 (선택 · 예: 홍대입구역)" />
    <PxButton tone="ink" block :loading="busy" :icon="locked ? 'lock' : 'route'" @click="load">{{ locked ? '로그인하고 경로 보기' : data ? '다시 계산' : '경로 보기' }}</PxButton>
    <p v-if="error" class="dk-banner dk-banner--danger dk-small">{{ error }}</p>

    <template v-if="data">
      <div v-if="data.legs.length" class="croute__sum">
        <div><b class="dk-pixel">{{ data.total_min }}분</b><span class="dk-small dk-muted">총 이동</span></div>
        <div><b class="dk-pixel">{{ data.walk_legs }}</b><span class="dk-small dk-muted">도보 구간</span></div>
        <div><b class="dk-pixel">{{ data.transit_legs }}</b><span class="dk-small dk-muted">대중교통</span></div>
        <div><b class="dk-pixel">{{ won(data.total_fare) || '0원' }}</b><span class="dk-small dk-muted">교통비</span></div>
      </div>
      <RouteLegs v-if="data.legs.length" :legs="data.legs" :points="data.points" />
      <p v-else class="dk-small dk-muted dk-ko">위치를 확인할 수 있는 장소가 두 곳 이상 있어야 경로를 계산할 수 있어요.</p>
      <p v-if="data.unresolved.length" class="dk-small dk-muted dk-ko">위치를 찾지 못한 곳: {{ data.unresolved.join(', ') }}</p>
      <p v-if="data.estimated" class="dk-small dk-muted dk-ko">'예상'이 붙은 구간은 직선거리로 계산한 시간이라 실제와 다를 수 있어요.</p>
    </template>
  </section>
</template>

<style scoped>
.croute { display: grid; gap: 10px; }
.croute__head { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.croute__head h2 { margin: 0; display: inline-flex; gap: 6px; align-items: center; }
.croute__sum { display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; }
.croute__sum > div { display: grid; text-align: center; padding: 8px 2px; border: 2px solid var(--dk-line); background: var(--dk-cream); }
</style>
