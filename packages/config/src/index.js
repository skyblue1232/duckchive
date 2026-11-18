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

/** 덕질 하는 6가지 방법(코스 카테고리). 백엔드 course.category 와 같은 id 를 쓴다. */
export const CATEGORIES = [
  { id: 'saengka', label: '생카 투어', icon: 'cup', tone: 'yellow', desc: '생일카페 여러 곳을 하루 동선으로' },
  { id: 'sungji', label: '성지순례', icon: 'pin', tone: 'pink', desc: '뮤비·드라마·영화 속 그 장소' },
  { id: 'daily', label: '당일 챌린지', icon: 'star', tone: 'mint', desc: '오늘 안에 끝내는 미션 묶음' },
  { id: 'sonminsu', label: '손민수', icon: 'heart', tone: 'lavender', desc: '최애가 쓴 아이템·간 가게 따라 하기' },
  { id: 'combo', label: '최애 조합', icon: 'apple', tone: 'coral', desc: '최애가 해 먹은 조합 그대로' },
  { id: 'trip', label: '덕질 여행', icon: 'film', tone: 'white', desc: '며칠짜리 원정, 코스 이어 붙이기' },
]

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
  '이 코스 다음 주에도 할 수 있어?',
  '포토존에서 영상도 찍어도 돼?',
]

/** 커뮤니티 게시판 표시 정보 (백엔드 boards 와 같은 id). */
export const BOARDS = {
  course: { label: '코스 자랑', icon: 'pin', tone: 'yellow', box: '코스' },
  challenge: { label: '챌린지', icon: 'mountain', tone: 'mint', box: '챌린지' },
  pilgrim: { label: '성지·촬영지', icon: 'film', tone: 'pink', box: '장면' },
  free: { label: '자유', icon: 'chat', tone: 'lavender', box: '' },
}

export const WORK_TYPES = [
  { value: 'drama', label: '드라마' }, { value: 'movie', label: '영화' }, { value: 'mv', label: '뮤비' },
  { value: 'variety', label: '예능' }, { value: 'etc', label: '기타' },
]

/** 커뮤니티 점수 가중치 (백엔드 SCORE_SQL 과 같게 유지) */
export const SCORE_WEIGHTS = { likes: 3, saves: 4, comments: 2, joins: 3, done: 5, viewsPer: 10 }
