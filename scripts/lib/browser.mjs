/**
 * 의존성 없는 headless 브라우저 헬퍼 — 설치된 Chrome/Edge 를 띄우고 DevTools Protocol 로 조작한다.
 * capture.mjs(앱 화면)와 docs-images.mjs(문서 이미지)가 같이 쓴다. Node 22+ 내장 WebSocket 사용.
 */
import { spawn } from 'node:child_process'
import { existsSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const BROWSERS = [
  process.env.CHROME_PATH,
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium',
].filter(Boolean)

export const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

export class Cdp {
  constructor(ws) {
    this.ws = ws
    this.id = 0
    this.waiting = new Map()
    ws.addEventListener('message', (e) => {
      const m = JSON.parse(e.data)
      if (m.id && this.waiting.has(m.id)) {
        this.waiting.get(m.id)(m)
        this.waiting.delete(m.id)
      }
    })
  }
  send(method, params = {}) {
    const id = ++this.id
    this.ws.send(JSON.stringify({ id, method, params }))
    return new Promise((res, rej) => this.waiting.set(id, (m) => (m.error ? rej(new Error(m.error.message)) : res(m.result))))
  }
  async eval(expr) {
    const r = await this.send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true })
    return r.result?.value
  }
  /** 페이지를 열고 폰트까지 다 뜬 뒤 PNG(Buffer)를 돌려준다. fullPage 면 문서 전체 높이. */
  async shoot(url, { wait = 800, fullPage = false } = {}) {
    await this.send('Page.navigate', { url })
    await sleep(wait)
    await this.eval('document.fonts ? document.fonts.ready.then(() => true) : true')
    await sleep(200)
    const params = { format: 'png' }
    if (fullPage) {
      const { cssContentSize: s } = await this.send('Page.getLayoutMetrics')
      params.clip = { x: 0, y: 0, width: Math.ceil(s.width), height: Math.ceil(s.height), scale: 1 }
      params.captureBeyondViewport = true
    }
    const { data } = await this.send('Page.captureScreenshot', params)
    return Buffer.from(data, 'base64')
  }
}

/** 브라우저를 띄워 첫 탭에 붙는다. 끝나면 close() 를 부른다. */
export async function openBrowser({ port = 9333 } = {}) {
  const exe = BROWSERS.find((p) => existsSync(p))
  if (!exe) throw new Error('Chrome/Edge 를 찾지 못했어요. CHROME_PATH 로 지정하세요.')
  const profile = join(tmpdir(), 'duckchive-browser-' + Date.now())
  const proc = spawn(exe, [
    '--headless=new', `--remote-debugging-port=${port}`, `--user-data-dir=${profile}`,
    '--no-first-run', '--no-default-browser-check', '--hide-scrollbars', '--lang=ko-KR',
    '--allow-file-access-from-files', 'about:blank',
  ], { stdio: 'ignore' })
  let target
  for (let i = 0; i < 50 && !target; i++) {
    await sleep(200)
    try {
      const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json()
      target = list.find((t) => t.type === 'page')
    } catch { /* 아직 안 뜸 */ }
  }
  if (!target) {
    proc.kill()
    throw new Error('브라우저 디버깅 포트에 붙지 못했어요')
  }
  const ws = new WebSocket(target.webSocketDebuggerUrl)
  await new Promise((r) => ws.addEventListener('open', r, { once: true }))
  const cdp = new Cdp(ws)
  await cdp.send('Page.enable')
  await cdp.send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: 'light' }] })
  cdp.close = async () => {
    ws.close()
    proc.kill()
    await sleep(300)
    try { rmSync(profile, { recursive: true, force: true }) } catch { /* 브라우저가 아직 잡고 있으면 남겨 둠 */ }
  }
  return cdp
}
