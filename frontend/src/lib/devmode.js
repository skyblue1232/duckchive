/**
 * 개발자 모드 — 사용자 화면에는 개발 용어(Tool·API 키·Agent·로그)를 보이지 않는다.
 * 과제 시연·디버깅용 화면(실행 로그, Tool 구조, 키 상태, 상세 실행 이력, 시연 계정)은 개발자 모드에서만 보인다.
 *
 * 켜는 법:  frontend/.env 에 VITE_DEV_TOOLS=true   또는   아무 주소 뒤에 ?dev=1 (끄기 ?dev=0, 이 브라우저에 기억)
 */
import { ref } from 'vue'

const KEY = 'duckchive:dev'

function initial() {
  if (import.meta.env.VITE_DEV_TOOLS === 'true') return true
  try {
    const q = new URLSearchParams(location.search).get('dev')
    if (q === '1') localStorage.setItem(KEY, '1')
    if (q === '0') localStorage.removeItem(KEY)
    return localStorage.getItem(KEY) === '1'
  } catch {
    return false
  }
}

export const devMode = ref(initial())
