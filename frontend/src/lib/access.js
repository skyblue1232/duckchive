/**
 * 게스트 / 회원 구분 (서버 MEMBER_ONLY 와 같은 규칙, 실제 차단은 서버가 한다)
 *
 *  게스트  홈 · 도감 · 코스 보기/만들기 · 내 일정(기기 저장) · 성덕·공유·보여주기 카드
 *  회원    + 토마 AI 대화(LLM·외부 API 비용) · 캘린더 연동 · 실행 로그 · 커뮤니티 글·댓글·랭킹·코스 담기·쪽지
 *
 * 라우트 meta.member = 기능 키(아래 FEATURES) → 게스트면 화면 대신 <MemberGate> 를 보여 준다.
 * 라우트 meta.auth   = MEMBER_ONLY 와 상관없이 항상 로그인 필요(글쓰기·담기·쪽지).
 */
import { computed } from 'vue'
import { useAppStore } from '../stores/app'
import { useAuthStore } from '../stores/auth'

export const FEATURES = {
  chat: { title: '토마 AI 대화', icon: 'chat', why: '토마가 공연·장소·이동 정보를 그때그때 찾아보는 기능이라 회원만 쓸 수 있어요.' },
  community: { title: '커뮤니티', icon: 'users', why: '회원끼리 코스·챌린지·덕꾸를 나누는 공간이에요.' },
  logs: { title: '실행 로그', icon: 'list', why: '대화 원문이 담겨 있어 회원만 볼 수 있어요.' },
  calendar: { title: '캘린더 연동', icon: 'calendar', why: '내 캘린더와 연결하는 기능이에요.' },
}

export const GUEST_CAN = ['홈 · 도감 둘러보기', '코스 보기 · 직접 만들기', '내 일정 담기 (이 기기에 저장)', '성덕 카드 · 공유 · 보여주기 카드']
export const MEMBER_CAN = ['토마 AI 대화 (공연 전 동선 · 공지 확인)', '캘린더 연동', '커뮤니티 글 · 댓글 · 랭킹', '코스 담기 보관함 · 쪽지']

export function useAccess() {
  const app = useAppStore()
  const auth = useAuthStore()
  /** 서버 설정을 아직 못 받았으면 안전하게 '회원 전용'으로 본다 */
  const memberOnly = computed(() => app.meta?.member_only !== false)
  const isGuest = computed(() => !auth.loggedIn)
  /** 이 기능을 지금 못 쓰나? (auth 초기화 중엔 false — 깜빡임 방지는 호출 쪽에서 auth.ready 로) */
  function locked(feature) {
    if (!isGuest.value) return false
    return feature === 'auth' ? true : memberOnly.value
  }
  function gateFor(route) {
    if (route.meta.auth) return locked('auth') ? 'auth' : null
    return route.meta.member && locked(route.meta.member) ? route.meta.member : null
  }
  return { memberOnly, isGuest, locked, gateFor }
}
