<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api/client'

const router = useRouter()
const tools = ref([])
const graph = ref(null)
const error = ref('')
onMounted(async () => {
  try {
    tools.value = (await api.tools()).tools
    graph.value = await api.graph()
  } catch (e) {
    error.value = e.message
  }
})
const kindLabel = { external: '외부 API 툴', local: '로컬 서버 API 툴' }
</script>

<template>
  <PxNavBar title="Tool·Agent 구조" subtitle="Agent에게 넘기는 명세는 이름·설명·입력 스키마뿐이에요." back @back="router.back()" />
  <div class="page page--wide dk-stack">
    <p v-if="error" class="dk-banner dk-banner--danger">{{ error }}</p>
    <section v-if="graph">
      <h2 class="dk-subtitle" style="margin-bottom: 8px">메인 Agent 그래프 (LangGraph)</h2>
      <PxCard small class="dk-ko">
        <div class="flow"><template v-for="(n, i) in graph.nodes" :key="n"><PxChip :tone="n === 'replan' ? 'coral' : 'yellow'">{{ n }}</PxChip><PxIcon v-if="i < graph.nodes.length - 1" name="next" :size="10" /></template></div>
        <ul class="dk-small dk-muted" style="margin: 8px 0 0; padding-left: 18px">
          <li v-for="(e, i) in graph.edges" :key="i">{{ e.from }} → {{ e.to }}{{ e.conditional ? ' (조건부)' : '' }}</li>
        </ul>
      </PxCard>
    </section>
    <section>
      <h2 class="dk-subtitle" style="margin: 8px 0">등록된 Tool {{ tools.length }}개</h2>
      <div class="grid-2">
        <PxCard v-for="t in tools" :key="t.name" small :tone="t.kind === 'external' ? 'lavender' : 'mint'">
          <div class="meta-row"><PxChip small>{{ kindLabel[t.kind] }}</PxChip><span class="dk-small dk-muted">{{ t.source }}</span></div>
          <h3 class="dk-subtitle dk-mono" style="font-size: 14px; margin: 6px 0">{{ t.name }}</h3>
          <p class="dk-small dk-ko" style="margin: 0 0 8px">{{ t.description }}</p>
          <details><summary class="dk-small">입력 스키마</summary><pre class="schema dk-selectable">{{ JSON.stringify(t.parameters, null, 1) }}</pre></details>
        </PxCard>
      </div>
    </section>
    <PxButton @click="router.push('/logs')">실행 로그 보기</PxButton>
  </div>
</template>

<style scoped>
.flow { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
.schema { font-family: var(--dk-font-mono); font-size: 11px; white-space: pre-wrap; margin: 6px 0 0; }
</style>
