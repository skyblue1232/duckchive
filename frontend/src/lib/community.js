/** 도감 코스(전체 문서) → 커뮤니티 '짧은 코스 박스' 모양. 백엔드 community.posts.course_mini 와 같은 규칙. */
export function courseMini(c) {
  const places = [...new Set((c.missions || []).map((m) => m.place_name).filter(Boolean))]
  return {
    id: c.id, title: c.title, category: c.category, category_label: c.category_label, subcategory: c.subcategory,
    subcategory_label: c.subcategory_label, duration_label: c.duration_label || '', artist: c.artist || '',
    mission_count: c.missions?.length || 0, places: places.slice(0, 4), place_count: places.length,
    total_min: (c.missions || []).reduce((s, m) => s + (m.dwell_min || 0), 0), creator: c.creator?.name || '', sample: !!c.sample,
  }
}
