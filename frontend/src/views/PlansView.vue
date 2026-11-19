<script setup>
import { usePxConfirm, usePxToast } from '@duckchive/design'
import { computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api/client'
import { fmtDate, fmtRange } from '../lib/format'
import { useLibraryStore } from '../stores/library'

const router = useRouter()
const lib = useLibraryStore()
const toast = usePxToast()
const confirm = usePxConfirm()
onMounted(() => lib.loadPlans())

const groups = computed(() => {
  const m = new Map()
  for (const p of lib.sortedPlans) {
    if (!m.has(p.visit_date)) m.set(p.visit_date, [])
    m.get(p.visit_date).push(p)
  }
  return [...m.entries()]
})

async function remove(p) {
  if (!(await confirm({ title: '이 계획을 지울까요?', message: `${p.title} · ${fmtDate(p.visit_date)}\n기록(사진·메모)도 함께 지워져요.`, okText: '지우기', danger: true }))) return
  try {
    await api.deletePlan(p.id)
    lib.removePlan(p.id)
    toast.ok('지웠어요')
  } catch (e) {
    toast.err(e.message)
  }
}
</script>

<template>
  <PxNavBar title="내 일정" subtitle="담아 둔 코스를 내 일정대로 해내요.">
    <template #end><PxButton tone="ghost" icon-only label="도감에서 담기" icon="plus" @click="router.push('/dex')" /></template>
  </PxNavBar>
  <div class="page">
    <div v-if="lib.loading.plans && !lib.plans.length" class="dk-stack"><PxSkeleton :height="110" /><PxSkeleton :height="110" /></div>
    <PxEmpty v-else-if="!lib.plans.length" title="아직 담은 코스가 없어요" message="도감에서 마음에 드는 코스를 내 일정으로 담아 보세요." mood="wink">
      <PxButton tone="tomato" @click="router.push('/dex')">도감 구경하기</PxButton>
    </PxEmpty>
    <template v-else>
      <div v-if="lib.conflicts.size" class="dk-banner" role="status">
        <PxIcon name="warn" :size="16" /><span class="dk-ko">같은 날 시간이 겹치는 일정이 있어요. 저장은 됐지만 한 번 확인해 주세요.</span>
      </div>
      <section v-for="[date, list] in groups" :key="date" class="section" style="margin-top: 16px">
        <div class="section__head"><h2 class="dk-subtitle">{{ fmtDate(date) }}</h2></div>
        <div class="dk-stack">
          <PxCard v-for="p in list" :key="p.id" press :tone="p.progress.origin_complete || p.progress.personal_complete ? 'pink' : 'white'" class="plan-card" @click="router.push(`/plans/${p.id}`)">
            <PxStamp v-if="p.progress.origin_complete" text="성덕" class="big-stamp" aria-label="성덕 달성" />
            <div class="dk-row" style="align-items: flex-start">
              <div class="dk-grow dk-ko">
                <div class="meta-row"><PxChip small tone="yellow"><PxIcon name="clock" :size="10" />{{ fmtRange(p.start_time, p.end_time) }}</PxChip>
                  <PxChip v-if="lib.conflicts.has(p.id)" small tone="coral"><PxIcon name="warn" :size="10" />시간 겹침</PxChip>
</div>
                <h3 class="course-card__title">{{ p.title }}</h3>
              </div>
              <PxButton size="sm" tone="ghost" icon-only label="삭제" icon="trash" @click.stop="remove(p)" />
            </div>
            <div class="dk-stack" style="gap: 8px; margin-top: 6px">
              <PxProgress :value="p.progress.origin_done" :max="p.progress.origin_total" tone="pink" label="원본 미션" />
              <PxProgress :value="p.progress.personal_done" :max="p.progress.personal_total" tone="green" label="내가 정한 오늘의 미션" />
            </div>
          </PxCard>
        </div>
      </section>
    </template>
  </div>
</template>

<style scoped>
.plan-card { position: relative; overflow: hidden; }
/* 완주한 일정: 카드 한가운데 '성덕' 도장이 쾅 찍힌 느낌 */
.big-stamp {
  position: absolute; left: 50%; top: 50%; z-index: 1; pointer-events: none;
  transform: translate(-50%, -50%) rotate(-12deg);
  font-size: 44px; padding: 6px 26px; border-width: 6px; letter-spacing: .12em;
  box-shadow: inset 0 0 0 3px var(--dk-tomato); outline: 3px solid var(--dk-tomato); outline-offset: 4px;
  opacity: .82; mix-blend-mode: multiply;
  animation: stamp-in .45s cubic-bezier(.2, 1.6, .4, 1) both;
}
.big-stamp :deep(svg), .big-stamp :deep(img) { width: 36px; height: 36px; }
:global([data-theme="dark"]) .big-stamp { mix-blend-mode: normal; }
@keyframes stamp-in {
  0% { opacity: 0; transform: translate(-50%, -50%) rotate(-12deg) scale(2.4); }
  70% { opacity: .9; transform: translate(-50%, -50%) rotate(-12deg) scale(.94); }
  100% { opacity: .82; transform: translate(-50%, -50%) rotate(-12deg) scale(1); }
}
@media (prefers-reduced-motion: reduce) { .big-stamp { animation: none; } }
</style>
