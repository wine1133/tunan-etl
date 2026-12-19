export function formatNumber(value, digits = 0) {
  const number = Number(value || 0)
  if (!Number.isFinite(number)) return '0'
  return new Intl.NumberFormat('zh-CN', { maximumFractionDigits: digits, minimumFractionDigits: digits }).format(number)
}

export function compactNumber(value) {
  const number = Number(value || 0)
  if (Math.abs(number) >= 100000000) return `${(number / 100000000).toFixed(1).replace(/\.0$/, '')} 亿`
  if (Math.abs(number) >= 10000) return `${(number / 10000).toFixed(1).replace(/\.0$/, '')} 万`
  if (Math.abs(number) >= 1000) return `${(number / 1000).toFixed(1).replace(/\.0$/, '')}k`
  return formatNumber(number)
}

export function formatDuration(ms) {
  const value = Number(ms || 0)
  if (value < 1000) return `${Math.max(Math.round(value), 1)} ms`
  if (value < 60000) return `${(value / 1000).toFixed(value < 10000 ? 1 : 0)} 秒`
  if (value < 3600000) return `${(value / 60000).toFixed(1)} 分钟`
  return `${(value / 3600000).toFixed(1)} 小时`
}

export function timeAgo(value) {
  if (!value) return '尚未运行'
  const timestamp = new Date(value).getTime()
  if (Number.isNaN(timestamp)) return String(value)
  const diff = Math.max(Date.now() - timestamp, 0)
  if (diff < 60000) return '刚刚'
  if (diff < 3600000) return `${Math.floor(diff / 60000)} 分钟前`
  if (diff < 86400000) return `${Math.floor(diff / 3600000)} 小时前`
  if (diff < 86400000 * 30) return `${Math.floor(diff / 86400000)} 天前`
  return new Date(timestamp).toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' })
}

export function formatDateTime(value) {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return String(value)
  return date.toLocaleString('zh-CN', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false })
}

export function formatTime(value) {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return String(value)
  return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false })
}

export function formatDate(value) {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return String(value)
  return date.toLocaleDateString('zh-CN', { year: 'numeric', month: 'long', day: 'numeric', weekday: 'short' })
}

export function statusLabel(status) {
  return {
    online: '运行中', success: '成功', paused: '已暂停', draft: '草稿', failed: '失败', error: '异常',
    running: '运行中', queued: '排队中', cancelled: '已取消', connected: '已连接', disconnected: '未连接', degraded: '需关注',
  }[status] || status || '未知'
}

export function statusTone(status) {
  if (['online', 'success', 'connected'].includes(status)) return 'success'
  if (['failed', 'error'].includes(status)) return 'danger'
  if (['paused', 'degraded', 'queued'].includes(status)) return 'warning'
  if (['running'].includes(status)) return 'running'
  return 'neutral'
}

export function initials(name = '') {
  return String(name).trim().slice(0, 1).toUpperCase() || '兔'
}

export function scheduleLabel(schedule) {
  if (!schedule || schedule === '手动触发') return '手动触发'
  if (schedule === '*/5 * * * *') return '每 5 分钟'
  if (schedule === '*/15 * * * *') return '每 15 分钟'
  if (schedule === '0 8 * * *') return '每天 08:00'
  if (schedule === '0 3 * * *') return '每天 03:00'
  if (schedule === '0 2 * * *') return '每天 02:00'
  return schedule
}

export function relativeSchedule(schedule) {
  return {
    '*/5 * * * *': '每 5 分钟', '*/15 * * * *': '每 15 分钟', '0 8 * * *': '每天 08:00',
    '0 3 * * *': '每天 03:00', '0 2 * * *': '每天 02:00',
  }[schedule] || schedule || '手动触发'
}

export function triggerLabel(trigger) {
  return { manual: '手动', schedule: '定时', api: 'API', agent: 'Agent' }[trigger] || trigger
}

export function modeLabel(mode) {
  return { batch: '批量', stream: '实时', agent: 'Agent' }[mode] || mode
}
