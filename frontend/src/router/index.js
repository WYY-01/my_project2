import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '@/stores/user'

const routes = [
  {
    path: '/auth',
    name: 'auth',
    component: () => import('@/views/AuthView.vue'),
    meta: { title: '文档内容提取器 · 登录' },
  },
  {
    path: '/',
    name: 'main',
    component: () => import('@/views/MainView.vue'),
    meta: { title: '文档内容提取器' },
  },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to) => {
  // 任何路由都至少要有匿名身份 (UUID),允许免登录使用
  const user = useUserStore()
  user.ensureIdentity()

  if (to.meta?.title) document.title = to.meta.title
})

export default router
