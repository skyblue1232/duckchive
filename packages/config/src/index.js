/** 덕카이브 공용 앱 설정. 앱 안에서는 `import { BRAND } from '@duckchive/config'` 로 가져온다. */

export const BRAND = {
  name: '덕카이브',
  english: 'DUCKCHIVE',
  tagline: '덕질을 잘하면, 성덕이 된다.',
  sub: '나의 덕질을 기록하고 · 자랑하고 · 퍼뜨리는 곳',
  mascot: '토마',
  themeColor: '#fff4e5',
  inkColor: '#2a2340',
}

/**
 * 덕질 카테고리: 대분류 4개 → 소분류. 백엔드 app/domain/categories.py 와 같은 id 를 쓴다.
 *   투어   장소를 도는 것        · 챌린지 목표를 해내는 것(기간: 당일~몇 년)
 *   코스   하루~며칠 동선을 짠 것 · 덕꾸   최애를 따라·꾸미는 것(최애 조합·손민수·꾸미기)
 */
export const CATEGORIES = [
  { id: 'tour', label: '투어', icon: 'pin', tone: 'white', desc: '생카·성지순례·촬영지, 장소를 돌아요',
    subs: [{ id: 'saengka', label: '생카 투어', icon: 'cup' }, { id: 'sungji', label: '성지순례', icon: 'pin' },
      { id: 'filming', label: '촬영지', icon: 'film' }, { id: 'popup', label: '팝업·전시', icon: 'sparkle' }] },
  { id: 'challenge', label: '챌린지', icon: 'mountain', tone: 'white', desc: '당일부터 몇 달·몇 년까지, 목표를 해내요',
    subs: [{ id: 'day', label: '당일', icon: 'clock' }, { id: 'week', label: '한 주', icon: 'calendar' },
      { id: 'month', label: '한 달', icon: 'calendar' }, { id: 'long', label: '장기', icon: 'flag' }] },
  { id: 'course', label: '코스', icon: 'list', tone: 'white', desc: '공연 날 동선·하루 코스·덕질 여행',
    subs: [{ id: 'concert', label: '공연 날 동선', icon: 'note' }, { id: 'oneday', label: '하루 코스', icon: 'clock' },
      { id: 'trip', label: '덕질 여행', icon: 'globe' }] },
  { id: 'dukku', label: '덕꾸', icon: 'heart', tone: 'white', desc: '최애 조합 만들어 먹기·손민수·굿즈 꾸미기',
    subs: [{ id: 'combo', label: '최애 조합', icon: 'apple' }, { id: 'sonminsu', label: '손민수', icon: 'heart' },
      { id: 'deco', label: '굿즈 꾸미기', icon: 'sparkle' }] },
]

/** 코스 문서(category, subcategory)로 표시 정보 찾기 */
export function categoryOf(category) {
  return CATEGORIES.find((c) => c.id === category) || CATEGORIES[2]
}
export function subOf(category, sub) {
  const c = categoryOf(category)
  return c.subs.find((s) => s.id === sub) || c.subs[0]
}

export const MISSION_KINDS = {
  photo: { label: '사진', icon: 'camera' },
  message: { label: '메시지', icon: 'edit' },
  goods: { label: '특전', icon: 'star' },
  visit: { label: '방문', icon: 'pin' },
  eat: { label: '먹기', icon: 'apple' },
}

/** 앱 동작 상수 */
export const APP = {
  apiBase: '/api',
  arrivalRadiusM: 150,          // '도착하면 미션 시작' 카드가 뜨는 거리
  defaultMarginMin: 10,
  photoMaxEdge: 900,            // 인증 사진 클라이언트 축소 한 변 최대(px)
  desktopBreakpoint: 900,
}

export const QUICK_PROMPTS = [
  '공연 전에 어디까지 갈 수 있어?',
  '포토존은 꼭 가고 한 곳만 줄여 줘',
  '홍대입구역에서 롤링홀까지 어떻게 가?',
  '롤링홀 근처 맛집 알려줘',
  '성수 하루 코스 짜줘',
  '포토존에서 영상도 찍어도 돼?',
]

/**
 * 토마 대화 방식. 대화는 하나로 이어지고, 입력창 옆 '꼼꼼히 탐색' 토글로 고른다.
 *  general  토글 끔 — 짧게 바로 답한다 (서버 mode=basic)
 *  deep     토글 켬 — 할 일을 나눠 찾아보고, 한 번 더 확인한 뒤 답한다 (서버 mode=pw)
 *  hello    토글을 바꿀 때 토마가 하는 말
 */
export const CHAT_MODES = {
  general: {
    label: '일반 답', mode: 'basic',
    hello: '짧고 바로 답해 줄게! 길·맛집·하루 코스처럼 편하게 물어봐.',
    placeholder: '토마에게 물어보기',
    prompts: ['롤링홀 근처 맛집 알려줘', '홍대입구역에서 롤링홀까지 어떻게 가?', '성수 하루 코스 짜줘', '포토존에서 영상도 찍어도 돼?'],
  },
  deep: {
    label: '꼼꼼히 탐색', mode: 'pw',
    hello: '토마가 구체적으로 탐색해 줄게! 공연 시간·이동 시간·공지를 하나씩 찾아 맞춰 보고, 한 번 더 확인한 뒤 알려 줄게. 조금 더 걸려.',
    placeholder: '꼼꼼히 알아볼 걸 적어 주세요',
    prompts: ['공연 전에 어디까지 갈 수 있어?', '포토존은 꼭 가고 한 곳만 줄여 줘', '이 코스 다음 주에도 할 수 있어?', '오늘 저녁 공연 전 동선 꼼꼼히 맞춰 줘'],
  },
}

/** 커뮤니티 게시판 표시 정보 (백엔드 boards 와 같은 id). */
export const BOARDS = {
  course: { label: '코스', icon: 'list', tone: 'white', type: 'course' },
  tour: { label: '투어', icon: 'pin', tone: 'white', type: 'place' },
  challenge: { label: '챌린지', icon: 'mountain', tone: 'white', type: 'challenge' },
  dukku: { label: '덕꾸', icon: 'heart', tone: 'white', type: 'dukku' },
  free: { label: '자유', icon: 'chat', tone: 'white', type: 'free' },
}

export const WORK_TYPES = [
  { value: 'drama', label: '드라마' }, { value: 'movie', label: '영화' }, { value: 'mv', label: '뮤비' },
  { value: 'variety', label: '예능' }, { value: 'etc', label: '기타' },
]

/** 커뮤니티 점수 가중치 (백엔드 SCORE_SQL 과 같게 유지) */
export const SCORE_WEIGHTS = { likes: 3, saves: 4, comments: 2, joins: 3, done: 5, viewsPer: 10 }
