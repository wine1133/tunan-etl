import { computed, reactive } from 'vue'

const STORAGE_KEY = 'xm-user'

function readUser() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}')
  } catch {
    return {}
  }
}

export const authState = reactive({
  user: readUser(),
})

export const currentUser = computed(() => authState.user)
export const isLoggedIn = computed(() => Boolean(authState.user?.id))
export const isAdmin = computed(() => authState.user?.role === 'ADMIN')

export function setUser(user) {
  authState.user = user || {}
  if (user?.id) localStorage.setItem(STORAGE_KEY, JSON.stringify(user))
  else localStorage.removeItem(STORAGE_KEY)
}

export function clearUser() {
  authState.user = {}
  localStorage.removeItem(STORAGE_KEY)
}

export function getUser() {
  return authState.user
}
