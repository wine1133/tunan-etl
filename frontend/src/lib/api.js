const API_BASE = (import.meta.env.VITE_API_BASE || '').replace(/\/$/, '')
const TOKEN_KEY = 'tunan_token'
const USER_KEY = 'tunan_user'

export const STATIC_MODE = import.meta.env.VITE_STATIC_MODE === 'true'

export function getToken() {
  try { return localStorage.getItem(TOKEN_KEY) || '' } catch (error) { return '' }
}

export function setSession(user) {
  try {
    if (user?.token) localStorage.setItem(TOKEN_KEY, user.token)
    if (user) localStorage.setItem(USER_KEY, JSON.stringify({ ...user, token: undefined }))
  } catch (error) { /* noop */ }
}

export function clearSession() {
  try {
    localStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(USER_KEY)
  } catch (error) { /* noop */ }
}

export function getStoredUser() {
  try {
    const raw = localStorage.getItem(USER_KEY)
    return raw ? JSON.parse(raw) : null
  } catch (error) { return null }
}

async function request(path, options = {}) {
  const headers = { ...(options.headers || {}) }
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  let body = options.body
  if (body && !(body instanceof FormData) && typeof body !== 'string') {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify(body)
  }
  let response
  try {
    response = await fetch(`${API_BASE}${path}`, { method: options.method || 'GET', headers, body })
  } catch (error) {
    throw new Error('无法连接后端服务，请确认服务已启动或切换到静态演示版')
  }
  let payload = null
  const contentType = response.headers.get('content-type') || ''
  if (contentType.includes('application/json')) payload = await response.json().catch(() => null)
  if (!response.ok) {
    if (response.status === 401 && (path !== '/api/auth/login')) clearSession()
    const message = payload?.msg || payload?.detail || `请求失败（${response.status}）`
    const error = new Error(Array.isArray(message) ? message.map((item) => item.msg).join('；') : message)
    error.status = response.status
    throw error
  }
  return payload?.data ?? payload
}

export const api = {
  login: (body) => request('/api/auth/login', { method: 'POST', body }),
  register: (body) => request('/api/auth/register', { method: 'POST', body }),
  me: () => request('/api/auth/me'),
  bootstrap: () => request('/api/bootstrap'),
  overview: () => request('/api/overview'),
  connectors: () => request('/api/connectors'),
  createConnector: (body) => request('/api/connectors', { method: 'POST', body }),
  testConnector: (id) => request(`/api/connectors/${id}/test`, { method: 'POST' }),
  uploadConnector: (formData) => request('/api/connectors/upload', { method: 'POST', body: formData }),
  pipelines: () => request('/api/pipelines'),
  pipeline: (id) => request(`/api/pipelines/${id}`),
  createPipeline: (body) => request('/api/pipelines', { method: 'POST', body }),
  updatePipeline: (id, body) => request(`/api/pipelines/${id}`, { method: 'PUT', body }),
  deletePipeline: (id) => request(`/api/pipelines/${id}`, { method: 'DELETE' }),
  runPipeline: (id, trigger = 'manual') => request(`/api/pipelines/${id}/run`, { method: 'POST', body: { trigger } }),
  runs: () => request('/api/runs?limit=120'),
  run: (id) => request(`/api/runs/${id}`),
  datasets: () => request('/api/datasets'),
  dataset: (id) => request(`/api/datasets/${id}`),
  datasetRows: (id) => request(`/api/datasets/${id}/rows?limit=50`),
  agentPlan: (prompt) => request('/api/agent/plan', { method: 'POST', body: { prompt } }),
  agentApply: (plan, sessionId) => request('/api/agent/apply', { method: 'POST', body: { plan, session_id: sessionId } }),
  agentHistory: () => request('/api/agent/history'),
  audit: () => request('/api/admin/audit'),
}

export default api
