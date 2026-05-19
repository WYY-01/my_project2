import axios from 'axios'
import { useUserStore } from '@/stores/user'

const client = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

client.interceptors.request.use((config) => {
  const u = useUserStore()
  if (u.token) {
    config.headers['Authorization'] = `Bearer ${u.token}`
  } else if (u.anonId) {
    config.headers['X-User-Id'] = u.anonId
  }
  return config
})

client.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      const u = useUserStore()
      if (u.token) u.logout()
    }
    return Promise.reject(err)
  },
)

// 给 fetch (SSE) 用 —— axios 不支持流式响应
export function streamHeaders() {
  const u = useUserStore()
  const h = { 'Content-Type': 'application/json' }
  if (u.token) h['Authorization'] = `Bearer ${u.token}`
  else if (u.anonId) h['X-User-Id'] = u.anonId
  return h
}

export default client
