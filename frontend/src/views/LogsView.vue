<script setup>
import { usePxConfirm, usePxToast } from '@duckchive/design'
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api/client'

const router = useRouter()
const toast = usePxToast()
const confirm = usePxConfirm()
const sessions = ref([])
const loading = ref(true)
const error = ref('')

async function load() {
  loading.value = true
  try {
    sessions.value = (await api.logs()).sessions
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}
onMounted(load)
async function remove(s) {
  if (!(await confirm({ title: '실행 로그를 지울까요?', message: '로그는 수정할 수 없고, 지우기만 할 수 있어요.', okText: '지우기', danger: true }))) return
  try {
    await api.deleteLog(s.session_id)
    sessions.value = sessions.value.filter((x) => x.session_id !== s.session_id)
    toast.ok('지웠어요')
  } catch (e) {
    toast.err(e.message)
  }
}
const t = (iso) => new Date(iso).toLocaleString('ko-KR', { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' })
</script>

<template>
  <PxNavBar title="실행 로그" subtitle="로깅 Agent가 이벤트를 받아 세션별로 저장해요." back @back="router.back()" />
  <div class="page dk-stack">
    <PxSkeleton v-if="loading" :height="90" />
    <p v-else-if="error" class="dk-banner dk-banner--danger">{{ error }}</p>
    <PxEmpty v-else-if="!sessions.length" title="아직 로그가 없어요" message="토마에게 질문하면 실행 과정이 여기에 쌓여요." />
    <PxCard v-for="s in sessions" :key="s.session_id" press small @click="router.push(`/logs/${s.session_id}`)">
      <div class="dk-row" style="align-items: flex-start">
        <div class="dk-grow dk-ko">
          <div class="dk-label">{{ s.session_id }} · {{ t(s.started) }}</div>
          <div class="dk-row-item__title" style="margin: 2px 0 6px">{{ s.first_message || '(메시지 없음)' }}</div>
          <div class="meta-row"><PxChip small>실행 {{ s.runs }}회</PxChip><PxChip small>이벤트 {{ s.events }}</PxChip><PxChip v-if="s.anomalies" small tone="coral">이상 {{ s.anomalies }}</PxChip><PxChip v-else-if="s.statuses.includes('undeterminable')" small tone="yellow">판정 불가</PxChip><PxChip v-else small tone="mint">정상</PxChip></div>
        </div>
        <PxButton tone="ghost" size="sm" icon-only label="삭제" icon="trash" @click.stop="remove(s)" />
      </div>
    </PxCard>
  </div>
</template>
