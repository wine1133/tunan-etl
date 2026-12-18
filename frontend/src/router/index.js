import { createRouter, createWebHashHistory, createWebHistory } from 'vue-router'
import { authState, getUser } from '../lib/auth'

const routes = [
  {
    path: '/',
    name: 'landing',
    component: () => import('../views/Landing.vue'),
  },
  {
    path: '/login',
    name: 'login',
    component: () => import('../views/Login.vue'),
  },
  {
    path: '/front',
    component: () => import('../components/AppShell.vue'),
    meta: { requiresLogin: true },
    children: [
      { path: '', redirect: '/front/home' },
      { path: 'home', name: 'workspace', component: () => import('../views/Workspace.vue'), meta: { requiresLogin: true } },
      { path: 'graph', name: 'graph', component: () => import('../views/GraphView.vue'), meta: { requiresLogin: true } },
      { path: 'knowledge', name: 'knowledge', component: () => import('../views/KnowledgeView.vue'), meta: { requiresLogin: true } },
      { path: 'research', name: 'research', component: () => import('../views/ResearchView.vue'), meta: { requiresLogin: true } },
    ],
  },
  {
    path: '/manager',
    component: () => import('../components/AppShell.vue'),
    meta: { requiresLogin: true, requiresAdmin: true },
    children: [
      { path: '', redirect: '/manager/home' },
      { path: 'home', name: 'admin', component: () => import('../views/AdminView.vue'), meta: { requiresLogin: true, requiresAdmin: true } },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: import.meta.env.VITE_STATIC_MODE === 'true' ? createWebHashHistory() : createWebHistory(),
  routes,
  scrollBehavior() {
    return { top: 0 }
  },
})

router.beforeEach((to) => {
  const user = authState.user?.id ? authState.user : getUser()
  if (to.path === '/login' && user.id) {
    return user.role === 'ADMIN' ? '/manager/home' : '/front/home'
  }
  if (to.meta.requiresLogin && !user.id) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  if (to.meta.requiresAdmin && user.role !== 'ADMIN') {
    return '/front/home'
  }
})

export default router
