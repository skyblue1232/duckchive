<script setup>
import { computed } from 'vue'
import { devMode } from '../lib/devmode'

/**
 * 토마가 한 일 (F3019).
 * 사용자 화면: '공연 일정 찾기 → 이동 시간 계산 → 시간 맞춰 보기 → 코스 다시 짜기' 처럼 쉬운 말로 단계만 보여 준다.
 * 개발자 모드: Tool 이름·결과·재시도·LLM 판단·로깅 Agent 판정까지 전부 보여 준다.
 */
const props = defineProps({ steps: { type: Array, default: () => [] }, verdict: { type: Object, default: null }, meta: { type: Object, default: null } })

const TOOL = {
  kopis_search_performances: '공연 일정 찾기', kopis_get_performance_detail: '공연 회차·공연장 확인',
  kakao_search_places: '장소 위치 찾기', tmap_walk_route: '이동 시간 계산', notice_search: '주최 공지 확인',
  calendar_list_events: '내 일정과 겹치는지 확인', calendar_register_plan: '캘린더에 등록',
  tmap_transit_route: '버스·지하철 경로 찾기', kakao_category_search: '주변 장소 찾기',
}
const JUDGE = { ok: '모두 시간 안에 가능해요', infeasible: '시간이 조금 부족해요', limit: '더 줄이기 어려워요', hold: '확인이 필요한 곳이 있어요',
  clarify: '조건을 더 여쭤봐야 해요', done: '확인했어요', reduce: '요청대로 줄였어요', blocked: '꼭 갈 곳만 남았어요', no_session: '그날은 공연이 없어요', none: '남은 미션이 없어요' }

/** 사용자용: 같은 일이 이어지면 하나로 묶고(예: 이동 시간 계산 4구간), 실패는 '일부 못 가져옴'으로 */
const friendly = computed(() => {
  const out = []
  const push = (key, text, extra = {}) => {
    const last = out[out.length - 1]
    if (last && last.key === key) { last.count++; Object.assign(last, extra); return }
    out.push({ key, text, count: 1, state: 'done', ...extra })
  }
  for (const e of props.steps) {
    const p = e.payload || {}
    if (e.type === 'step_start' && p.step === 'analyze') push('analyze', '질문 이해하기')
    else if (e.type === 'tool_request') push(p.tool, TOOL[p.tool] || '정보 찾기')
    else if (e.type === 'tool_result' && !p.ok && !p.expected) push(p.tool, TOOL[p.tool] || '정보 찾기', { state: 'warn', note: '일부를 가져오지 못했어요' })
    else if (e.type === 'step_end' && p.step === 'judge') push('judge', '시간 맞춰 보기', { note: JUDGE[p.status] || '' })
    else if (e.type === 'replan' ) push('replan', p.n ? `코스 다시 짜기 (${p.n}번째)` : '요청대로 미션 줄이기', { state: 'redo' })
    else if (e.type === 'step_start' && p.step === 'respond') push('respond', '답변 정리하기')
  }
  return out
})
const seconds = computed(() => (props.meta?.elapsed_ms != null ? (props.meta.elapsed_ms / 1000).toFixed(1) : null))

// ---- 개발자 모드: 상세 이력 ----
const STEP_LABEL = { analyze: '요청 분석', plan: '계획 수립', execute: 'Tool 실행', judge: '제약 판단', replan: '재계획', respond: '응답 생성' }
const rows = computed(() => {
  const out = []
  for (const e of props.steps) {
    const p = e.payload || {}
    if (e.type === 'step_start') out.push({ k: 'step', seq: e.seq, text: STEP_LABEL[p.step] || p.step })
    else if (e.type === 'step_end' && p.step === 'judge') out.push({ k: 'judge', seq: e.seq, text: `판단: ${p.status}`, sub: p.formula || '' })
    else if (e.type === 'llm_decision') out.push({ k: 'llm', seq: e.seq, text: `${p.decision}: ${Array.isArray(p.value) ? p.value.join(' → ') : p.value}`, sub: `${p.source} · ${p.reason}` })
    else if (e.type === 'plan_created') out.push({ k: 'plan', seq: e.seq, text: `계획: ${(p.steps || []).join(' → ') || '(없음)'}`, sub: `${p.source} · ${p.reason}` })
    else if (e.type === 'tool_request') out.push({ k: 'tool', seq: e.seq, text: p.tool, sub: p.attempt > 1 ? `재시도 ${p.attempt}` : '' })
    else if (e.type === 'tool_result') out.push({ k: p.ok ? 'ok' : 'fail', seq: e.seq, text: `${p.tool} ${p.ok ? 'ok' : 'fail'}${p.cached ? ' (cache)' : ''}`, sub: `${p.summary || ''}${p.elapsed_ms != null && !p.cached ? ` · ${p.elapsed_ms}ms` : ''}` })
    else if (e.type === 'replan') out.push({ k: 'replan', seq: e.seq, text: `replan ${p.n || ''}`, sub: p.reason || '' })
    else if (e.type === 'worker_decision') out.push({ k: 'llm', seq: e.seq, text: `worker: ${p.action}`, sub: `${p.source} · ${p.reason}` })
    else if (e.type === 'agent_message') out.push({ k: 'msg', seq: e.seq, text: `${p.sender} → ${p.to}: ${p.kind}`, sub: p.reason || (p.findings || []).join(', ') || '' })
  }
  return out
})
</script>

<template>
  <div class="steps">
    <ol class="steps__list">
      <li v-for="(s, i) in friendly" :key="i" class="steps__row" :class="`steps__row--${s.state}`">
        <span class="steps__mark" aria-hidden="true"><PxIcon :name="s.state === 'warn' ? 'warn' : s.state === 'redo' ? 'bolt' : 'check'" :size="11" /></span>
        <span class="steps__text dk-ko">{{ s.text }}<small v-if="s.count > 1 && s.key !== 'replan'" class="dk-muted"> · {{ s.count }}곳</small></span>
        <span v-if="s.note" class="steps__note dk-small dk-ko">{{ s.note }}</span>
      </li>
    </ol>
    <p v-if="!friendly.length" class="dk-muted dk-small">아직 기록이 없어요.</p>
    <p v-else-if="seconds" class="dk-small dk-muted steps__time">{{ seconds }}초 걸렸어요</p>

    <details v-if="devMode" class="steps__dev">
      <summary class="dk-small dk-pixel">개발자 · 상세 실행 이력</summary>
      <div v-if="verdict" class="steps__verdict dk-small">로깅 Agent: <b>{{ verdict.verdict.status }}</b>
        <ul v-if="verdict.verdict.findings?.length"><li v-for="(f, i) in verdict.verdict.findings" :key="i">{{ f.code }} · {{ f.message }}</li></ul>
        <div v-if="verdict.diagnosis">진단: {{ verdict.diagnosis.text || verdict.diagnosis.reason }}</div>
      </div>
      <div v-if="meta" class="dk-small dk-mono">mode={{ meta.mode }} tool={{ meta.tool_calls }} llm={{ meta.llm_calls }} reused={{ meta.reused_results }} {{ meta.elapsed_ms }}ms</div>
      <ol class="steps__raw dk-small">
        <li v-for="r in rows" :key="r.seq" :class="`raw--${r.k}`"><b>{{ r.text }}</b><span v-if="r.sub"> — {{ r.sub }}</span></li>
      </ol>
    </details>
  </div>
</template>

<style scoped>
.steps__list { list-style: none; margin: 0; padding: 0; border: 3px solid var(--dk-line); background: var(--dk-paper); }
.steps__row { display: grid; grid-template-columns: 22px 1fr; gap: 2px 10px; align-items: center; padding: 10px 12px; }
.steps__row + .steps__row { border-top: 2px dashed var(--dk-cream-dot); }
.steps__mark { width: 22px; height: 22px; display: grid; place-items: center; background: var(--dk-ink); color: var(--dk-paper); grid-row: span 2; align-self: start; }
.steps__row--warn .steps__mark { background: var(--dk-paper); color: var(--dk-ink); border: 2px solid var(--dk-line); }
.steps__row--redo .steps__mark { background: var(--dk-tomato); color: #fff; }
.steps__text { font-size: 14px; font-weight: 600; }
.steps__note { grid-column: 2; color: var(--dk-ink-soft); }
.steps__time { margin: 8px 2px 0; text-align: right; }
.steps__dev { margin-top: 12px; border: 2px dashed var(--dk-line); padding: 6px 10px; background: var(--dk-cream); }
.steps__dev summary { cursor: pointer; }
.steps__verdict ul { margin: 2px 0; padding-left: 16px; }
.steps__raw { margin: 6px 0 0; padding-left: 18px; display: grid; gap: 2px; word-break: break-all; }
.raw--fail { color: var(--dk-danger); } .raw--replan { color: var(--dk-tomato); }
</style>
