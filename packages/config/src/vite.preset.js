import vue from '@vitejs/plugin-vue'
import { defineConfig, mergeConfig } from 'vite'

/** 덕카이브 앱 공통 Vite 설정. 앱에서는 `defineDuckchiveConfig({ ... })` 로 덮어쓴다. */
export function defineDuckchiveConfig(overrides = {}) {
  const backend = process.env.VITE_API_TARGET || 'http://127.0.0.1:8000'
  return mergeConfig(
    defineConfig({
      plugins: [vue()],
      server: { host: true, port: 5173, proxy: { '/api': { target: backend, changeOrigin: true, ws: true } } },
      preview: { port: 4173, proxy: { '/api': { target: backend, changeOrigin: true, ws: true } } },
      build: { target: 'es2022', sourcemap: false, chunkSizeWarningLimit: 700 },
    }),
    overrides,
  )
}
