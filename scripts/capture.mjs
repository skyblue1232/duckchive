#!/usr/bin/env node
/**
 * 앱 화면 캡처 (README·사용 설명서용). 의존성 없음 — 설치된 Chrome/Edge 를 headless 로 띄우고 DevTools Protocol 로 조작한다.
 *
 *   세 서버를 띄운 뒤:  pnpm dev:api · pnpm dev:core · pnpm dev
 *   pnpm capture                 → docs/screenshots/*.png (모바일 390×844 @1.5x)
 *   pnpm capture -- home chat    → 일부만
 *
 * 시드 회원(tomaduck / duckduck)으로 로그인한 상태로 찍는다. 토큰은 core-api 에서 받는다.
 */
import { mkdirSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { openBrowser, sleep } from './lib/browser.mjs'

const WEB = process.env.CAPTURE_WEB || 'http://localhost:5173'
const OUT = resolve(process.env.CAPTURE_OUT || 'docs/screenshots')
const DEVICE = 'capture-device-0001'

async function api(method, path, body, token) {
  const headers = { 'Content-Type': 'application/json', 'X-Device-Id': DEVICE }
  if (token) headers.Authorization = `Bearer ${token}`
  const r = await fetch(WEB + '/api' + path, { method, headers, body: body ? JSON.stringify(body) : undefined })
  const text = await r.text()
  return { status: r.status, json: text ? JSON.parse(text) : null }
}

async function main() {
  const only = process.argv.slice(2).filter((a) => a !== '--')

  // 1) 데이터 준비: 로그인 토큰 + 성덕 카드용 완주 일정
  const login = await api('POST', '/auth/login', { username: 'tomaduck', password: 'duckduck' })
  if (login.status !== 200) throw new Error('로그인 실패 — core-api 가 떠 있고 시드가 들어갔는지 확인하세요: ' + login.status)
  const token = login.json.token
  const courses = (await api('GET', '/courses', null, token)).json.courses
  const course = courses.find((c) => (c.missions?.length || c.mission_count || 0) >= 2) || courses[0]
  const today = new Date().toISOString().slice(0, 10)
  // 여러 번 돌려도 일정이 쌓이지 않게: 같은 코스 일정이 있으면 하나만 남기고 다시 쓴다
  const mine = ((await api('GET', '/plans', null, token)).json?.plans || []).filter((p) => p.course_id === course.id)
  for (const extra of mine.slice(1)) await api('DELETE', `/plans/${extra.id}`, null, token)
  const plan = mine[0]
    ? (await api('GET', `/plans/${mine[0].id}`, null, token)).json?.plan
    : (await api('POST', '/plans', { course_id: course.id, visit_date: today, start_time: '13:00', end_time: '16:00' }, token)).json?.plan
  if (plan) {
    for (const m of plan.missions || []) {
      await api('PATCH', `/plans/${plan.id}/missions/${m.id}`, { done: true, note: '해냈다!' }, token)
    }
  }
  const challenge = (await api('GET', '/community/posts?board=challenge', null, token)).json.posts[0]

  const shots = [
    ['m-home', '/'],
    ['m-dex', '/dex'],
    ['m-course', `/course/${course.id}`],
    ['m-chat', '/chat'],
    ['m-plans', '/plans'],
    ['m-plan', plan ? `/plans/${plan.id}` : '/plans'],
    ['m-me', '/me'],
    ['m-community', '/community'],
    ['m-post-challenge', `/community/p/${challenge.id}`],
    ['m-popular', '/community/popular'],
    ['m-write', '/community/write?board=challenge'],
    ['m-dm', '/messages'],
  ].filter(([name]) => !only.length || only.some((o) => name.includes(o)))

  // 2) 브라우저
  const cdp = await openBrowser()
  await cdp.send('Emulation.setDeviceMetricsOverride', { width: Number(process.env.CAPTURE_WIDTH || 390), height: 844, deviceScaleFactor: 1.5, mobile: true })

  // 3) 로그인 상태 심기
  await cdp.send('Page.navigate', { url: WEB + '/' })
  await sleep(1500)
  await cdp.eval(`localStorage.setItem('duckchive:token', ${JSON.stringify(token)});
    localStorage.setItem('duckchive:device', ${JSON.stringify(DEVICE)}); true`)

  mkdirSync(OUT, { recursive: true })
  for (const [name, path] of shots) {
    const png = await cdp.shoot(WEB + path, { wait: 2200 })
    writeFileSync(join(OUT, name + '.png'), png)
    console.log('captured', name, path)
  }
  await cdp.close()
}

main().catch((e) => {
  console.error(e.message)
  process.exit(1)
})
