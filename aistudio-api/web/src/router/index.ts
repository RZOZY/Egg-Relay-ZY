import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import { useAuthStore } from '@/stores/auth.ts'
const LoginView = () => import('@/views/LoginView.vue')
const DashboardView = () => import('@/views/DashboardView.vue')
const AccountsView = () => import('@/views/AccountsView.vue')
const SettingsView = () => import('@/views/SettingsView.vue')
const RequestsView = () => import('@/views/RequestsView.vue')
const UpstreamsView = () => import('@/views/UpstreamsView.vue')
const QuotasView = () => import('@/views/QuotasView.vue')

const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'login',
    component: LoginView,
    meta: { public: true, title: '登录' },
  },
  {
    path: '/',
    name: 'dashboard',
    component: DashboardView,
    meta: { title: '控制面板' },
  },
  {
    path: '/accounts',
    name: 'accounts',
    component: AccountsView,
    meta: { title: '账号管理' },
  },
  {
    path: '/requests',
    name: 'requests',
    component: RequestsView,
    meta: { title: '请求列表' },
  },
  {
    path: '/settings',
    name: 'settings',
    component: SettingsView,
    meta: { title: '系统配置' },
  },
  {
    path: '/upstreams',
    name: 'upstreams',
    component: UpstreamsView,
    meta: { title: '独立上游' },
  },
  {
    path: '/quotas',
    name: 'quotas',
    component: QuotasView,
    meta: { title: '模型额度总量' },
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/',
  },
]

import { getMountBase, markEmbeddedFromQuery } from '@/utils/basePath.ts'

export const router = createRouter({
  history: createWebHistory(getMountBase() || '/'),
  routes,
})

router.beforeEach(async (to, _from, next) => {
  markEmbeddedFromQuery(to.query.embed)
  // 设置文档标题
  if (to.meta.title && typeof to.meta.title === 'string') {
    document.title = `${to.meta.title} - AI Studio Proxy`
  }

  const authStore = useAuthStore()

  // 初始化鉴权状态
  if (!authStore.initialized) {
    await authStore.checkAuth()
  }

  const isPublic = to.meta.public === true

  if (authStore.authEnabled) {
    if (!authStore.token && !authStore.proxyAuthenticated) {
      if (!isPublic) {
        return next({ name: 'login', query: { redirect: to.fullPath } })
      }
    } else {
      if (to.name === 'login') {
        return next({ name: 'dashboard' })
      }
    }
  } else {
    if (to.name === 'login') {
      return next({ name: 'dashboard' })
    }
  }

  next()
})

router.afterEach((to) => {
  if (typeof window !== 'undefined' && window.parent && window.parent !== window) {
    try {
      window.parent.postMessage({ type: 'aistudio-route', path: to.path }, '*')
    } catch {
      // ignore postMessage errors
    }
  }
})
