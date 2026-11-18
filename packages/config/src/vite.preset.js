import vue from '@vitejs/plugin-vue'
import { defineConfig, loadEnv, mergeConfig } from 'vite'

/**
 * 덕카이브 앱 공통 Vite 설정. 앱에서는 `defineDuckchiveConfig({ ... })` 로 덮어쓴다.
 *
 * 백엔드 연결은 앱 폴더의 .env(.env.local, .env.production …) 로 정한다.
 *   VITE_API_TARGET  개발 서버·preview 가 /api, /api/ws 를 넘겨줄 백엔드 주소 (기본 http://127.0.0.1:8000)
 *   VITE_API_BASE    빌드된 앱이 직접 부를 API 주소. 비우면 같은 도메인의 /api (프록시·리버스 프록시 사용 시)
 *   VITE_PORT        개발 서버 포트 (기본 5173)
 * 셸 환경변수가 있으면 .env 보다 우선한다.
 */
export function defineDuckchiveConfig(overrides = {}) {
  return defineConfig(({ mode }) => {
    const env = { ...loadEnv(mode, process.cwd(), 'VITE_'), ...pick(process.env, 'VITE_') }
    const backend = env.VITE_API_TARGET || 'http://127.0.0.1:8000'
    const proxy = { '/api': { target: backend, changeOrigin: true, ws: true } }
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
