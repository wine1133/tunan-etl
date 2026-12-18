import { staticApi, staticStream } from './staticDemo'

const STORAGE_KEY = 'xm-user'

export const API_BASE = (import.meta.env.VITE_API_BASE || '').replace(/\/$/, '')
export const STATIC_MODE = import.meta.env.VITE_STATIC_MODE === 'true'

function authHeaders(extra = {}) {
  let token = ''
  try {
    token = JSON.parse(localStorage.getItem(STORAGE_KEY) || '{}').token || ''
  } catch {
    token = ''
  }
  return { ...(token ? { token } : {}), ...extra }
}

function normalizeError(payload, fallback = '请求失败') {
  return payload?.msg || payload?.detail || payload?.message || fallback
}

export async function api(path, options = {}) {
  if (STATIC_MODE) return staticApi(path, options)
  const { method = 'GET', body, headers = {}, signal } = options
  const isForm = body instanceof FormData
  const finalHeaders = authHeaders({ ...headers })
  let finalBody = body
  if (body !== undefined && !isForm && typeof body !== 'string') {
    finalHeaders['Content-Type'] = 'application/json'
    finalBody = JSON.stringify(body)
  }
  let response
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      headers: finalHeaders,
      body: finalBody,
      signal,
    })
  } catch (error) {
    if (error.name === 'AbortError') throw error
    throw new Error('无法连接服务，请稍后重试')
  }
  let payload = null
  try {
    payload = await response.json()
  } catch {
    payload = null
  }
  if (!response.ok) {
    throw new Error(normalizeError(payload, `请求失败 (${response.status})`))
  }
  if (payload && typeof payload === 'object' && 'code' in payload) {
    if (payload.code !== 0) throw new Error(normalizeError(payload))
    return payload.data
  }
  return payload
}

export async function apiStream(path, body, handlers = {}) {
  if (STATIC_MODE) return staticStream(path, body, handlers)
  const response = await fetch(`${API_BASE}${path}`, {
    method: 'POST',
    headers: authHeaders({ 'Content-Type': 'application/json' }),
    body: JSON.stringify(body),
  })
  if (!response.ok) {
    let payload = null
    try {
      payload = await response.json()
    } catch {
      payload = null
    }
    throw new Error(normalizeError(payload, `请求失败 (${response.status})`))
  }
  if (!response.body) throw new Error('浏览器不支持流式响应')
  const reader = response.body.getReader()
  const decoder = new TextDecoder('utf-8')
  let buffer = ''
  const dispatch = (block) => {
    let event = 'message'
    const dataLines = []
    for (const rawLine of block.split('\n')) {
      const line = rawLine.replace(/\r$/, '')
      if (line.startsWith('event:')) event = line.slice(6).trim()
      else if (line.startsWith('data:')) dataLines.push(line.slice(5).trimStart())
    }
    if (!dataLines.length) return
    let payload = null
    try {
      payload = JSON.parse(dataLines.join('\n'))
    } catch {
      payload = dataLines.join('\n')
    }
    handlers[event]?.(payload)
    handlers.onEvent?.(event, payload)
  }
  while (true) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const blocks = buffer.split(/\n\n/)
    buffer = blocks.pop() || ''
    for (const block of blocks) {
      if (block.trim()) dispatch(block)
    }
  }
  buffer += decoder.decode()
  if (buffer.trim()) dispatch(buffer)
}
