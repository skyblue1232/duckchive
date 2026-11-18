import '@duckchive/design/styles.css'
import './styles/app.css'

import { initTheme, installDesign } from '@duckchive/design'
import { createPinia } from 'pinia'
import { createApp } from 'vue'
import App from './App.vue'
import { router } from './router'

initTheme()
createApp(App).use(createPinia()).use(router).use({ install: installDesign }).mount('#app')

if ('serviceWorker' in navigator && import.meta.env.PROD) {
  window.addEventListener('load', () => navigator.serviceWorker.register('/sw.js').catch(() => {}))
}
