<script setup>
import { computed } from 'vue'

/** 실행 과정 시각화 (F3019): 단계·Tool 호출 이력을 순서대로, 재계획 지점은 구분해서 보여 준다. */
const props = defineProps({ steps: { type: Array, default: () => [] }, verdict: { type: Object, default: null }, meta: { type: Object, default: null } })

const STEP_LABEL = { analyze: '요청 분석', plan: '계획 수립', execute: 'Tool 실행', judge: '제약 판단', replan: '재계획', respond: '응답 생성' }
const rows = computed(() => {
  const out = []
  for (const e of props.steps) {
    const p = e.payload || {}
    if (e.type === 'step_start') out.push({ k: 'step', seq: e.seq, text: STEP_LABEL[p.step] || p.step, sub: p.step === 'execute' && p.replans ? `재계획 ${p.replans}회 이후` : '' })
    else if (e.type === 'step_end' && p.step === 'judge') out.push({ k: 'judge', seq: e.seq, text: `판단: ${({ ok: '충족', infeasible: '시간 부족', limit: '재계획 상한 도달', hold: '보류(확인 불가)', clarify: '되묻기', done: '완료', reduce: '요청대로 줄이기', blocked: '고정 미션만 남음', no_session: '회차 없음', none: '남은 미션 없음' })[p.status] || p.status}`, sub: p.formula || '' })
    else if (e.type === 'llm_decision') out.push({ k: 'llm', seq: e.seq, text: `${p.decision === 'intent' ? '의도 분류' : 'Tool 선택'}: ${Array.isArray(p.value) ? p.value.join(' → ') : p.value}`, sub: `${p.source === 'llm' ? 'LLM' : '규칙'} · ${p.reason}` })
    else if (e.type === 'plan_created') out.push({ k: 'plan', seq: e.seq, text: `계획: ${(p.steps || []).join(' → ') || '(Tool 필요 없음)'}`, sub: `${p.source} · ${p.reason}` })
    else if (e.type === 'tool_request') out.push({ k: 'tool', seq: e.seq, text: p.tool, sub: `요청 ${p.attempt > 1 ? `(재시도 ${p.attempt}회차)` : ''}` })
    else if (e.type === 'tool_result') out.push({ k: p.ok ? 'ok' : 'fail', seq: e.seq, text: `${p.tool} ${p.ok ? '성공' : '실패'}${p.cached ? ' (재사용)' : ''}`, sub: `${p.summary || ''}${p.elapsed_ms != null && !p.cached ? ` · ${p.elapsed_ms}ms` : ''}${p.demo ? ' · 예시' : ''}` })
    else if (e.type === 'replan') out.push({ k: 'replan', seq: e.seq, text: p.n ? `재계획 ${p.n}회` : '요청에 따라 미션 줄이기', sub: p.reason || '' })
    else if (e.type === 'worker_decision') out.push({ k: 'llm', seq: e.seq, text: `Worker 판단: ${p.action}`, sub: `${p.source} · ${p.reason}` })
    else if (e.type === 'agent_message') out.push({ k: 'msg', seq: e.seq, text: `${p.sender} → ${p.to}: ${p.kind}`, sub: p.reason || (p.findings || []).join(', ') || '' })
  }
  return out
})
const vtxt = computed(() => ({ ok: '정상', anomaly: '이상 징후', undeterminable: '판정 불가' })[props.verdict?.verdict?.status] || '')
</script>

<template>
  <div class="tl">
    <div v-if="verdict" class="tl__verdict" :class="`tl__verdict--${verdict.verdict.status}`">
      <b class="dk-pixel">로깅 Agent 판정: {{ vtxt }}</b>
      <ul v-if="verdict.verdict.findings?.length"><li v-for="(f, i) in verdict.verdict.findings" :key="i" class="dk-ko">{{ f.message }}</li></ul>
      <p v-if="verdict.diagnosis" class="dk-small dk-ko" style="margin: 4px 0 0"><b>진단(별도)</b> {{ verdict.diagnosis.text || verdict.diagnosis.reason }}</p>
    </div>
    <div v-if="meta" class="meta-row dk-small" style="margin-bottom: 8px">
      <PxChip small>{{ meta.mode === 'pw' ? 'Planner·Worker' : '단일 흐름' }}</PxChip>
      <PxChip small>Tool {{ meta.tool_calls }}회</PxChip>
      <PxChip small>LLM {{ meta.llm_calls }}회</PxChip>
      <PxChip v-if="meta.reused_results" small>재사용 {{ meta.reused_results }}</PxChip>
      <PxChip small>{{ meta.elapsed_ms }}ms</PxChip>
    </div>
    <ol class="tl__list">
      <li v-for="r in rows" :key="r.seq" class="tl__item" :class="`tl__item--${r.k}`">
        <i class="tl__dot" />
        <div class="dk-ko"><div class="tl__text">{{ r.text }}</div><div v-if="r.sub" class="tl__sub">{{ r.sub }}</div></div>
      </li>
    </ol>
    <p v-if="!rows.length" class="dk-muted dk-small">기록이 없어요.</p>
  </div>
</template>

<style scoped>
.tl__list { list-style: none; margin: 0; padding: 0 0 0 6px; border-left: 3px solid var(--dk-line); }
.tl__item { position: relative; display: flex; gap: 10px; padding: 5px 0 5px 14px; }
.tl__dot { position: absolute; left: -9px; top: 12px; width: 12px; height: 12px; background: var(--dk-paper); border: 3px solid var(--dk-line); }
.tl__text { font-size: 13.5px; font-weight: 600; }
.tl__sub { font-size: 12px; color: var(--dk-ink-soft); }
.tl__item--step .tl__text { font-family: var(--dk-font-pixel); font-weight: 400; font-size: 14px; }
.tl__item--step .tl__dot { background: var(--dk-ink); }
.tl__item--ok .tl__dot { background: var(--dk-leaf); } .tl__item--fail .tl__dot { background: var(--dk-danger); }
.tl__item--tool .tl__dot { background: var(--dk-star); }
.tl__item--llm .tl__dot { background: #9b86ff; }
.tl__item--replan { background: color-mix(in srgb, var(--dk-tomato) 16%, transparent); margin-left: -4px; padding-left: 18px; }
.tl__item--replan .tl__dot { background: var(--dk-tomato); left: -5px; }
.tl__item--replan .tl__text::before { content: '↻ '; color: var(--dk-tomato); }
.tl__item--judge .tl__dot { background: var(--dk-heart); }
.tl__verdict { border: 3px solid var(--dk-line); padding: 8px 10px; margin-bottom: 10px; background: var(--dk-mint); font-size: 13px; }
.tl__verdict ul { margin: 4px 0 0; padding-left: 18px; }
.tl__verdict--anomaly { background: var(--dk-coral); } .tl__verdict--undeterminable { background: var(--dk-yellow); }
</style>
