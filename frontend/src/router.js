import { createRouter, createWebHistory } from 'vue-router'
// 첫 화면(홈)은 정적 import: 엔트리와 같이 받아 '엔트리 → 홈 청크' 왕복 1번을 없앤다. 나머지는 화면별 지연 로딩.
import HomeView from './views/HomeView.vue'

/** meta.tab: 하단 탭 하이라이트 / meta.depth: 화면 전환 방향(깊어지면 오른쪽에서 슬라이드) */
const routes = [
  { path: '/', name: 'home', component: HomeView, meta: { tab: 'home', depth: 0 } },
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
  // 커뮤니티
  { path: '/community', name: 'community', component: () => import('./views/community/CommunityView.vue'), meta: { tab: 'community', depth: 0 } },
  { path: '/community/b/:board', name: 'board', component: () => import('./views/community/BoardView.vue'), meta: { tab: 'community', depth: 1 } },
  { path: '/community/p/:id', name: 'post', component: () => import('./views/community/PostView.vue'), meta: { tab: 'community', depth: 2 } },
  { path: '/community/write', name: 'write', component: () => import('./views/community/WriteView.vue'), meta: { tab: 'community', depth: 3, auth: true } },
  { path: '/community/ranking', name: 'ranking', component: () => import('./views/community/RankingView.vue'), meta: { tab: 'community', depth: 1 } },
  { path: '/community/saved', name: 'saved', component: () => import('./views/community/SavedCoursesView.vue'), meta: { tab: 'community', depth: 1, auth: true } },
  { path: '/community/u/:id', name: 'user', component: () => import('./views/community/UserView.vue'), meta: { tab: 'community', depth: 2 } },
  { path: '/messages', name: 'inbox', component: () => import('./views/community/InboxView.vue'), meta: { tab: 'community', depth: 1, auth: true } },
  { path: '/messages/:peer', name: 'thread', component: () => import('./views/community/ThreadView.vue'), meta: { tab: 'community', depth: 2, auth: true } },
  { path: '/login', name: 'login', component: () => import('./views/community/AuthView.vue'), meta: { tab: 'me', depth: 3 } },
  { path: '/s/:slug', name: 'card', component: () => import('./views/SharedCardView.vue'), meta: { tab: 'home', depth: 1 } },
  { path: '/:pathMatch(.*)*', name: 'notfound', component: () => import('./views/NotFoundView.vue'), meta: { tab: 'home', depth: 1 } },
]

export const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: (_to, _from, saved) => saved || { top: 0 },
})

/** 로그인이 필요한 화면(meta.auth)은 로그인 후 원래 화면으로 돌아온다 */
export function installAuthGuard(auth) {
  router.beforeEach(async (to) => {
    if (!to.meta.auth) return true
    if (!auth.ready) await auth.init()
    return auth.loggedIn ? true : { path: '/login', query: { redirect: to.fullPath } }
  })
}
