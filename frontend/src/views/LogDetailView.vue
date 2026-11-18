<script setup>
import { usePxConfirm, usePxToast } from '@duckchive/design'
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api/client'
import StepTimeline from '../components/StepTimeline.vue'

const route = useRoute()
const router = useRouter()
const toast = usePxToast()
const confirm = usePxConfirm()
const data = ref(null)
const error = ref('')
const raw = ref(false)

onMounted(async () => {
  try {
    data.value = await api.log(route.params.id)
  } catch (e) {
    error.value = e.message
  }
})
const runs = computed(() => {
  const by = new Map()
  for (const e of data.value?.events || []) {
    if (!by.has(e.run_id)) by.set(e.run_id, [])
    by.get(e.run_id).push(e)
  }
  return [...by.entries()].map(([id, evs]) => ({
    id, evs, msg: evs.find((e) => e.type === 'run_start')?.payload?.message,
    verdict: data.value.verdicts.find((v) => v.run_id === id) || null,
  }))
})
async function remove() {
  if (!(await confirm({ title: '이 세션 로그를 지울까요?', okText: '지우기', danger: true }))) return
  try {
    await api.deleteLog(route.params.id)
    toast.ok('지웠어요')
    router.replace('/logs')
  } catch (e) {
    toast.err(e.message)
  }
}
</script>

<template>
  <PxNavBar :title="route.params.id" back :large="false" @back="router.back()">
    <template #end><PxButton tone="ghost" icon-only label="삭제" icon="trash" @click="remove" /></template>
  </PxNavBar>
  <div class="page dk-stack" style="padding-top: 8px">
    <PxEmpty v-if="error" title="로그를 못 찾았어요" :message="error" />
    <PxSkeleton v-else-if="!data" :height="200" />
    <template v-else>
      <div class="dk-banner dk-banner--info dk-small"><PxIcon name="lock" :size="14" /><span class="dk-ko">실행 로그는 읽기 전용이에요. 기록을 고칠 수 있으면 관찰의 의미가 사라지기 때문이에요.</span></div>
      <PxCard v-for="r in runs" :key="r.id" small>
        <div class="dk-label">{{ r.id }}</div>
        <h3 class="dk-subtitle dk-ko" style="margin: 4px 0 10px">“{{ r.msg }}”</h3>
        <StepTimeline :steps="r.evs" :verdict="r.verdict" />
      </PxCard>
      <PxButton size="sm" @click="raw = !raw">{{ raw ? '원본 이벤트 숨기기' : '원본 이벤트(JSON) 보기' }}</PxButton>
      <pre v-if="raw" class="raw dk-selectable">{{ JSON.stringify(data.events, null, 1) }}</pre>
    </template>
  </div>
</template>

<style scoped>
.raw { font-family: var(--dk-font-mono); font-size: 11px; background: var(--dk-ink); color: var(--dk-cream); padding: 12px; overflow: auto; max-height: 420px; border: 3px solid var(--dk-line); }
</style>
