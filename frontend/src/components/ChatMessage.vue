<script setup>
import { usePxToast } from '@duckchive/design'
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api/client'
import RouteLegs from './RouteLegs.vue'
import { devMode } from '../lib/devmode'

const props = defineProps({ msg: { type: Object, required: true }, latest: Boolean, deep: Boolean })
const emit = defineEmits(['send', 'confirm', 'run', 'retry'])
const d = computed(() => props.msg.data || {})
const openBasis = ref(false)
const router = useRouter()
const toast = usePxToast()
const savingTrip = ref(false)
const savedTrip = ref(null)
/** 토마가 제안한 여행 코스를 도감에 내 코스로 저장 */
async function saveTrip() {
  savingTrip.value = true
  try {
    savedTrip.value = await api.createCourse(d.value.trip_draft)
    toast.ok('도감에 코스로 저장했어요')
  } catch (e) {
    toast.err(e.message)
  } finally {
    savingTrip.value = false
  }
}
const tripPoints = computed(() => (d.value.trip?.stops || []).map((s) => ({ id: s.id, name: s.name, lat: s.lat, lng: s.lng })))
const tl = computed(() => d.value.timeline)
const followups = computed(() => {
  if (!props.deep || !props.latest || !d.value.proposal) return []
  return ['한 곳만 더 줄여 줘', '포토존은 꼭 가고 한 곳만 줄여 줘', '이 코스 다음 주에도 할 수 있어?']
})
/** 근거 출처를 사용자 말로 */
const SOURCE = { kopis_get_performance_detail: '공연 정보', kopis_search_performances: '공연 정보', tmap_walk_route: '길찾기',
  tmap_transit_route: '길찾기', kakao_search_places: '장소 정보', kakao_category_search: '장소 정보', calendar_list_events: '내 캘린더',
  notice_search: '주최 공지', estimate: '거리로 계산', '사용자 입력': '알려 주신 조건', '사용자 설정': '내 설정' }
const src = (s) => (devMode.value ? s : SOURCE[s] || s)
const JUDGE_LABEL = { ok: '가능', registered: '등록됨', checked: '확인함', hold: '확인 필요', limit: '시간 부족', blocked: '시간 부족',
  no_session: '공연 없음', conflict: '확인 필요', deny: '안 돼요', allow: '돼요' }
const judgeTone = computed(() => ({ ok: 'mint', registered: 'mint', checked: 'lavender', hold: 'yellow', limit: 'coral', blocked: 'coral', no_session: 'yellow', conflict: 'yellow', deny: 'coral', allow: 'mint' })[d.value.judgement] || 'white')
</script>

<template>
  <!-- 토글을 바꿨을 때 토마의 한마디 -->
  <div v-if="msg.notice" class="notice dk-ko" role="status">
    <PxIcon :name="msg.deep ? 'search' : 'chat'" :size="12" /> <span>{{ msg.text }}</span>
  </div>
  <div v-else class="msg" :class="[`msg--${msg.role}`, { 'msg--error': msg.error }]">
    <PxMascot v-if="msg.role === 'ai'" :size="34" :bob="false" class="msg__avatar" />
    <div class="msg__col">
      <div class="msg__bubble dk-selectable dk-ko" :class="msg.role === 'ai' ? 'msg__bubble--ai' : 'msg__bubble--me'">
        <span v-if="msg.role === 'ai' && deep && !msg.error" class="msg__tag dk-pixel"><PxIcon name="search" :size="10" /> 꼼꼼히 탐색</span>
        <span style="white-space: pre-line">{{ msg.text }}</span>
        <PxButton v-if="msg.error" size="sm" style="margin-top: 8px" @click="emit('retry', msg.retry)">다시 시도</PxButton>
      </div>

      <template v-if="msg.role === 'ai' && !msg.error">
        <div v-if="d.setup_hint" class="dk-banner dk-banner--info dk-small"><PxIcon name="warn" :size="14" /><span class="dk-ko">지금 일부 정보를 불러올 수 없어서, 확인된 내용만 알려 드렸어요.</span></div>

        <!-- 되묻기 -->
        <div v-if="d.needs_clarification && d.clarification?.choices?.length" class="meta-row">
          <PxChip v-for="c in d.clarification.choices" :key="c.value" clickable tone="yellow" @click="emit('send', c.label)">{{ c.label }}</PxChip>
        </div>

        <!-- 꼼꼼히 탐색한 답에만: 시각표 · 줄이기 비교 · 뺀 곳 · 공지 근거 -->
        <template v-if="deep">
        <!-- 시각표 -->
        <PxCard v-if="d.feasible?.length && d.feasible[0].arrive" tone="white" small class="blk">
          <div class="blk__head"><b class="dk-pixel">가능한 미션 {{ d.feasible.length }}곳 <PxChip v-if="JUDGE_LABEL[d.judgement]" small :tone="judgeTone">{{ JUDGE_LABEL[d.judgement] }}</PxChip></b><span v-if="d.criteria" class="dk-small">늦어도 출발 <b class="dk-pixel">{{ d.criteria.last_departure_limit }}</b></span></div>
          <ol class="route">
            <li v-for="r in d.feasible" :key="r.mission_id">
              <span class="route__time dk-mono">{{ r.arrive }}</span>
              <span class="dk-grow dk-ko">{{ r.title }}<small v-if="r.walk_before" class="dk-muted"> · 도보 {{ r.walk_before }}분</small></span>
              <span class="dk-small dk-muted">~{{ r.leave }}</span>
            </li>
          </ol>
          <div v-if="d.criteria" class="dk-small dk-ko dk-muted">{{ d.criteria.formula }} · 여유 {{ d.criteria.slack_min }}분</div>
        </PxCard>

        <!-- 줄이기 비교 -->
        <PxCard v-if="d.compare" tone="white" small class="blk">
          <div class="blk__head"><b class="dk-pixel">줄이기 전후 <PxChip small tone="lavender">비교</PxChip></b><span class="dk-small">{{ d.compare.saved_min }}분 절약</span></div>
          <div class="cmp">
            <div><div class="dk-label">전 {{ d.compare.before.timeline.length }}곳</div><div class="dk-small">이동 {{ d.compare.before.move_min }}분 · 체류 {{ d.compare.before.stay_min }}분</div></div>
            <PxIcon name="next" :size="14" />
            <div><div class="dk-label">후 {{ d.compare.after.timeline.length }}곳</div><div class="dk-small">이동 {{ d.compare.after.move_min }}분 · 체류 {{ d.compare.after.stay_min }}분</div></div>
          </div>
        </PxCard>

        <!-- 빠진/제외/보류 -->
        <PxCard v-if="d.dropped?.length || d.excluded?.length || d.held?.length" tone="white" small class="blk">
          <div v-for="x in d.dropped" :key="'d' + x.mission_id" class="why dk-ko"><PxChip small tone="coral">뺌</PxChip> {{ x.title }} <span class="dk-muted dk-small">— {{ x.reason }}</span></div>
          <div v-for="x in d.excluded" :key="'e' + x.mission_id" class="why dk-ko"><PxChip small tone="coral">제외</PxChip> {{ x.title }} <span class="dk-muted dk-small">— {{ x.reason }}</span></div>
          <div v-for="x in d.held" :key="'h' + x.mission_id" class="why dk-ko"><PxChip small tone="yellow">확인 필요</PxChip> {{ x.title }} <span class="dk-muted dk-small">— {{ x.reason || x.note }}</span></div>
        </PxCard>

        <!-- 공지 근거 -->
        <PxCard v-if="d.evidence?.length" tone="white" small class="blk">
          <div class="blk__head"><b class="dk-pixel">근거 공지</b><PxChip v-if="JUDGE_LABEL[d.notice_verdict]" small :tone="judgeTone">{{ JUDGE_LABEL[d.notice_verdict] }}</PxChip></div>
          <blockquote v-for="e in d.evidence" :key="e.notice_id + e.text" class="quote dk-ko">“{{ e.text }}”<footer class="dk-small dk-muted">{{ e.source }} · {{ e.date }}</footer></blockquote>
        </PxCard>

        </template>

        <!-- 길찾기 -->
        <PxCard v-if="d.route?.legs?.length" tone="white" small class="blk">
          <div class="blk__head"><b class="dk-pixel">이동 경로 <PxChip small tone="mint">총 {{ d.route.total_min }}분</PxChip></b>
            <span v-if="d.route.total_fare" class="dk-small">교통비 약 {{ d.route.total_fare.toLocaleString() }}원</span></div>
          <RouteLegs :legs="d.route.legs" :points="d.route.points || [{ ...d.route.origin, id: 'from' }, { ...d.route.dest, id: 'to' }]" />
        </PxCard>

        <!-- 주변 장소 -->
        <PxCard v-if="d.nearby?.places?.length" tone="white" small class="blk">
          <div class="blk__head"><b class="dk-pixel">{{ d.nearby.anchor_label }} 근처 <PxChip small tone="yellow">{{ d.nearby.category }}</PxChip></b></div>
          <ol class="near">
            <li v-for="p in d.nearby.places.slice(0, 5)" :key="p.name + p.lat">
              <span class="dk-ko"><b>{{ p.name }}</b><small class="dk-muted"> · {{ p.distance_m }}m</small></span>
              <a v-if="p.url" :href="p.url" target="_blank" rel="noopener" class="dk-small near__link">자세히 ›</a>
              <a v-else :href="`https://map.kakao.com/link/map/${encodeURIComponent(p.name)},${p.lat},${p.lng}`" target="_blank" rel="noopener" class="dk-small near__link">지도 ›</a>
            </li>
          </ol>
        </PxCard>

        <!-- 여행 코스 제안 -->
        <PxCard v-if="d.trip?.stops?.length" tone="white" small class="blk">
          <div class="blk__head"><b class="dk-pixel">{{ d.trip.area }} 하루 코스 <PxChip small tone="yellow">{{ d.trip.stops.length }}곳</PxChip></b>
            <span class="dk-small">약 {{ Math.round(d.trip.day_min / 6) / 10 }}시간</span></div>
          <RouteLegs v-if="d.trip.legs.length" :legs="d.trip.legs" :points="tripPoints" />
          <div class="meta-row" style="margin-top: 8px">
            <PxButton v-if="!savedTrip" size="sm" tone="tomato" icon="bookmark" :loading="savingTrip" @click="saveTrip">도감에 코스로 저장</PxButton>
            <PxButton v-else size="sm" icon="next" @click="router.push(`/course/${savedTrip.id}`)">저장한 코스 보기</PxButton>
          </div>
        </PxCard>

        <!-- 꼼꼼히 탐색한 답에만: 판단 근거 · 확정 · 토마가 한 일 -->
        <template v-if="deep">
        <!-- 근거/판단 기준 -->
        <div v-if="d.basis?.length" class="blk">
          <button class="dk-chip dk-chip--sm" @click="openBasis = !openBasis"><PxIcon :name="openBasis ? 'up' : 'down'" :size="10" />판단 근거 {{ d.basis.length }}</button>
          <dl v-if="openBasis" class="kv dk-card dk-card--sm dk-card--pad" style="margin-top: 6px">
            <template v-for="b in d.basis" :key="b.label + b.value"><dt>{{ b.label }}</dt><dd class="dk-ko">{{ b.value }}<span v-if="b.estimated" class="dk-small dk-muted"> (예상)</span><div class="dk-small dk-muted">{{ src(b.source) }}</div></dd></template>
          </dl>
        </div>

        <!-- 제안 확정 -->
        <div v-if="d.proposal && latest" class="meta-row">
          <PxButton tone="tomato" size="sm" icon="check" @click="emit('confirm', d.proposal)">이 코스로 확정</PxButton>
          <PxChip v-for="f in followups" :key="f" clickable dashed small @click="emit('send', f)">{{ f }}</PxChip>
        </div>
        <PxCard v-if="d.saved_plan" tone="white" small class="blk">
          <div class="blk__head"><b class="dk-pixel">저장됨 <PxChip small tone="mint">내 일정</PxChip></b><router-link :to="`/plans/${d.saved_plan.plan.id}`" class="dk-small">내 일정 보기 ›</router-link></div>
          <div v-for="c in d.saved_plan.conflicts" :key="c.id" class="dk-small dk-ko">⚠ 겹치는 일정: {{ c.title }} ({{ c.start_time }}~{{ c.end_time }})</div>
        </PxCard>

        <button v-if="msg.steps?.length" class="run-link dk-small" @click="emit('run', msg)">
          <PxIcon name="list" :size="11" /> 토마가 한 일 보기<template v-if="d.replans"> · 코스 {{ d.replans }}번 다시 짬</template>
          <PxChip v-if="devMode && d.verdict?.verdict?.status === 'anomaly'" small tone="coral">이상 징후</PxChip>
        </button>
        </template>
      </template>
    </div>
  </div>
</template>

<style scoped>
.near { list-style: none; margin: 0; padding: 0; display: grid; gap: 6px; }
.near li { display: flex; justify-content: space-between; gap: 8px; align-items: baseline; }
.near__link { color: var(--dk-ink-soft); white-space: nowrap; text-decoration: none; font-family: var(--dk-font-pixel); }
.msg { display: flex; gap: 8px; margin: 14px 0; align-items: flex-start; }
.msg--user { justify-content: flex-end; }
.msg__col { display: flex; flex-direction: column; gap: 8px; max-width: min(86%, 560px); align-items: flex-start; }
.msg--user .msg__col { align-items: flex-end; }
.msg__avatar { flex: none; margin-top: 2px; }
.msg__bubble { padding: 10px 14px; border: 3px solid var(--dk-line); box-shadow: var(--dk-shadow-sm); font-size: 15px; line-height: 1.6; }
.msg__bubble--ai { background: var(--dk-paper); }
.msg__bubble--me { background: var(--dk-ink); color: var(--dk-cream); }
.msg--error .msg__bubble { background: var(--dk-coral); }
.blk { width: 100%; }
.blk__head { display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 6px; gap: 8px; }
.route { list-style: none; margin: 0 0 6px; padding: 0; display: grid; gap: 6px; }
.route li { display: flex; gap: 10px; align-items: baseline; border-bottom: 2px dashed color-mix(in srgb, var(--dk-line) 40%, transparent); padding-bottom: 4px; }
.route__time { font-weight: 700; min-width: 46px; }
.cmp { display: flex; align-items: center; gap: 12px; justify-content: space-around; }
.why { padding: 3px 0; font-size: 14px; }
.quote { margin: 0 0 6px; padding: 4px 0 4px 10px; border-left: 4px solid var(--dk-line); font-size: 14px; }
.quote footer { margin-top: 2px; }
.notice { display: flex; gap: 6px; align-items: flex-start; justify-content: center; margin: 18px auto; max-width: 40ch; padding: 8px 12px; font-size: 13px; color: var(--dk-ink-soft); background: var(--dk-tint); border: 2px dashed var(--dk-line); }
.notice :deep(svg) { flex: none; margin-top: 3px; }
.msg__tag { display: flex; width: fit-content; gap: 3px; align-items: center; font-size: 10.5px; color: var(--dk-ink-soft); margin-bottom: 4px; }
.run-link { display: inline-flex; gap: 6px; align-items: center; color: var(--dk-ink-soft); padding: 2px 0; text-decoration: underline dashed; text-underline-offset: 3px; }
</style>
