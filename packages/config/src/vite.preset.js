import vue from '@vitejs/plugin-vue'
import { defineConfig, loadEnv, mergeConfig } from 'vite'

/**
 * 덕카이브 앱 공통 Vite 설정. 앱에서는 `defineDuckchiveConfig({ ... })` 로 덮어쓴다.
 *
 * 백엔드 연결은 앱 폴더의 .env(.env.local, .env.production …) 로 정한다.
 *   VITE_API_TARGET  개발 서버·preview 가 /api 를 넘겨줄 AI 에이전트 서버(FastAPI) 주소 (기본 http://127.0.0.1:8000)
 *   VITE_CORE_TARGET 회원·커뮤니티·쪽지·WebSocket 을 맡는 core-api(Spring) 주소 (기본 http://127.0.0.1:8080)
 *                    'off' 로 두면 예전처럼 전부 FastAPI 로 보낸다(롤백용). 운영에서는 Nginx 가 같은 규칙으로 나눈다.
 *   VITE_API_BASE    빌드된 앱이 직접 부를 API 주소. 비우면 같은 도메인의 /api (프록시·리버스 프록시 사용 시)
 *   VITE_PORT        개발 서버 포트 (기본 5173)
 * 셸 환경변수가 있으면 .env 보다 우선한다.
 */
/** core-api(Spring)가 맡는 경로. 나머지 /api 는 AI 에이전트 서버(FastAPI). */
export const CORE_PATHS = ['/api/auth', '/api/community', '/api/messages', '/api/ws']

export function defineDuckchiveConfig(overrides = {}) {
  return defineConfig(({ mode }) => {
    const env = { ...loadEnv(mode, process.cwd(), 'VITE_'), ...pick(process.env, 'VITE_') }
    const backend = env.VITE_API_TARGET || 'http://127.0.0.1:8000'
    const core = env.VITE_CORE_TARGET || 'http://127.0.0.1:8080'
    const proxy = {}
    if (core !== 'off') {
      // 더 구체적인 경로가 먼저 (docker/nginx/default.conf 와 같은 규칙)
      for (const p of CORE_PATHS) proxy[p] = { target: core, changeOrigin: true, ws: p === '/api/ws' }
    }
    proxy['/api'] = { target: backend, changeOrigin: true, ws: true }
    return mergeConfig(
      {
        plugins: [vue()],
        server: { host: true, port: Number(env.VITE_PORT) || 5173, proxy },
        preview: { port: 4173, proxy },
        build: { target: 'es2022', sourcemap: false, chunkSizeWarningLimit: 700 },
      },
      overrides,
    )
  })
}

function pick(obj, prefix) {
  return Object.fromEntries(Object.entries(obj).filter(([k, v]) => k.startsWith(prefix) && v))
}
