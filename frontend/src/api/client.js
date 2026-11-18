import { APP } from '@duckchive/config'

/** 화면에는 사용자 친화 메시지만 보여 준다. 서버 원본 오류·키 값은 다루지 않는다. */
export class ApiError extends Error {
  constructor(message, status = 0, detail = null) {
    super(message)
    this.status = status
    this.detail = detail
  }
}

function deviceId() {
  try {
    let id = localStorage.getItem('duckchive:device')
    if (!id) {
      id = crypto.randomUUID?.() || String(Date.now()) + Math.random().toString(16).slice(2)
      localStorage.setItem('duckchive:device', id)
    }
    return id
  } catch {
    return 'anon'
  }
}

async function request(method, path, body, opts = {}) {
  let res
  try {
    res = await fetch(APP.apiBase + path, {
      method,
      headers: { 'Content-Type': 'application/json', 'X-Device-Id': deviceId() },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: opts.signal,
    })
  } catch (e) {
    if (e?.name === 'AbortError') throw e
    throw new ApiError('서버에 연결하지 못했어요. 백엔드가 켜져 있는지 확인해 주세요.')
  }
  if (res.status === 204) return null
  let data = null
  try {
    data = await res.json()
  } catch { /* 본문 없음 */ }
  if (!res.ok) {
    const msg = res.status === 422 ? '입력값을 다시 확인해 주세요.' : (typeof data?.detail === 'string' ? data.detail : '요청을 처리하지 못했어요.')
    throw new ApiError(msg, res.status, data)
  }
  return data
}

export const api = {
  get: (p, o) => request('GET', p, undefined, o),
  post: (p, b, o) => request('POST', p, b ?? {}, o),
  patch: (p, b) => request('PATCH', p, b),
  del: (p) => request('DELETE', p),

  meta: () => api.get('/meta'),
  tools: () => api.get('/meta/tools'),
  graph: () => api.get('/meta/graph'),

  courses: (q = {}) => api.get('/courses?' + new URLSearchParams(Object.entries(q).filter(([, v]) => v))),
  course: (id) => api.get(`/courses/${id}`),
  createCourse: (b) => api.post('/courses', b),
  react: (id, kind) => api.post(`/courses/${id}/reactions`, { kind }),

  plans: () => api.get('/plans'),
  plan: (id) => api.get(`/plans/${id}`),
  createPlan: (b) => api.post('/plans', b),
  patchPlan: (id, b) => api.patch(`/plans/${id}`, b),
  deletePlan: (id) => api.del(`/plans/${id}`),
  patchMission: (id, mid, b) => api.patch(`/plans/${id}/missions/${mid}`, b),
  share: (id) => api.post(`/plans/${id}/share`),
  registerCalendar: (id) => api.post(`/plans/${id}/calendar`),
  card: (slug) => api.get(`/share/${slug}`),
  badges: () => api.get('/badges'),

  chat: (b, o) => api.post('/chat', b, o),
  resetMemory: (sid) => api.del(`/chat/${sid}/memory`),

  logs: () => api.get('/logs'),
  log: (sid) => api.get(`/logs/${sid}`),
  deleteLog: (sid) => api.del(`/logs/${sid}`),
}
