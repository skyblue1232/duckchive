#!/usr/bin/env node
/**
 * README 용 이미지 4장을 덕카이브 디자인(크림 도트 배경 · 네이비 굵은 테두리 · 파스텔 카드 · 픽셀 토마)으로 그린다.
 *
 *   pnpm docs:images            → docs/images/hero.png · manual.png · architecture.png · ops-results.png
 *   pnpm docs:images -- manual  → 일부만
 *
 * 재료: docs/screenshots/*.png (pnpm capture), docs/ops/results/*.json (core-api 테스트가 남긴 측정값).
 * 색·스프라이트는 @duckchive/design 의 것을 그대로 쓴다. 의존성 없음 — headless Chrome/Edge 로 렌더.
 */
import { mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
import { SPRITES, PALETTE } from '../packages/design/src/sprites.js'
import { openBrowser } from './lib/browser.mjs'

const ROOT = resolve('.')
const OUT = join(ROOT, 'docs/images')
const url = (p) => pathToFileURL(join(ROOT, p)).href
const json = (p) => JSON.parse(readFileSync(join(ROOT, p), 'utf8'))

// ───────── 디자인 토큰 (packages/design/src/styles/tokens.css 와 같은 값)
const C = {
  cream: '#fff4e5', dot: '#f2dfc4', ink: '#2a2340', soft: '#5b5478',
  pink: '#ffd3e3', yellow: '#fff0a8', mint: '#cff3de', lavender: '#e1d9ff', coral: '#ffd0ca',
  tomato: '#ff5b4a',
  // 차트 시리즈 2색 — dataviz validator 통과(흰 카드 위, CVD ΔE 24.7)
  bad: '#e8483a', good: '#5b4bc4',
}

/** 픽셀 스프라이트 → SVG (문자 1개 = 픽셀 1개). */
function sprite(name, px = 8, color = C.ink) {
  const rows = SPRITES[name]
  const w = Math.max(...rows.map((r) => r.length))
  let rects = ''
  rows.forEach((row, y) => [...row].forEach((ch, x) => {
    if (ch === '.') return
    let fill = ch === 'c' ? color : PALETTE[ch]
    if (fill.startsWith('var(')) fill = C.ink
    rects += `<rect x="${x}" y="${y}" width="1.02" height="1.02" fill="${fill}"/>`
  }))
  return `<svg class="px" width="${w * px}" height="${rows.length * px}" viewBox="0 0 ${w} ${rows.length}" shape-rendering="crispEdges">${rects}</svg>`
}

const BASE_CSS = `
@font-face { font-family: Galmuri11; src: url(${url('node_modules/.pnpm/galmuri@2.40.3/node_modules/galmuri/dist/Galmuri11.woff2')}); }
@font-face { font-family: Galmuri11; font-weight: 700; src: url(${url('node_modules/.pnpm/galmuri@2.40.3/node_modules/galmuri/dist/Galmuri11-Bold.woff2')}); }
@font-face { font-family: Pretendard; font-weight: 400; src: url(${url('node_modules/.pnpm/pretendard@1.3.9/node_modules/pretendard/dist/web/static/woff2/Pretendard-Regular.woff2')}); }
@font-face { font-family: Pretendard; font-weight: 700; src: url(${url('node_modules/.pnpm/pretendard@1.3.9/node_modules/pretendard/dist/web/static/woff2/Pretendard-Bold.woff2')}); }
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { width: var(--w); }
body {
  font-family: Pretendard, sans-serif; color: ${C.ink}; padding: 44px 48px 48px;
  background: ${C.cream} radial-gradient(${C.dot} 2.2px, transparent 2.4px) 0 0 / 22px 22px;
}
.px { display: block; image-rendering: pixelated; }
.g { font-family: Galmuri11, monospace; }
.card { background: #fff; border: 3px solid ${C.ink}; box-shadow: 6px 6px 0 ${C.ink}; }
.chip { display: inline-flex; align-items: center; gap: 6px; border: 2px solid ${C.ink}; padding: 3px 10px; font-family: Galmuri11; font-size: 14px; background: #fff; }
.bubble { position: relative; background: #fff; border: 3px solid ${C.ink}; box-shadow: 4px 4px 0 ${C.ink}; padding: 10px 16px; font-family: Galmuri11; font-size: 18px; }
.bubble::after { content: ''; position: absolute; left: 50%; bottom: -10px; width: 14px; height: 14px; background: #fff; border-right: 3px solid ${C.ink}; border-bottom: 3px solid ${C.ink}; transform: translateX(-50%) rotate(45deg); }
.eyebrow { font-family: Galmuri11; font-size: 15px; letter-spacing: .12em; color: ${C.soft}; }
h1 { font-family: Galmuri11; font-weight: 700; font-size: 52px; line-height: 1.1; text-shadow: 4px 4px 0 ${C.pink}; }
`

const page = (width, css, body) => `<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8">
<style>:root{--w:${width}px}${BASE_CSS}${css}</style></head><body>${body}</body></html>`

// ───────────────────────────────────────── 0) README 첫 배너
function hero() {
  const css = `
  body { padding: 40px 56px; }
  .wrap { display: flex; align-items: center; justify-content: space-between; }
  h1 { font-size: 92px; text-shadow: 6px 6px 0 ${C.pink}; margin: 6px 0 14px; }
  .tag { font-size: 30px; font-family: Galmuri11; }
  .sub { font-size: 19px; color: ${C.soft}; margin-top: 10px; }
  .chips { display: flex; gap: 14px; margin-top: 26px; }
  .chips .chip { font-size: 18px; padding: 8px 16px; border-width: 3px; box-shadow: 4px 4px 0 ${C.ink}; }
  .right { position: relative; width: 340px; height: 300px; }
  .right .bubble { position: absolute; left: 70px; top: 0; font-size: 20px; }
  .right .t { position: absolute; left: 92px; top: 74px; }
  .right .h { position: absolute; left: 6px; top: 150px; }
  .right .s { position: absolute; right: 4px; top: 196px; }
  .right .n { position: absolute; right: 22px; top: 70px; }
  `
  const body = `<div class="wrap">
    <div>
      <div class="eyebrow">K-CULTURE DEOKJIL ARCHIVE</div>
      <h1>덕카이브</h1>
      <div class="tag">덕질을 잘하면, 성덕이 된다.</div>
      <div class="sub">덕질을 코스 · 미션으로 바꿔 기록하고, 자랑하고, 퍼뜨리는 모바일 웹앱</div>
      <div class="chips">
        <span class="chip" style="background:${C.pink}">${sprite('pinColor', 2)} 투어</span>
        <span class="chip" style="background:${C.mint}">${sprite('mountain', 2)} 챌린지</span>
        <span class="chip" style="background:${C.yellow}">${sprite('flag', 2)} 코스</span>
        <span class="chip" style="background:${C.coral}">${sprite('heart', 2)} 덕꾸</span>
        <span class="chip" style="background:${C.lavender}">${sprite('chat', 2)} AI 토마</span>
      </div>
    </div>
    <div class="right">
      <div class="bubble">오늘도 덕질 완료!</div>
      <div class="t">${sprite('tomatoWink', 13)}</div>
      <div class="h">${sprite('heart', 5)}</div>
      <div class="s">${sprite('star', 5)}</div>
      <div class="n">${sprite('note', 4)}</div>
    </div>
  </div>`
  return page(1200, css, body)
}

// ───────────────────────────────────────── 1) 사용 설명서
function manual() {
  const steps = [
    ['m-dex', C.pink, '도감에서 코스 고르기', '투어 · 챌린지 · 코스 · 덕꾸. 누군가 만든 덕질 코스를 골라요.', 'book'],
    ['m-course', C.yellow, '미션 보고 나도 도전', '코스마다 미션이 순서대로. 마음에 들면 [나도 도전]!', 'flag'],
    ['m-chat', C.mint, '토마에게 물어보기', 'AI 토마가 동선 · 시간 · 근처 맛집까지 같이 짜 줘요.', 'chat'],
    ['m-plan', C.lavender, '현장에서 미션 체크', '일정에 담고, 가서 하나씩 체크. 내가 정한 미션도 추가!', 'check'],
    ['m-me', C.coral, '성덕 카드 받기', '다 해내면 성덕 카드가 쌓여요. 여기가 자랑하는 곳.', 'star'],
    ['m-community', C.pink, '커뮤니티에 퍼뜨리기', '코스를 공유하고 챌린지에 같이 참여해요. 쪽지는 실시간!', 'users'],
  ]
  const css = `
  header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 36px; }
  header p { font-size: 20px; margin-top: 12px; }
  .mascot { display: flex; flex-direction: column; align-items: center; gap: 18px; margin-right: 24px; }
  .grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 34px 30px; }
  .step { display: flex; flex-direction: column; }
  .step .top { display: flex; align-items: center; gap: 12px; padding: 14px 16px; border-bottom: 3px solid ${C.ink}; }
  .num { width: 44px; height: 44px; flex: none; display: grid; place-items: center; background: ${C.ink}; color: #fff;
         font-family: Galmuri11; font-weight: 700; font-size: 24px; box-shadow: 3px 3px 0 ${C.tomato}; }
  .step h3 { font-family: Galmuri11; font-weight: 700; font-size: 21px; }
  .step .desc { font-size: 15.5px; line-height: 1.5; color: ${C.soft}; padding: 12px 16px 0; min-height: 60px; }
  .shot { margin: 12px 16px 18px; border: 3px solid ${C.ink}; border-radius: 18px; overflow: hidden; height: 430px; background: ${C.cream}; }
  .shot img { width: 100%; display: block; }
  .banner { margin-top: 44px; display: flex; align-items: center; gap: 28px; padding: 24px 32px; background: ${C.ink}; color: #fff;
            box-shadow: 6px 6px 0 ${C.tomato}; }
  .banner strong { font-family: Galmuri11; font-weight: 700; font-size: 30px; }
  .banner span { display: block; margin-top: 6px; font-family: Galmuri11; font-size: 16px; color: ${C.yellow}; }
  .banner .icons { display: flex; gap: 14px; margin-left: auto; align-items: center; }
  .banner .demo { font-family: Galmuri11; font-size: 15px; border: 2px solid #fff; padding: 8px 12px; line-height: 1.5; }
  `
  const body = `
  <header>
    <div>
      <div class="eyebrow">DUCKCHIVE · HOW TO USE</div>
      <h1>덕카이브 이용 가이드</h1>
      <p>코스를 고르고, 미션을 하고, 성덕 카드를 받는 <b>6단계</b></p>
    </div>
    <div class="mascot">
      <div class="bubble">토마랑 같이 성덕 되자!</div>
      ${sprite('tomatoWink', 9)}
    </div>
  </header>
  <div class="grid">
    ${steps.map(([shot, bg, title, desc, icon], i) => `
    <div class="card step">
      <div class="top" style="background:${bg}">
        <div class="num">${i + 1}</div><h3>${title}</h3>
        <div style="margin-left:auto">${sprite(icon, 3)}</div>
      </div>
      <p class="desc">${desc}</p>
      <div class="shot"><img src="${url(`docs/screenshots/${shot}.png`)}"></div>
    </div>`).join('')}
  </div>
  <div class="banner">
    ${sprite('tomato', 5)}
    <div><strong>덕질을 잘하면, 성덕이 된다.</strong><span>기록하고 · 자랑하고 · 퍼뜨리고</span></div>
    <div class="icons">${sprite('heart', 4)}${sprite('star', 4)}
      <div class="demo">데모 계정<br>tomaduck / duckduck</div></div>
  </div>`
  return page(1200, css, body)
}

// ───────────────────────────────────────── 2) 아키텍처
function architecture() {
  // 박스는 절대 좌표, 화살표는 같은 좌표계의 SVG 한 장으로 그린다.
  const css = `
  .stage { position: relative; width: 1424px; height: 720px; }
  .box { position: absolute; padding: 14px 16px; }
  .box h3 { font-family: Galmuri11; font-weight: 700; font-size: 21px; display: flex; align-items: center; gap: 10px; }
  .box .sub { font-size: 13.5px; color: ${C.soft}; margin: 4px 0 10px; }
  .box ul { list-style: none; display: flex; flex-direction: column; gap: 7px; }
  .box li { font-size: 14px; line-height: 1.35; padding: 6px 9px; background: #fff; border: 2px solid ${C.ink}; }
  .box li b { font-family: Galmuri11; font-weight: 700; }
  .tag { position: absolute; font-family: Galmuri11; font-size: 13px; background: ${C.cream}; padding: 2px 6px; color: ${C.ink}; white-space: nowrap; }
  .legend { display: flex; gap: 22px; font-size: 14px; color: ${C.soft}; margin-top: 18px; align-items: center; }
  .legend i { display: inline-block; width: 34px; height: 0; border-top: 3px solid ${C.ink}; vertical-align: middle; margin-right: 6px; }
  .legend i.d { border-top-style: dashed; }
  `
  const arrow = (d, dash = false) =>
    `<path d="${d}" fill="none" stroke="${C.ink}" stroke-width="3" ${dash ? 'stroke-dasharray="8 6"' : ''} marker-end="url(#ah)"/>`
  const body = `
  <div style="display:flex;align-items:flex-end;justify-content:space-between;margin-bottom:22px">
    <div><div class="eyebrow">DUCKCHIVE · ARCHITECTURE</div><h1>전체 구조</h1>
    <p style="font-size:18px;margin-top:10px">회원·커뮤니티·실시간은 <b>Spring core-api</b>, AI·코스는 <b>FastAPI agent</b>. 계약은 HTTP JSON 뿐.</p></div>
    ${sprite('tomato', 6)}
  </div>
  <div class="stage">
    <svg width="1424" height="720" style="position:absolute;inset:0">
      <defs><marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
        <path d="M0,0 L10,5 L0,10 z" fill="${C.ink}"/></marker></defs>
      ${arrow('M200,170 L258,170')}
      ${arrow('M496,120 L574,120')}
      ${arrow('M380,68 L380,16 L1230,16 L1230,36')}
      ${arrow('M892,290 L1054,290')}
      ${arrow('M734,458 L734,504')}
      ${arrow('M1230,324 L1230,504')}
      ${arrow('M300,508 C300,420 500,420 574,420', true)}
    </svg>

    <div class="card box" style="left:0;top:96px;width:200px;background:${C.pink}">
      <h3>${sprite('user', 3)} 브라우저</h3>
      <div class="sub">모바일 우선 PWA</div>
      <ul><li><b>Vue 3</b> + Vite</li><li>@duckchive/design<br>픽셀 디자인 시스템</li></ul>
    </div>

    <div class="card box" style="left:262px;top:70px;width:234px;background:${C.yellow}">
      <h3>${sprite('share', 3)} 라우터</h3>
      <div class="sub">Vite proxy (dev) · Nginx (compose)</div>
      <ul>
        <li><b>/api/auth · community<br>· messages · ws</b><br>→ core-api :8080</li>
        <li><b>/api/*</b> 나머지<br>→ agent-api :8000</li>
        <li><b>/internal/*</b> 외부 차단</li>
      </ul>
    </div>

    <div class="card box" style="left:578px;top:40px;width:312px;background:${C.lavender}">
      <h3>${sprite('bolt', 3)} core-api</h3>
      <div class="sub">Spring Boot 4.2 · Java 21</div>
      <ul>
        <li><b>JWT HS256</b> · Spring Security (stateless)</li>
        <li><b>쓰기</b> JPA · <b>읽기</b> JdbcClient 집계 쿼리<br>토글은 UPSERT, 수는 행 COUNT</li>
        <li><b>WebSocket</b> 허브 — 커밋 후(AFTER_COMMIT) 이벤트만 전송</li>
        <li><b>CourseCatalog</b> — 타임아웃 300/800ms<br>· Resilience4j 서킷 · Caffeine 캐시 + 24h stale</li>
        <li>Flyway · Actuator · Micrometer</li>
      </ul>
    </div>

    <div class="card box" style="left:1060px;top:40px;width:340px;background:${C.mint}">
      <h3>${sprite('chat', 3)} agent-api</h3>
      <div class="sub">FastAPI · LangGraph</div>
      <ul>
        <li><b>토마 에이전트</b> — 채팅 · 깊게 탐색(LangGraph)</li>
        <li>코스 · 일정 · 미션 · 도감</li>
        <li><b>/internal/courses</b> — X-Internal-Token,<br>배치 조회(최대 200)</li>
        <li>Spring JWT 를 같은 SECRET_KEY 로 검증</li>
      </ul>
    </div>
    <span class="tag" style="left:898px;top:214px">GET /internal/<br>courses<br>+ X-Request-Id</span>
    <span class="tag" style="left:560px;top:4px">/api/* 나머지 (코스 · 일정 · 토마)</span>

    <div class="card box" style="left:578px;top:510px;width:312px;background:#fff">
      <h3>${sprite('book', 3)} PostgreSQL</h3>
      <div class="sub">회원 · 글 · 댓글 · 반응 · 쪽지</div>
      <ul><li>복합 PK 로 중복 반응 차단<br>테스트는 임베디드 PG 로 실제 DB 검증</li></ul>
    </div>

    <div class="card box" style="left:1060px;top:510px;width:340px;background:#fff">
      <h3>${sprite('globe', 3)} 외부 API · 저장소</h3>
      <div class="sub">agent 만 접근</div>
      <ul><li>LLM(GMS) · KOPIS · Kakao · TMAP</li><li>SQLite — 코스 · 일정 · 대화</li></ul>
    </div>

    <div class="card box" style="left:0;top:510px;width:410px;background:${C.coral}">
      <h3>${sprite('eye', 3)} 관측</h3>
      <div class="sub">Prometheus → Grafana 대시보드</div>
      <ul>
        <li>/actuator/prometheus — p95 지연, 서킷 상태,<br>코스 캐시 hit/miss/stale, WS 접속 수</li>
        <li>X-Request-Id 를 로그 MDC 로 Spring ↔ FastAPI 추적</li>
      </ul>
    </div>
    <span class="tag" style="left:420px;top:452px">scrape<br>/actuator/prometheus</span>
  </div>
  <div class="legend"><span><i></i>요청 흐름</span><span><i class="d"></i>메트릭 수집</span>
    <span>· 코스 서버가 죽어도 커뮤니티는 캐시/대체 카드로 응답 (서킷 OPEN 시 0ms)</span></div>`
  return page(1520, css, body)
}

// ───────────────────────────────────────── 3) 운영 검증 결과
function opsResults() {
  const cc = json('docs/ops/results/concurrency.json')
  const rs = json('docs/ops/results/resilience.json')
  const prot = rs.protected.calls
  const unprot = rs.unprotected.calls

  // A. 동시성 — 가로 막대 (최종 반영 수 / 기대값)
  const hbar = (label, value, max, color, note) => {
    const W = 330
    const w = Math.max(4, (value / max) * W)
    return `<div class="hb"><div class="hl">${label}</div>
      <svg width="${W + 4}" height="30"><rect x="0" y="3" width="${W}" height="24" rx="4" fill="#f4eee6"/>
      <rect x="0" y="3" width="${w}" height="24" rx="4" fill="${color}"/></svg>
      <div class="hv"><b>${value}</b> / ${max}<span>${note}</span></div></div>`
  }

  // B. 지연 — 호출 순번별 응답 시간 (같은 y축, 두 시리즈)
  const W = 620, H = 260, L = 56, B = 34, T = 14
  const maxMs = 2200, n = 20
  const x = (i) => L + ((i - 0.5) / n) * (W - L - 10)
  const y = (ms) => T + (1 - ms / maxMs) * (H - T - B)
  const grid = [0, 500, 1000, 1500, 2000].map((v) =>
    `<line x1="${L}" x2="${W - 6}" y1="${y(v)}" y2="${y(v)}" stroke="#e9e1d6"/>
     <text x="${L - 8}" y="${y(v) + 4}" text-anchor="end" class="ax">${v}</text>`).join('')
  const bw = 9
  const bars = (calls, color, dx) => calls.map((c) =>
    `<rect x="${x(c.i) + dx}" y="${y(Math.max(c.ms, 18))}" width="${bw}" height="${y(0) - y(Math.max(c.ms, 18))}" rx="3" fill="${color}"/>`).join('')
  const openAt = prot.find((c) => c.state === 'OPEN')?.i ?? 4
  const xt = [1, 5, 10, 15, 20].map((i) => `<text x="${x(i)}" y="${H - 12}" text-anchor="middle" class="ax">${i}</text>`).join('')
  const latency = `<svg width="${W}" height="${H}">
    ${grid}${xt}
    <text x="${W - 6}" y="${H}" text-anchor="end" class="ax">호출 순번 →</text>
    <text x="${L - 8}" y="8" text-anchor="end" class="ax">ms</text>
    <line x1="${L}" x2="${W - 6}" y1="${y(800)}" y2="${y(800)}" stroke="${C.soft}" stroke-width="1" stroke-dasharray="3 4"/>
    <line x1="${x(openAt + 0.5)}" x2="${x(openAt + 0.5)}" y1="${T}" y2="${y(0)}" stroke="${C.ink}" stroke-width="2" stroke-dasharray="5 4"/>
    <text x="${x(openAt + 0.5) + 16}" y="${y(300)}" class="anno">서킷 OPEN → 즉시 대체 응답 (0ms)</text>
    ${bars(unprot, C.bad, -bw - 1)}${bars(prot, C.good, 1)}
    <text x="${x(openAt + 0.5) + 10}" y="${y(2000) + 5}" class="lab">← 보호 없음: 매번 ≈ 2,000ms 대기</text>
    <text x="${x(openAt + 0.5) + 10}" y="${y(800) - 8}" class="lab">← 타임아웃 800ms 에서 끊고 대체 응답</text>
    <line x1="${L}" x2="${W - 6}" y1="${y(0)}" y2="${y(0)}" stroke="${C.ink}" stroke-width="1.5"/>
  </svg>`

  // C. 복구 타임라인 — 상태 띠
  const rec = rs.recovery
  const tMax = Math.max(...rec.map((r) => r.t_ms)) + 1400
  const RW = 560
  const tx = (t) => (t / tMax) * RW
  const half = rec.find((r) => r.state === 'HALF_OPEN')?.t_ms ?? 5000
  const closed = rec.find((r) => r.state === 'CLOSED')?.t_ms ?? 5500
  const strip = `<svg width="${RW + 10}" height="92">
    <rect x="0" y="10" width="${tx(half) - 2}" height="34" rx="4" fill="${C.coral}" stroke="${C.ink}" stroke-width="2"/>
    <rect x="${tx(half)}" y="10" width="${tx(closed) - tx(half) - 2}" height="34" rx="4" fill="${C.yellow}" stroke="${C.ink}" stroke-width="2"/>
    <rect x="${tx(closed)}" y="10" width="${RW - tx(closed)}" height="34" rx="4" fill="${C.mint}" stroke="${C.ink}" stroke-width="2"/>
    <text x="12" y="33" class="st">OPEN · 원격 호출 차단, 캐시/대체 카드</text>
    <text x="${tx(closed) + 8}" y="33" class="st">CLOSED</text>
    ${rec.map((r) => `<circle cx="${tx(r.t_ms)}" cy="58" r="4" fill="${C.ink}"/>`).join('')}
    <text x="${tx(half)}" y="82" text-anchor="middle" class="ax">${(half / 1000).toFixed(1)}s HALF_OPEN 시험 호출</text>
    <text x="0" y="82" class="ax">0s</text>
  </svg>`

  const css = `
  .top { display: flex; align-items: flex-end; justify-content: space-between; margin-bottom: 26px; }
  .tiles { display: grid; grid-template-columns: repeat(4, 1fr); gap: 22px; margin-bottom: 30px; }
  .tile { padding: 16px 18px; }
  .tile .k { font-family: Galmuri11; font-size: 14px; color: ${C.soft}; }
  .tile .v { font-family: Galmuri11; font-weight: 700; font-size: 40px; margin-top: 6px; }
  .tile .s { font-size: 13.5px; color: ${C.soft}; margin-top: 2px; }
  .row { display: grid; grid-template-columns: 1fr 1fr; gap: 26px; }
  .panel { padding: 20px 22px 18px; }
  .panel h2 { font-family: Galmuri11; font-weight: 700; font-size: 22px; display: flex; gap: 10px; align-items: center; }
  .panel .q { font-size: 14.5px; color: ${C.soft}; margin: 6px 0 16px; line-height: 1.5; }
  .hb { display: grid; grid-template-columns: 170px auto 1fr; align-items: center; gap: 12px; margin: 10px 0; }
  .hl { font-size: 14.5px; font-weight: 700; }
  .hv { font-size: 14px; white-space: nowrap; } .hv b { font-family: Galmuri11; font-size: 18px; }
  .hv span { display: block; color: ${C.soft}; font-size: 12.5px; }
  .why { margin-top: 26px; background: ${C.cream}; border: 2px solid ${C.ink}; padding: 14px 16px; font-size: 14px; line-height: 1.7; }
  .why > b { font-family: Galmuri11; font-size: 15px; }
  .sep { border-top: 2px dashed #d9cfc2; margin: 14px 0 6px; }
  .legend { display: flex; gap: 18px; font-size: 14px; margin-bottom: 6px; }
  .legend i { display: inline-block; width: 14px; height: 14px; border-radius: 3px; vertical-align: -2px; margin-right: 6px; }
  .ax { font-size: 12px; fill: ${C.soft}; font-family: Pretendard; }
  .lab { font-size: 13px; fill: ${C.ink}; font-family: Pretendard; font-weight: 700; }
  .anno { font-size: 13px; fill: ${C.ink}; font-family: Galmuri11; }
  .st { font-size: 13.5px; fill: ${C.ink}; font-family: Galmuri11; }
  .foot { margin-top: 22px; font-size: 13.5px; color: ${C.soft}; line-height: 1.6; }
  .foot code { font-family: Galmuri11; background: #fff; border: 1.5px solid ${C.ink}; padding: 0 5px; }
  `
  const hits = rs.protected.agent_hits
  const body = `
  <div class="top">
    <div><div class="eyebrow">DUCKCHIVE · OPS VERIFICATION</div><h1>운영 검증 결과</h1>
    <p style="font-size:18px;margin-top:10px">배포 대신 <b>실제 PostgreSQL · 실제 HTTP</b> 위에서 장애와 동시성을 재현해 측정했어요.</p></div>
    ${sprite('tomatoWink', 6)}
  </div>
  <div class="tiles">
    <div class="card tile" style="background:${C.lavender}"><div class="k">core-api 통합 테스트</div><div class="v">25 / 25</div><div class="s">임베디드 PG · 실제 HTTP · WebSocket</div></div>
    <div class="card tile" style="background:${C.mint}"><div class="k">agent-api pytest</div><div class="v">92 / 92</div><div class="s">기존 89 + 연동 계약 3</div></div>
    <div class="card tile" style="background:${C.yellow}"><div class="k">동시 좋아요 100건</div><div class="v">${cc.service_likes.final} / ${cc.service_likes.expected}</div><div class="s">유실 0 · 오류 ${cc.service_likes.errors}</div></div>
    <div class="card tile" style="background:${C.pink}"><div class="k">코스 서버 장애 20회</div><div class="v">${hits} / 20</div><div class="s">실제로 원격까지 간 호출 (나머지 차단)</div></div>
  </div>
  <div class="row">
    <div class="card panel">
      <h2>${sprite('heart', 3)} 동시성 — 같은 글에 동시에 몰리면?</h2>
      <p class="q">100명이 동시에 좋아요. 읽고-더하고-쓰는 카운터 컬럼은 덮어쓰기로 사라지고,<br>
      <b>행 단위 UPSERT + COUNT</b> 로 바꾼 서비스는 한 건도 잃지 않아요.</p>
      <div class="legend"><span><i style="background:${C.bad}"></i>단순 구현</span><span><i style="background:${C.good}"></i>덕카이브 서비스</span></div>
      ${hbar('카운터 컬럼 증가', cc.naive_counter.final, cc.naive_counter.expected, C.bad, `${cc.naive_counter.expected - cc.naive_counter.final}건 유실`)}
      ${hbar('UPSERT + COUNT', cc.service_likes.final, cc.service_likes.expected, C.good, '유실 0')}
      <div class="sep"></div>
      <p class="q" style="margin-bottom:6px">같은 사람이 좋아요 버튼을 ${cc.naive_toggle.requests}번 연타 — 실패한 요청 수</p>
      ${hbar('확인 후 INSERT', cc.naive_toggle.errors, cc.naive_toggle.requests, C.bad, 'PK 충돌 500')}
      ${hbar('DELETE→ON CONFLICT', cc.service_toggle.errors, cc.service_toggle.requests, C.good, `오류 0 · 최종 상태 일관`)}
      <div class="why">
        <b>왜 이렇게 했나</b>
        <p>· 반응을 카운터 컬럼이 아니라 <b>(글, 사람) 복합 PK 행</b>으로 저장 → 수는 COUNT 로 계산</p>
        <p>· 토글은 <b>DELETE → INSERT … ON CONFLICT DO NOTHING</b> — 락 없이 경쟁 상태 제거</p>
        <p>· 실시간 알림은 <b>커밋 후(AFTER_COMMIT)</b>에만 보내 롤백된 이벤트가 새지 않게</p>
      </div>
    </div>
    <div class="card panel">
      <h2>${sprite('warn', 3)} 장애 격리 — 코스 서버가 느려지면?</h2>
      <p class="q">agent 응답을 ${rs.protected.delay_ms}ms 로 지연시키고 커뮤니티 목록을 연속 호출.<br>
      보호 장치(타임아웃 · 서킷 · stale 캐시)가 있으면 4번 만에 끊고 즉시 응답해요.</p>
      <div class="legend"><span><i style="background:${C.bad}"></i>보호 없음</span><span><i style="background:${C.good}"></i>타임아웃 + 서킷브레이커</span></div>
      ${latency}
      <div class="sep"></div>
      <p class="q" style="margin:6px 0 4px">회복 — 5초 뒤 시험 호출이 성공하면 자동으로 닫혀요</p>
      ${strip}
    </div>
  </div>
  <p class="foot">재현: <code>cd core-api && ./gradlew test</code> → <code>build/ops-results/*.json</code> → <code>pnpm docs:images</code>.
  수치는 <code>docs/ops/results</code> 에 커밋된 실행 결과 그대로입니다 (로컬 Windows · JDK 24 · 임베디드 PostgreSQL 18).</p>`
  return page(1460, css, body)
}

async function main() {
  const only = process.argv.slice(2).filter((a) => a !== '--')
  const jobs = [['hero', hero, 1200], ['manual', manual, 1200], ['architecture', architecture, 1520], ['ops-results', opsResults, 1460]]
    .filter(([name]) => !only.length || only.includes(name))
  const tmp = join(tmpdir(), 'duckchive-docs-' + Date.now())
  mkdirSync(tmp, { recursive: true })
  mkdirSync(OUT, { recursive: true })
  const cdp = await openBrowser({ port: 9334 })
  try {
    for (const [name, build, width] of jobs) {
      const file = join(tmp, name + '.html')
      writeFileSync(file, build())
      await cdp.send('Emulation.setDeviceMetricsOverride', { width, height: 100, deviceScaleFactor: 1.5, mobile: false })
      const png = await cdp.shoot(pathToFileURL(file).href, { wait: 900, fullPage: true })
      writeFileSync(join(OUT, name + '.png'), png)
      console.log('rendered', `docs/images/${name}.png`)
    }
  } finally {
    await cdp.close()
    rmSync(tmp, { recursive: true, force: true })
  }
}

main().catch((e) => {
  console.error(e.message)
  process.exit(1)
})
