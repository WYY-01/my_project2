import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

const K_TOKEN = 'archive.token'
const K_USERNAME = 'archive.username'
const K_ANON = 'archive.anon_id'

function uuid4() {
  if (typeof crypto !== 'undefined' && crypto.randomUUID) {
    return crypto.randomUUID()
  }
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, (c) => {
    const r = (Math.random() * 16) | 0
    const v = c === 'x' ? r : (r & 0x3) | 0x8
    return v.toString(16)
  })
}

export const useUserStore = defineStore('user', () => {
  const token = ref(localStorage.getItem(K_TOKEN) || '')
  const username = ref(localStorage.getItem(K_USERNAME) || '')
  const anonId = ref(localStorage.getItem(K_ANON) || '')

  const isAuthenticated = computed(() => !!token.value)

  const displayName = computed(() => {
    if (token.value) return username.value || 'reader'
    if (anonId.value) return `anon · ${anonId.value.slice(0, 8)}`
    return '匿名访客'
  })

  function ensureIdentity() {
    if (!token.value && !anonId.value) {
      anonId.value = uuid4()
      localStorage.setItem(K_ANON, anonId.value)
    }
  }

  function loginSuccess(tk, name) {
    token.value = tk
    username.value = name
    localStorage.setItem(K_TOKEN, tk)
    localStorage.setItem(K_USERNAME, name)
  }

  function logout() {
    token.value = ''
    username.value = ''
    localStorage.removeItem(K_TOKEN)
    localStorage.removeItem(K_USERNAME)
  }

  return {
    token,
    username,
    anonId,
    isAuthenticated,
    displayName,
    ensureIdentity,
    loginSuccess,
    logout,
  }
})
