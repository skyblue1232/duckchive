const WD = ['일', '월', '화', '수', '목', '금', '토']

export function parseYmd(s) {
  const [y, m, d] = s.split('-').map(Number)
  return new Date(y, m - 1, d)
}

export function fmtDate(s, withYear = false) {
  if (!s) return ''
  const d = parseYmd(s)
  return `${withYear ? d.getFullYear() + '년 ' : ''}${d.getMonth() + 1}월 ${d.getDate()}일 (${WD[d.getDay()]})`
}

export function todayYmd() {
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

export function nextSaturday() {
  const d = new Date()
  d.setDate(d.getDate() + ((6 - d.getDay() + 7) % 7 || 7))
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

export const toMin = (t) => (t ? Number(t.slice(0, 2)) * 60 + Number(t.slice(3, 5)) : null)

export function fmtRange(a, b) {
  return a && b ? `${a}~${b}` : a || b || '시간 미정'
}

/** 같은 날짜에 시간이 겹치는 계획 id 집합 */
export function conflictIds(plans) {
  const out = new Set()
  for (let i = 0; i < plans.length; i++) {
    for (let j = i + 1; j < plans.length; j++) {
      const a = plans[i], b = plans[j]
      if (a.visit_date !== b.visit_date) continue
      const [s1, e1, s2, e2] = [toMin(a.start_time), toMin(a.end_time), toMin(b.start_time), toMin(b.end_time)]
      if ([s1, e1, s2, e2].includes(null)) continue
      if (s1 < e2 && s2 < e1) { out.add(a.id); out.add(b.id) }
    }
  }
  return out
}

export function haversineM(a, b) {
  const R = 6371000, rad = (x) => (x * Math.PI) / 180
  const dp = rad(b.lat - a.lat), dl = rad(b.lng - a.lng)
  const h = Math.sin(dp / 2) ** 2 + Math.cos(rad(a.lat)) * Math.cos(rad(b.lat)) * Math.sin(dl / 2) ** 2
  return 2 * R * Math.asin(Math.sqrt(h))
}
