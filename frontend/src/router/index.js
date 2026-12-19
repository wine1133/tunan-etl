import { createRouter, createWebHashHistory, createWebHistory } from 'vue-router'
import { STATIC_MODE, getToken } from '../lib/api'
import { bootstrap, state } from '../lib/store'

const routes = [
  { path: '/', name: 'landing', component: () => import('../views/LandingView.vue'), meta: { public: true, title: '兔南 · ETL-Agent 数据集成平台' } },
  { path: '/login', name: 'login', component: () => import('../views/LoginView.vue'), meta: { public: true, title: '登录 · 兔南' } },
  {
    path: '/app',
    component: () => import('../components/AppShell.vue'),
    meta: { requiresLogin: true },
    children: [
      { path: '', name: 'overview', component: () => import('../views/OverviewView.vue'), meta: { title: '总览' } },
      { path: 'pipelines', name: 'pipelines', component: () => import('../views/PipelinesView.vue'), meta: { title: '流水线' } },
      { path: 'studio/:id?', name: 'studio', component: () => import('../views/StudioView.vue'), meta: { title: '编排工作室' } },
      { path: 'runs', name: 'runs', component: () => import('../views/RunsView.vue'), meta: { title: '运行观测' } },
      { path: 'catalog', name: 'catalog', component: () => import('../views/CatalogView.vue'), meta: { title: '数据目录' } },
      { path: 'connectors', name: 'connectors', component: () => import('../views/ConnectorsView.vue'), meta: { title: '连接器' } },
      { path: 'agent', name: 'agent', component: () => import('../views/AgentView.vue'), meta: { title: 'ETL-Agent' } },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: STATIC_MODE ? createWebHashHistory() : createWebHistory(),
  routes,
  scrollBehavior(to, from, savedPosition) {
    if (savedPosition) return savedPosition
    if (to.hash) return { el: to.hash, behavior: 'smooth' }
    return { top: 0 }
  },
})

router.beforeEach(async (to) => {
  if (!state.ready) await bootstrap()
  if (to.meta.requiresLogin && !STATIC_MODE && !getToken()) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  if (to.path === '/login' && !STATIC_MODE && getToken()) {
    return '/app'
  }
})

router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} · 兔南 TUNAN` : '兔南 TUNAN · ETL-Agent 数据集成平台'
})

export default router
