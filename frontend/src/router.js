import { createRouter, createWebHistory } from 'vue-router'

/** meta.tab: 하단 탭 하이라이트 / meta.depth: 화면 전환 방향(깊어지면 오른쪽에서 슬라이드) */
const routes = [
  { path: '/', name: 'home', component: () => import('./views/HomeView.vue'), meta: { tab: 'home', depth: 0 } },
  { path: '/dex', name: 'dex', component: () => import('./views/DexView.vue'), meta: { tab: 'dex', depth: 0 } },
  { path: '/course/:id', name: 'course', component: () => import('./views/CourseView.vue'), meta: { tab: 'dex', depth: 1 } },
  { path: '/create', name: 'create', component: () => import('./views/CreateCourseView.vue'), meta: { tab: 'dex', depth: 1 } },
  { path: '/chat', name: 'chat', component: () => import('./views/ChatView.vue'), meta: { tab: 'chat', depth: 0 } },
  { path: '/plans', name: 'plans', component: () => import('./views/PlansView.vue'), meta: { tab: 'plans', depth: 0 } },
  { path: '/plans/:id', name: 'plan', component: () => import('./views/PlanView.vue'), meta: { tab: 'plans', depth: 1 } },
  { path: '/me', name: 'me', component: () => import('./views/MeView.vue'), meta: { tab: 'me', depth: 0 } },
  { path: '/show', name: 'show', component: () => import('./views/ShowCardView.vue'), meta: { tab: 'me', depth: 1 } },
  { path: '/logs', name: 'logs', component: () => import('./views/LogsView.vue'), meta: { tab: 'me', depth: 1 } },
  { path: '/logs/:id', name: 'log', component: () => import('./views/LogDetailView.vue'), meta: { tab: 'me', depth: 2 } },
  { path: '/dev', name: 'dev', component: () => import('./views/DevView.vue'), meta: { tab: 'me', depth: 1 } },
  { path: '/s/:slug', name: 'card', component: () => import('./views/SharedCardView.vue'), meta: { tab: 'home', depth: 1 } },
  { path: '/:pathMatch(.*)*', name: 'notfound', component: () => import('./views/NotFoundView.vue'), meta: { tab: 'home', depth: 1 } },
]

export const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: (_to, _from, saved) => saved || { top: 0 },
})
