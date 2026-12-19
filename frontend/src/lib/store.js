import { reactive } from 'vue'
import api, { STATIC_MODE, getStoredUser, getToken, setSession, clearSession } from './api'
import {
  loadDemoWorkspace, persistDemoWorkspace, resetDemoWorkspace, createDemoPlan, parseUploadFile,
  inferDemoColumns, buildPreviewRows, sleep,
} from './demo'

const MAX_TOASTS = 4

export const state = reactive({
  staticMode: STATIC_MODE,
  ready: false,
  loading: false,
  authLoading: false,
  error: '',
  user: getStoredUser(),
  overview: {
    stats: {
      online_pipelines: 0, pipelines_total: 0, runs_24h: 0, success_rate: 100, rows_written_24h: 0,
      avg_duration_ms: 0, connectors_connected: 0, connectors_total: 0, datasets_total: 0, quality_avg: 100, latest_freshness: '',
    },
    throughput: [], recent_runs: [], top_pipelines: [], connector_health: [], datasets: [], insights: [], activity: [],
  },
  connectors: [],
  pipelines: [],
  runs: [],
  datasets: [],
  agent_history: [],
  toasts: [],
  runProgress: null,
})

let toastSeq = 0

export function toast(message, type = 'success', duration = 3400) {
  const id = ++toastSeq
  state.toasts.push({ id, message, type })
  if (state.toasts.length > MAX_TOASTS) state.toasts.shift()
  if (duration > 0) window.setTimeout(() => dismissToast(id), duration)
  return id
}

export function dismissToast(id) {
  const index = state.toasts.findIndex((item) => item.id === id)
  if (index >= 0) state.toasts.splice(index, 1)
}

function recalculateStaticOverview() {
  const overview = state.overview
  const livePipelines = state.pipelines.filter((item) => item.status === 'online')
  const recentWindow = state.runs.filter((run) => new Date(run.started_at).getTime() >= Date.now() - 86400000)
  const successCount = recentWindow.filter((run) => run.status === 'success').length
  overview.stats.online_pipelines = livePipelines.length
  overview.stats.pipelines_total = state.pipelines.length
  overview.stats.runs_24h = recentWindow.length
  overview.stats.success_rate = recentWindow.length ? Number(((successCount / recentWindow.length) * 100).toFixed(1)) : 100
  overview.stats.rows_written_24h = recentWindow.reduce((sum, run) => sum + Number(run.rows_written || 0), 0)
  overview.stats.connectors_total = state.connectors.length
  overview.stats.connectors_connected = state.connectors.filter((item) => item.status === 'connected').length
  overview.stats.datasets_total = state.datasets.length
  overview.stats.quality_avg = state.datasets.length
    ? Number((state.datasets.reduce((sum, item) => sum + Number(item.quality_score || 0), 0) / state.datasets.length).toFixed(1))
    : 100
  overview.stats.latest_freshness = state.datasets[0]?.freshness_at || new Date().toISOString()
  overview.recent_runs = state.runs.slice(0, 8)
  overview.top_pipelines = livePipelines.slice(0, 5)
  overview.connector_health = [...state.connectors].sort((a, b) => b.health_score - a.health_score).slice(0, 6)
  overview.datasets = state.datasets.slice(0, 5)
}

function persistStatic() {
  if (STATIC_MODE) persistDemoWorkspace(state)
}

function applyBootstrap(data) {
  state.user = data.user || state.user
  state.overview = data.overview || state.overview
  state.connectors = data.connectors || []
  state.pipelines = data.pipelines || []
  state.runs = data.runs || []
  state.datasets = data.datasets || []
  state.agent_history = data.agent_history || []
}

export async function bootstrap(force = false) {
  if (state.ready && !force) return
  state.loading = true
  state.error = ''
  try {
    if (STATIC_MODE) {
      const demo = loadDemoWorkspace()
      const remembered = getStoredUser()
      applyBootstrap(demo)
      state.user = remembered || demo.user
      recalculateStaticOverview()
    } else {
      if (!getToken()) {
        state.user = null
        state.ready = true
        return
      }
      const data = await api.bootstrap()
      applyBootstrap(data)
      state.user = data.user
    }
    state.ready = true
  } catch (error) {
    state.error = error.message || '工作台加载失败'
    if (!STATIC_MODE) {
      clearSession()
      state.user = null
    }
    state.ready = true
  } finally {
    state.loading = false
  }
}

export async function refreshAll() {
  if (STATIC_MODE) {
    recalculateStaticOverview()
    return
  }
  if (!getToken()) return
  const data = await api.bootstrap()
  applyBootstrap(data)
}

export async function refreshOverview() {
  if (STATIC_MODE) {
    recalculateStaticOverview()
    return
  }
  state.overview = await api.overview()
}

export async function login(payload) {
  state.authLoading = true
  try {
    if (STATIC_MODE) {
      await sleep(420)
      const username = String(payload.username || '').trim()
      const allowed = { admin: '兔南管理员', analyst: '数据架构师', operator: '值班工程师' }
      if (!allowed[username] || payload.password !== 'tunan2026') {
        throw new Error('演示账号或密码不正确，请使用 admin / tunan2026')
      }
      const user = { id: username === 'admin' ? 1 : username === 'analyst' ? 2 : 3, username, nickname: allowed[username], role: username === 'analyst' ? 'USER' : 'ADMIN', avatar_color: username === 'analyst' ? '#FF5B2E' : '#2038F5', token: `demo-${username}` }
      setSession(user)
      state.user = user
      if (!state.ready) await bootstrap()
      return user
    }
    const user = await api.login(payload)
    setSession(user)
    state.user = user
    await bootstrap(true)
    return user
  } finally {
    state.authLoading = false
  }
}

export async function register(payload) {
  state.authLoading = true
  try {
    if (STATIC_MODE) {
      await sleep(420)
      if (!payload.username || payload.password.length < 8) throw new Error('账号至少 2 位，密码至少 8 位')
      const user = { id: 99, username: payload.username, nickname: payload.nickname || payload.username, role: 'USER', avatar_color: '#2038F5', token: 'demo-new-user' }
      setSession(user)
      state.user = user
      if (!state.ready) await bootstrap()
      return user
    }
    const user = await api.register(payload)
    setSession(user)
    state.user = user
    await bootstrap(true)
    return user
  } finally {
    state.authLoading = false
  }
}

export function logout() {
  clearSession()
  state.user = STATIC_MODE ? { ...loadDemoWorkspace().user, token: undefined } : null
  state.ready = STATIC_MODE ? true : false
}

export function resetDemo() {
  if (!STATIC_MODE) return
  const fresh = resetDemoWorkspace()
  applyBootstrap(fresh)
  state.user = fresh.user
  recalculateStaticOverview()
  persistStatic()
  toast('演示空间已恢复为初始数据', 'info')
}

export function getConnector(id) {
  return state.connectors.find((item) => item.id === Number(id))
}

export function getPipeline(id) {
  return state.pipelines.find((item) => item.id === Number(id))
}

export function getDataset(id) {
  return state.datasets.find((item) => item.id === Number(id))
}

function stepLogMessage(step, rows) {
  const type = step?.type
  if (type === 'source') return `读取 ${rows.toLocaleString()} 行，字段识别完成`
  if (type === 'agent_map') return '语义映射完成，0 个字段冲突'
  if (type === 'filter') return `过滤完成，保留 ${Math.max(rows - Math.round(rows * 0.08), 0).toLocaleString()} 行`
  if (type === 'dedupe') return '幂等去重完成，未发现重复主键'
  if (type === 'quality') return '质量门通过，规则全部已执行'
  if (type === 'sink') return `写入完成，共 ${rows.toLocaleString()} 行`
  return '转换步骤完成'
}

export async function savePipeline(payload, id = null) {
  const connector = getConnector(payload.source_connector_id)
  if (STATIC_MODE) {
    await sleep(240)
    const nowIso = new Date().toISOString()
    const normalized = {
      ...payload,
      id: id ? Number(id) : Math.max(0, ...state.pipelines.map((item) => item.id)) + 1,
      schedule_enabled: Boolean(payload.schedule_enabled),
      connector_name: connector?.name || '未选择数据源',
      connector_type: connector?.type || '',
      owner_name: state.user?.nickname || '兔南管理员',
      tags: Array.isArray(payload.tags) ? payload.tags : [],
      steps: JSON.parse(JSON.stringify(payload.steps || [])),
      quality_rules: JSON.parse(JSON.stringify(payload.quality_rules || [])),
      updated_at: nowIso,
    }
    if (id) {
      const index = state.pipelines.findIndex((item) => item.id === Number(id))
      if (index < 0) throw new Error('流水线不存在')
      const existing = state.pipelines[index]
      state.pipelines[index] = { ...existing, ...normalized, created_at: existing.created_at || nowIso, last_run_at: existing.last_run_at || null, last_run_status: existing.last_run_status || 'pending', success_rate: existing.success_rate ?? 100, avg_duration_ms: existing.avg_duration_ms ?? 0 }
    } else {
      normalized.created_at = nowIso
      normalized.last_run_at = null
      normalized.last_run_status = 'pending'
      normalized.success_rate = 100
      normalized.avg_duration_ms = 0
      state.pipelines.unshift(normalized)
    }
    recalculateStaticOverview()
    persistStatic()
    return id ? state.pipelines.find((item) => item.id === Number(id)) : state.pipelines[0]
  }
  const saved = id ? await api.updatePipeline(Number(id), payload) : await api.createPipeline(payload)
  await refreshAll()
  return saved
}

export async function deletePipeline(id) {
  if (STATIC_MODE) {
    const index = state.pipelines.findIndex((item) => item.id === Number(id))
    if (index >= 0) state.pipelines.splice(index, 1)
    state.runs = state.runs.filter((run) => run.pipeline_id !== Number(id))
    recalculateStaticOverview()
    persistStatic()
    return
  }
  await api.deletePipeline(Number(id))
  state.pipelines = state.pipelines.filter((item) => item.id !== Number(id))
  await refreshAll()
}

export async function runPipeline(id, trigger = 'manual') {
  const pipeline = getPipeline(id)
  if (!pipeline) throw new Error('流水线不存在')
  if (state.runProgress?.status === 'running') throw new Error('已有一条流水线正在运行，请稍候')

  if (STATIC_MODE) {
    const connector = getConnector(pipeline.source_connector_id)
    const steps = pipeline.steps?.length ? pipeline.steps : [{ id: 'run', type: 'transform', name: '执行流水线' }]
    const sampleRows = connector?.config?.rows?.length || connector?.row_sample_count || 0
    const rowsRead = sampleRows || (pipeline.mode === 'stream' ? 184200 : 46000 + Number(id) * 1280)
    const rejected = sampleRows ? Math.max(0, Math.round(rowsRead * 0.06)) : Math.round(rowsRead * (pipeline.quality_rules?.length ? 0.009 : 0.004))
    const rowsWritten = Math.max(rowsRead - rejected, 0)
    const quality = rejected ? Number((97.6 + (Number(id) % 3) * 0.6).toFixed(1)) : 100
    const startedAt = new Date().toISOString()
    const rawRun = {
      id: Math.max(0, ...state.runs.map((item) => item.id)) + 1,
      pipeline_id: Number(id), pipeline_name: pipeline.name, pipeline_mode: pipeline.mode, trigger,
      status: 'running', started_at: startedAt, finished_at: null, duration_ms: 0,
      rows_read: 0, rows_written: 0, rows_rejected: 0, bytes_processed: 0, quality_score: 100,
      logs: [], error_message: '',
    }
    state.runs.unshift(rawRun)
    const run = state.runs[0]
    state.runProgress = { pipelineId: Number(id), runId: run.id, status: 'running', activeStepIndex: 0, logs: run.logs, stepCount: steps.length }

    try {
      for (let index = 0; index < steps.length; index += 1) {
        await sleep(220 + (index % 2) * 70)
        const item = steps[index]
        const isSource = item.type === 'source'
        const isSink = item.type === 'sink'
        run.rows_read = isSource ? rowsRead : run.rows_read
        run.logs.push({
          time: new Date().toISOString(), step_id: item.id, step: item.name, level: 'success',
          message: stepLogMessage(item, rowsRead), duration_ms: 42 + index * 17,
        })
        run.rows_written = isSink ? rowsWritten : run.rows_written
        state.runProgress = { ...state.runProgress, activeStepIndex: index + 1, logs: run.logs, rowsRead, rowsWritten }
      }
      const duration = 3200 + Number(id) * 160 + steps.length * 85
      run.status = 'success'
      run.finished_at = new Date().toISOString()
      run.duration_ms = duration
      run.rows_read = rowsRead
      run.rows_written = rowsWritten
      run.rows_rejected = rejected
      run.bytes_processed = rowsWritten * 128
      run.quality_score = quality
      pipeline.last_run_at = run.finished_at
      pipeline.last_run_status = 'success'
      pipeline.success_rate = Number(((Number(pipeline.success_rate || 100) * 0.8) + 20).toFixed(1))
      pipeline.avg_duration_ms = Math.round(Number(pipeline.avg_duration_ms || duration) * 0.7 + duration * 0.3)
      pipeline.updated_at = run.finished_at

      const preview = connector?.config?.rows?.length ? connector.config.rows.slice(0, 6) : buildPreviewRows(pipeline)
      const columns = inferDemoColumns(preview)
      const existing = state.datasets.find((item) => item.pipeline_id === Number(id) || item.table_name === pipeline.target_name)
      const datasetPayload = {
        name: existing?.name || `${pipeline.name} · 输出`, table_name: pipeline.target_name || `mart_${id}`, description: pipeline.description,
        domain: pipeline.folder || '生产数据', owner_name: state.user?.nickname || '兔南管理员', source_connector_id: pipeline.source_connector_id,
        connector_name: connector?.name || '演示数据源', pipeline_id: Number(id), pipeline_name: pipeline.name, rows_count: rowsWritten,
        quality_score: quality, freshness_at: run.finished_at, updated_at: run.finished_at, columns, sample: preview,
        lineage: { sources: [connector?.name || '演示数据源'], pipeline: pipeline.name, target: pipeline.target_name, steps: steps.map((item) => item.name) },
      }
      if (existing) Object.assign(existing, datasetPayload)
      else state.datasets.unshift({ id: Math.max(0, ...state.datasets.map((item) => item.id)) + 1, created_at: run.finished_at, ...datasetPayload })
      recalculateStaticOverview()
      persistStatic()
      state.runProgress = { ...state.runProgress, status: 'success', activeStepIndex: steps.length, logs: run.logs, runId: run.id }
      toast(`“${pipeline.name}”运行成功，写入 ${rowsWritten.toLocaleString()} 行`, 'success')
      await sleep(1200)
      if (state.runProgress?.runId === run.id) state.runProgress = null
      return run
    } catch (error) {
      run.status = 'failed'
      run.error_message = error.message || '运行失败'
      run.finished_at = new Date().toISOString()
      run.logs.push({ time: run.finished_at, step: '运行失败', level: 'error', message: run.error_message, duration_ms: 12 })
      state.runProgress = { ...state.runProgress, status: 'failed', logs: run.logs }
      toast(`“${pipeline.name}”运行失败：${run.error_message}`, 'error')
      await sleep(1200)
      state.runProgress = null
      return run
    }
  }

  state.runProgress = { pipelineId: Number(id), status: 'running', activeStepIndex: 0, logs: [], stepCount: pipeline.steps?.length || 4 }
  const timer = window.setInterval(() => {
    if (state.runProgress?.status !== 'running') return
    const max = Math.max((pipeline.steps?.length || 4) - 1, 1)
    state.runProgress.activeStepIndex = Math.min((state.runProgress.activeStepIndex || 0) + 1, max)
  }, 360)
  try {
    const run = await api.runPipeline(Number(id), trigger)
    window.clearInterval(timer)
    state.runs.unshift(run)
    state.runProgress = { ...state.runProgress, status: run.status, activeStepIndex: pipeline.steps?.length || 4, logs: run.logs || [] }
    await refreshAll()
    toast(run.status === 'success' ? `“${pipeline.name}”运行完成` : `运行失败：${run.error_message || '未知错误'}`, run.status === 'success' ? 'success' : 'error')
    window.setTimeout(() => { if (state.runProgress?.status !== 'running') state.runProgress = null }, 1300)
    return run
  } catch (error) {
    window.clearInterval(timer)
    state.runProgress = { ...state.runProgress, status: 'failed', logs: [{ time: new Date().toISOString(), step: '请求失败', level: 'error', message: error.message || '运行失败' }] }
    toast(error.message || '运行失败', 'error')
    throw error
  }
}

export async function createConnector(payload) {
  if (STATIC_MODE) {
    await sleep(460)
    const connector = {
      id: Math.max(0, ...state.connectors.map((item) => item.id)) + 1,
      name: payload.name, type: payload.type, category: payload.category || '数据库', description: payload.description || '',
      status: 'connected', icon_key: payload.icon_key || 'database', color: payload.color || '#2038F5', config: payload.config || {},
      last_sync_at: new Date().toISOString(), health_score: 96, records_synced: 0, row_sample_count: 0,
      created_at: new Date().toISOString(), updated_at: new Date().toISOString(),
    }
    state.connectors.push(connector)
    recalculateStaticOverview()
    persistStatic()
    return connector
  }
  const connector = await api.createConnector(payload)
  state.connectors.push(connector)
  return connector
}

export async function testConnector(id) {
  if (STATIC_MODE) {
    const connector = getConnector(id)
    if (!connector) throw new Error('连接器不存在')
    await sleep(680)
    connector.status = 'connected'
    connector.health_score = 98
    connector.last_sync_at = new Date().toISOString()
    connector.updated_at = connector.last_sync_at
    recalculateStaticOverview()
    persistStatic()
    return connector
  }
  const connector = await api.testConnector(Number(id))
  const index = state.connectors.findIndex((item) => item.id === Number(id))
  if (index >= 0) state.connectors[index] = connector
  return connector
}

export async function uploadConnector(file, name = '', category = '文件') {
  if (STATIC_MODE) {
    const rows = await parseUploadFile(file)
    if (!rows.length) throw new Error('文件里没有可识别的数据行，请检查 CSV 表头或 JSON 格式')
    const extension = file.name.split('.').pop()?.toUpperCase() || 'FILE'
    const connector = {
      id: Math.max(0, ...state.connectors.map((item) => item.id)) + 1,
      name: name.trim() || `CSV · ${file.name.replace(/\.[^.]+$/, '').slice(0, 36)}`, type: extension, category,
      description: `上传文件 ${file.name}，已解析 ${rows.length} 行。`, status: 'connected', icon_key: 'file', color: '#E14B4B',
      config: { filename: file.name, rows }, last_sync_at: new Date().toISOString(), health_score: 100,
      records_synced: rows.length, row_sample_count: rows.length,
      created_at: new Date().toISOString(), updated_at: new Date().toISOString(),
    }
    state.connectors.unshift(connector)
    recalculateStaticOverview()
    persistStatic()
    return connector
  }
  const form = new FormData()
  form.append('file', file)
  form.append('name', name)
  form.append('category', category)
  const connector = await api.uploadConnector(form)
  state.connectors.unshift(connector)
  return connector
}

export async function analyzePrompt(prompt) {
  const clean = String(prompt || '').trim()
  if (clean.length < 6) throw new Error('请把数据需求描述得再具体一点（至少 6 个字）')
  if (STATIC_MODE) {
    await sleep(1650)
    const plan = createDemoPlan(clean)
    plan.session_id = state.agent_history[0]?.id || 1
    plan.reply = '我把需求拆成了一条可执行流水线，并对主键、金额与空值配置了质量门。你可以先在工作室预览，再一键保存运行。'
    const nowIso = new Date().toISOString()
    state.agent_history.unshift({
      id: Math.max(0, ...state.agent_history.map((item) => item.id)) + 1,
      title: clean.slice(0, 26), updated_at: nowIso,
      messages: [{ role: 'user', content: clean, created_at: nowIso }, { role: 'assistant', content: plan.reply, plan, created_at: nowIso }],
    })
    state.agent_history = state.agent_history.slice(0, 12)
    persistStatic()
    return plan
  }
  const plan = await api.agentPlan(clean)
  plan.reply = plan.reply || '方案已生成，可保存到工作室后继续编辑与运行。'
  return plan
}

export async function applyPlan(plan) {
  const payload = {
    name: plan.name || 'Agent 生成的流水线',
    description: plan.description || '由兔南 ETL-Agent 生成',
    folder: 'Agent 工作区',
    status: 'draft',
    schedule: plan.schedule || '手动触发',
    schedule_enabled: false,
    mode: ['batch', 'stream', 'agent'].includes(plan.mode) ? plan.mode : 'agent',
    tags: Array.from(new Set([...(plan.tags || []), 'Agent 生成'])).slice(0, 10),
    source_connector_id: plan.source_connector_id || null,
    target_name: plan.target_name || 'agent_output',
    steps: plan.steps || [],
    quality_rules: plan.quality_rules || [],
  }
  if (STATIC_MODE) {
    return savePipeline(payload, null)
  }
  const pipeline = await api.agentApply(plan, plan.session_id)
  state.pipelines.unshift(pipeline)
  await refreshAll()
  return pipeline
}

export function useTunanStore() {
  return {
    state, toast, dismissToast, bootstrap, refreshAll, refreshOverview, login, register, logout, resetDemo,
    savePipeline, deletePipeline, runPipeline, createConnector, testConnector, uploadConnector, analyzePrompt, applyPlan,
    getConnector, getPipeline, getDataset,
  }
}

export default useTunanStore
