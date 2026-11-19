import { APP } from '@duckchive/config'

/** 화면에는 사용자 친화 메시지만 보여 준다. 서버 원본 오류·키 값은 다루지 않는다. */
/** API 주소: frontend/.env 의 VITE_API_BASE (비우면 같은 도메인 /api → 개발 서버가 VITE_API_TARGET 으로 프록시) */
export const API_BASE = (import.meta.env.VITE_API_BASE || APP.apiBase).replace(/\/$/, '')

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

const TOKEN_KEY = 'duckchive:token'
export function getToken() {
  try { return localStorage.getItem(TOKEN_KEY) || '' } catch { return '' }
}
export function setToken(t) {
  try { t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY) } catch { /* noop */ }
}
/** 토큰이 만료·위조되어 401 이 오면 앱이 로그아웃 처리하도록 알린다 */
export const authEvents = new EventTarget()

async function request(method, path, body, opts = {}) {
  let res
  const token = getToken()
  const headers = { 'Content-Type': 'application/json', 'X-Device-Id': deviceId() }
  if (token) headers.Authorization = `Bearer ${token}`
  try {
    res = await fetch(API_BASE + path, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: opts.signal,
    })
  } catch (e) {
    if (e?.name === 'AbortError') throw e
    throw new ApiError('연결이 불안정해요. 잠시 후 다시 시도해 주세요.')
  }
  if (res.status === 204) return null
  let data = null
  try {
    data = await res.json()
  } catch { /* 본문 없음 */ }
  if (res.status === 401 && token) authEvents.dispatchEvent(new Event('expired'))
  if (!res.ok) {
    const msg = res.status === 422 ? '입력값을 다시 확인해 주세요.' : (typeof data?.detail === 'string' ? data.detail : '요청을 처리하지 못했어요.')
    throw new ApiError(msg, res.status, data)
  }
  return data
}

const qs = (q) => new URLSearchParams(Object.entries(q).filter(([, v]) => v !== undefined && v !== null && v !== '' && v !== false))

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

  // 인증
  signup: (b) => api.post('/auth/signup', b),
  login: (b) => api.post('/auth/login', b),
  me: () => api.get('/auth/me'),
  patchMe: (b) => api.patch('/auth/me', b),

  // 커뮤니티
  boards: () => api.get('/community/boards'),
  posts: (q = {}) => api.get('/community/posts?' + qs(q)),
  getPost: (id) => api.get(`/community/posts/${id}`),
  createPost: (b) => api.post('/community/posts', b),
  patchPost: (id, b) => api.patch(`/community/posts/${id}`, b),
  deletePost: (id) => api.del(`/community/posts/${id}`),
  likePost: (id) => api.post(`/community/posts/${id}/like`),
  savePost: (id) => api.post(`/community/posts/${id}/save`),
  challenge: (id, status) => api.post(`/community/posts/${id}/challenge`, { status }),
  comments: (id) => api.get(`/community/posts/${id}/comments`),
  addComment: (id, b) => api.post(`/community/posts/${id}/comments`, b),
  deleteComment: (cid) => api.del(`/community/comments/${cid}`),
  ranking: (q = {}) => api.get('/community/ranking?' + qs(q)),
  profile: (uid) => api.get(`/community/users/${uid}`),
  communityCourses: (q = {}) => api.get('/community/courses?' + qs(q)),
  savedCourses: () => api.get('/community/saved-courses'),
  addSaved: (course_ids, source_post_id) => api.post('/community/saved-courses', { course_ids, source_post_id }),
  removeSaved: (course_ids) => api.post('/community/saved-courses/remove', { course_ids }),

  // 장소·이동 (카카오 로컬 + TMAP, 회원 전용)
  placesSearch: (q) => api.get('/places/search?' + qs({ q })),
  nearby: (q) => api.get('/places/nearby?' + qs(q)),
  courseRoute: (id, q = {}) => api.get(`/courses/${id}/route?` + qs(q)),
  route: (from, to, mode) => api.get('/routes?' + qs({ from, to, mode })),
  tripSuggest: (area) => api.get('/trips/suggest?' + qs({ area })),

  // 쪽지
  threads: () => api.get('/messages'),
  thread: (peer, before) => api.get(`/messages/${peer}` + (before ? `?before=${before}` : '')),
  sendMessage: (to, body) => api.post('/messages', { to, body }),
  readThread: (peer) => api.post(`/messages/${peer}/read`),

  logs: () => api.get('/logs'),
  log: (sid) => api.get(`/logs/${sid}`),
  deleteLog: (sid) => api.del(`/logs/${sid}`),
}
