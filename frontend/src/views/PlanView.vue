<script setup>
import { APP, MISSION_KINDS } from '@duckchive/config'
import { usePxConfirm, usePxToast } from '@duckchive/design'
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAccess } from '../lib/access'
import { api } from '../api/client'
import SungdeokCard from '../components/SungdeokCard.vue'
import { fmtDate, fmtRange, haversineM } from '../lib/format'
import { shrinkImage } from '../lib/image'
import { useChatStore } from '../stores/chat'
import { useLibraryStore } from '../stores/library'

const route = useRoute()
const router = useRouter()
const toast = usePxToast()
const confirm = usePxConfirm()
const lib = useLibraryStore()
const chat = useChatStore()

const plan = ref(null)
const conflicts = ref([])
const error = ref('')
const open = ref('')              // 펼친 미션 id
const started = reactive({})      // 이번 방문에서 '시작'한 미션 (기기에서만 쓰는 상태)
const editSheet = ref(false)
const edit = reactive({ title: '', visit_date: '', start_time: '', end_time: '', margin_min: 10 })
const busyId = ref('')

async function load() {
  try {
    const r = await api.plan(route.params.id)
    plan.value = r.plan
    conflicts.value = r.conflicts
  } catch (e) {
    error.value = e.message
  }
}
onMounted(load)

const sel = computed(() => plan.value?.missions.filter((m) => m.selected) || [])
const rest = computed(() => plan.value?.missions.filter((m) => !m.selected) || [])
const st = (id) => plan.value.states[id] || {}
const pr = computed(() => plan.value?.progress)
const complete = computed(() => pr.value && (pr.value.origin_complete || pr.value.personal_complete))
const nextMission = computed(() => sel.value.find((m) => !st(m.id).done))

async function patchMission(m, body) {
  busyId.value = m.id
  try {
    const r = await api.patchMission(plan.value.id, m.id, body)
    plan.value = r.plan
    lib.upsertPlan(r.plan)
  } catch (e) {
    toast.err(e.message)
  } finally {
    busyId.value = ''
  }
}
async function toggleDone(m) {
  const done = !st(m.id).done
  await patchMission(m, { done })
  if (done) toast.ok(complete.value ? '해냈어요! 성덕 카드가 만들어졌어요' : '미션 완료!')
}
async function onPhoto(m, e) {
  const f = e.target.files?.[0]
  if (!f) return
  try {
    await patchMission(m, { photo: await shrinkImage(f) })
  } catch (err) {
    toast.err(err.message)
  }
  e.target.value = ''
}
let noteTimer
function onNote(m, v) {
  clearTimeout(noteTimer)
  noteTimer = setTimeout(() => patchMission(m, { note: v }), 500)
}

/* ───── 도착하면 미션 시작: 위치는 이 화면이 열려 있는 동안 기기에서만 비교하고, 서버로 보내거나 저장하지 않는다 ───── */
const geo = reactive({ on: false, error: '', near: null })
let watchId = null
function stopGeo() {
  if (watchId != null) navigator.geolocation.clearWatch(watchId)
  watchId = null
  geo.on = false
  geo.near = null
}
function startGeo() {
  if (!navigator.geolocation) { geo.error = '이 기기에서는 위치를 쓸 수 없어요. 직접 시작해 주세요.'; return }
  geo.error = ''
  geo.on = true
  watchId = navigator.geolocation.watchPosition(
    (p) => {
      const me = { lat: p.coords.latitude, lng: p.coords.longitude }
      const cand = sel.value.filter((m) => !st(m.id).done && m.lat != null && !started[m.id])
        .map((m) => ({ m, d: haversineM(me, m) })).sort((a, b) => a.d - b.d)[0]
      geo.near = cand && cand.d <= APP.arrivalRadiusM ? cand.m : null
    },
    () => { geo.error = '위치가 잡히지 않아요. 미션을 직접 시작해 주세요.'; stopGeo() },
    { enableHighAccuracy: true, maximumAge: 15000, timeout: 20000 },
  )
}
onBeforeUnmount(stopGeo)
function startMission(m) {
  started[m.id] = true
  open.value = m.id
  geo.near = null
}

function openEdit() {
  Object.assign(edit, { title: plan.value.title, visit_date: plan.value.visit_date, start_time: plan.value.start_time || '', end_time: plan.value.end_time || '', margin_min: plan.value.margin_min })
  editSheet.value = true
}
const editSel = ref([])
async function saveEdit() {
  try {
    const body = { title: edit.title, visit_date: edit.visit_date, margin_min: Number(edit.margin_min) }
    if (edit.start_time) body.start_time = edit.start_time
    if (edit.end_time) body.end_time = edit.end_time
    if (editSel.value.length) body.selected_ids = editSel.value
    const r = await api.patchPlan(plan.value.id, body)
    plan.value = r.plan
    conflicts.value = r.conflicts
    lib.upsertPlan(r.plan)
    editSheet.value = false
    toast.ok(r.conflicts.length ? '수정했어요. 겹치는 일정이 있어요.' : '수정했어요')
  } catch (e) {
    toast.err(e.message)
  }
}
function openEditSheet() {
  openEdit()
  editSel.value = sel.value.map((m) => m.id)
}
async function remove() {
  if (!(await confirm({ title: '이 계획을 지울까요?', message: '기록(사진·메모)도 함께 지워져요.', okText: '지우기', danger: true }))) return
  try {
    await api.deletePlan(plan.value.id)
    lib.removePlan(plan.value.id)
    toast.ok('지웠어요')
    router.replace('/plans')
  } catch (e) {
    toast.err(e.message)
  }
}
const access = useAccess()
async function registerCalendar() {
  if (access.locked('calendar')) {
    toast.info('캘린더 연동은 회원 전용이에요. 로그인해 주세요.')
    return router.push({ path: '/login', query: { redirect: route.fullPath } })
  }
  try {
    const r = await api.registerCalendar(plan.value.id)
    if (r.ok) toast.ok(`캘린더에 등록했어요 (${r.data.event.start_time}~${r.data.event.end_time})`)
    else toast.err(r.error?.message || '등록하지 못했어요.')
  } catch (e) {
    toast.err(e.message)
  }
}
async function share() {
  try {
    const { slug } = await api.share(plan.value.id)
    const url = `${location.origin}/s/${slug}`
    if (navigator.share) await navigator.share({ title: `${plan.value.title} · 덕카이브`, text: '나도 도전해 봐!', url }).catch(() => {})
    else {
      await navigator.clipboard?.writeText(url)
      toast.ok('공유 링크를 복사했어요')
    }
  } catch (e) {
    toast.err(e.message)
  }
}
function ask(m) {
  chat.setContext({ plan_id: plan.value.id, course_id: plan.value.course_id, mission_id: m?.id, label: plan.value.title })
  router.push('/chat')
}
</script>

<template>
  <PxNavBar :title="plan?.title || '내 일정'" back :large="false" @back="router.back()">
    <template #end>
      <PxButton tone="ghost" icon-only label="수정" icon="edit" :disabled="!plan" @click="openEditSheet" />
      <PxButton tone="ghost" icon-only label="삭제" icon="trash" :disabled="!plan" @click="remove" />
    </template>
  </PxNavBar>
  <div class="page" style="padding-top: 8px">
    <PxEmpty v-if="error" title="계획을 못 찾았어요" :message="error"><PxButton @click="router.replace('/plans')">내 일정으로</PxButton></PxEmpty>
    <PxSkeleton v-else-if="!plan" :height="200" />
    <template v-else>
      <PxCard :tone="complete ? 'pink' : 'mint'">
        <div class="meta-row"><PxChip small tone="white">{{ fmtDate(plan.visit_date, true) }}</PxChip><PxChip small tone="yellow"><PxIcon name="clock" :size="10" />{{ fmtRange(plan.start_time, plan.end_time) }}</PxChip><span v-if="plan.origin.sample" class="sample-tag">예시 코스</span></div>
        <h1 class="dk-title" style="margin: 8px 0 4px">{{ plan.title }}</h1>
        <p v-if="plan.concert" class="dk-small dk-muted dk-ko" style="margin: 0 0 8px">공연 입장 {{ plan.concert.entry_time }} · 내 여유 {{ plan.margin_min }}분</p>
        <div class="dk-stack" style="gap: 8px">
          <PxProgress :value="pr.origin_done" :max="pr.origin_total" tone="pink" label="원본 미션" />
          <PxProgress :value="pr.personal_done" :max="pr.personal_total" tone="green" label="내가 정한 오늘의 미션" />
        </div>
      </PxCard>

      <div v-if="conflicts.length" class="dk-banner" style="margin-top: 12px" role="status">
        <PxIcon name="warn" :size="16" />
        <span class="dk-ko">같은 날 시간이 겹쳐요: <template v-for="c in conflicts" :key="c.id">{{ c.title }} ({{ c.start_time }}~{{ c.end_time }}) </template></span>
      </div>

      <!-- 도착 카드 -->
      <PxCard v-if="geo.near" tone="yellow" class="arrival" style="margin-top: 12px">
        <div class="dk-label">도착했어요</div>
        <p class="dk-pixel dk-ko" style="font-size: 17px; margin: 4px 0 10px">“{{ geo.near.title.split('·').pop().trim() }} 근처예요. 시작할까요?”</p>
        <div class="dk-row"><PxButton tone="tomato" @click="startMission(geo.near)">미션 시작</PxButton><PxButton @click="geo.near = null">나중에</PxButton></div>
      </PxCard>
      <div class="dk-row" style="margin-top: 12px; justify-content: space-between; flex-wrap: wrap">
        <PxToggle :model-value="geo.on" @update:model-value="(v) => (v ? startGeo() : stopGeo())">도착하면 알려주기</PxToggle>
        <span class="dk-small dk-muted dk-ko">위치는 이 화면에서만 비교하고 저장하지 않아요.</span>
      </div>
      <p v-if="geo.error" class="dk-small" style="color: var(--dk-danger)">{{ geo.error }}</p>

      <section class="section">
        <div class="section__head"><h2 class="dk-subtitle">미션 체크리스트</h2><PxButton size="sm" icon="chat" @click="ask(nextMission)">지금 미션 묻기</PxButton></div>
        <div class="dk-rows">
          <div v-for="m in sel" :key="m.id" class="mission-wrap">
            <div class="mission-row">
              <button class="mission-no" :class="{ 'mission-no--done': st(m.id).done }" :aria-label="st(m.id).done ? '완료 취소' : '완료로 표시'" :disabled="busyId === m.id" @click="toggleDone(m)">
                <PxIcon v-if="st(m.id).done" name="check" :size="14" /><template v-else>{{ m.order }}</template>
              </button>
              <button class="dk-grow dk-ko" style="text-align: left" @click="open = open === m.id ? '' : m.id">
                <div class="dk-row-item__title" :style="st(m.id).done ? 'text-decoration: line-through; opacity: .6' : ''">{{ m.title }}</div>
                <div class="dk-small dk-muted">
                  <PxIcon :name="MISSION_KINDS[m.kind]?.icon || 'pin'" :size="11" /> {{ m.place_name }} · {{ m.dwell_min }}분
                  <PxChip v-if="plan.pinned_mission_id === m.id" small tone="yellow"><PxIcon name="flag" :size="9" />꼭</PxChip>
                  <PxChip v-if="started[m.id] && !st(m.id).done" small tone="mint">진행 중</PxChip>
                </div>
              </button>
              <PxIcon :name="open === m.id ? 'up' : 'down'" :size="12" />
            </div>
            <div v-if="open === m.id" class="mission-body dk-stack">
              <div class="dk-small dk-muted dk-ko">{{ m.relation.text }} · {{ m.relation.source }} (확인 {{ m.relation.checked_at }})</div>
              <PxButton v-if="!started[m.id] && !st(m.id).done" size="sm" tone="mint" icon="flag" @click="startMission(m)">미션 시작 (직접)</PxButton>
              <PxField :model-value="st(m.id).note || ''" label="한 줄 기록" placeholder="오늘 어땠어?" maxlength="200" @update:model-value="onNote(m, $event)" />
              <div class="dk-row" style="flex-wrap: wrap">
                <label class="dk-btn dk-btn--sm"><PxIcon name="camera" :size="14" />{{ st(m.id).photo ? '사진 바꾸기' : '인증 사진' }}<input type="file" accept="image/*" capture="environment" hidden @change="onPhoto(m, $event)" /></label>
                <PxToggle :model-value="!!st(m.id).public" @update:model-value="patchMission(m, { public: $event })">자랑하기 공개</PxToggle>
              </div>
              <img v-if="st(m.id).photo" :src="st(m.id).photo" alt="인증 사진" class="proof" />
              <p class="dk-small dk-muted dk-ko" style="margin: 0">기본은 비공개예요. 공개한 것만 공유 링크에 보여요.</p>
            </div>
          </div>
        </div>
        <template v-if="rest.length">
          <p class="dk-small dk-muted" style="margin: 12px 0 4px">이번엔 안 하는 원본 미션 (도감에 남아 있어요)</p>
          <div class="meta-row"><PxChip v-for="m in rest" :key="m.id" dashed small>{{ m.title }}</PxChip></div>
        </template>
      </section>

      <section class="section">
        <div class="section__head"><h2 class="dk-subtitle">성덕 카드</h2></div>
        <SungdeokCard :title="plan.title" :progress="pr" :date="plan.visit_date" :sample="plan.origin.sample" :creator="plan.origin.creator.name" />
        <div class="dk-row" style="margin-top: 12px; flex-wrap: wrap">
          <PxButton tone="tomato" icon="share" @click="share">자랑하고 퍼뜨리기</PxButton>
          <PxButton :icon="access.locked('calendar') ? 'lock' : 'calendar'" @click="registerCalendar">캘린더에 등록</PxButton>
        </div>
        <p class="dk-small dk-muted dk-ko">공유 링크에는 공개한 인증과 코스만 보여요. 내 일정·비공개 기록은 복사되지 않아요.</p>
      </section>
    </template>
  </div>

  <PxSheet v-model="editSheet" title="계획 수정">
    <div v-if="plan" class="dk-stack">
      <PxField v-model="edit.title" label="이름" maxlength="80" />
      <PxField v-model="edit.visit_date" label="방문일" type="date" />
      <div class="dk-row"><PxField v-model="edit.start_time" class="dk-grow" label="시작" type="time" /><PxField v-model="edit.end_time" class="dk-grow" label="종료" type="time" /></div>
      <PxField v-model="edit.margin_min" label="내 여유(분)" type="number" inputmode="numeric" />
      <div class="dk-field"><span class="dk-field__label">내가 정한 미션</span>
        <div class="dk-rows"><label v-for="m in plan.missions" :key="m.id" class="dk-row-item" style="cursor: pointer"><input v-model="editSel" type="checkbox" :value="m.id" style="width: 20px; height: 20px; accent-color: #ff5b4a" /><span class="dk-ko">{{ m.title }}</span></label></div>
      </div>
    </div>
    <template #footer><PxButton block tone="tomato" @click="saveEdit">저장</PxButton></template>
  </PxSheet>
</template>

<style scoped>
.mission-no { cursor: pointer; }
.mission-body { padding: 4px 14px 14px 54px; }
.proof { border: 3px solid var(--dk-line); max-height: 260px; object-fit: cover; width: 100%; }
.arrival { animation: dk-pop .3s var(--dk-ease); }
</style>
