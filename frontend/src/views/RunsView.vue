<template>
  <div class="runs-view">
    <header class="page-head">
      <div class="page-head-copy">
        <p class="page-eyebrow">RUN OBSERVABILITY</p>
        <h1 class="page-title">每次运行，都留下证据。</h1>
        <p class="page-subtitle">从读取行数到质量分，从耗时到逐节点日志，出问题时先定位，再决定重试还是回滚。</p>
      </div>
      <div class="page-actions">
        <button class="btn btn-white" type="button" :disabled="refreshing" @click="refresh"><LoaderCircle v-if="refreshing" :size="15" class="spin" /><RefreshCw v-else :size="15" /> {{ refreshing ? '刷新中…' : '刷新' }}</button>
        <button class="btn btn-cobalt" type="button" @click="router.push('/app/studio/new')"><Plus :size="16" /> 新建流水线</button>
      </div>
    </header>

    <section class="run-summary">
      <article class="run-summary-lead">
        <div class="summary-ring"><svg viewBox="0 0 72 72"><circle cx="36" cy="36" r="29" class="ring-track" /><circle cx="36" cy="36" r="29" class="ring-fill" :style="{ strokeDashoffset: 182 - (182 * summary.successRate) / 100 }" /></svg><div><strong>{{ summary.successRate }}<small>%</small></strong><span>成功率</span></div></div>
        <div><span class="summary-kicker">RUN HEALTH / 24H</span><h2>{{ summary.failed ? '整体稳定，有 1 个异常需要处理' : '所有运行都在健康区间' }}</h2><p>过去 24 小时共执行 {{ summary.total }} 次，写入 {{ compactNumber(summary.rows) }} 行，拦截 {{ formatNumber(summary.rejected) }} 行脏数据。</p></div>
      </article>
      <div class="run-summary-stat"><span><Activity :size="14" /> 运行次数</span><strong>{{ summary.total }}</strong><small>过去 24 小时</small></div>
      <div class="run-summary-stat"><span><Timer :size="14" /> 平均耗时</span><strong>{{ formatDuration(summary.avgDuration) }}</strong><small>单次运行</small></div>
      <div class="run-summary-stat danger"><span><XCircle :size="14" /> 失败次数</span><strong>{{ summary.failed }}</strong><small>{{ summary.failed ? '需要查看日志' : '保持零失败' }}</small></div>
    </section>

    <section class="runs-toolbar panel">
      <div class="input-with-icon runs-search"><Search :size="17" /><input v-model="search" class="input" type="search" placeholder="搜索流水线名称或运行编号…" aria-label="搜索运行记录" /></div>
      <div class="runs-filters" role="group" aria-label="按状态筛选">
        <button v-for="item in statusOptions" :key="item.value" type="button" class="filter-chip" :class="{ active: statusFilter === item.value }" @click="statusFilter = item.value"><i v-if="item.dot" :class="`dot ${item.dot}`"></i>{{ item.label }} <span>{{ countByStatus(item.value) }}</span></button>
      </div>
      <div class="trigger-filter"><Filter :size="14" /><select v-model="triggerFilter" aria-label="按触发方式筛选"><option value="all">全部触发方式</option><option value="schedule">定时调度</option><option value="manual">手动运行</option><option value="api">API 触发</option><option value="agent">Agent 触发</option></select></div>
    </section>

    <section class="runs-list-panel panel">
      <div class="runs-list-head"><span>显示 <b>{{ filteredRuns.length }}</b> 条运行记录</span><span v-if="hasFilters"><button type="button" @click="clearFilters">清除筛选 <X :size="12" /></button></span></div>
      <div class="run-table-scroll">
        <div class="run-table">
          <div class="run-table-head"><span>状态</span><span>流水线</span><span>触发方式</span><span>开始时间</span><span>耗时</span><span>输入 → 输出</span><span>质量分</span><span></span></div>
          <button v-for="run in filteredRuns" :key="run.id" type="button" class="run-row" :class="`run-${run.status}`" @click="openRun(run)">
            <span class="run-state-icon"><CheckCircle2 v-if="run.status === 'success'" :size="17" /><XCircle v-else-if="run.status === 'failed'" :size="17" /><LoaderCircle v-else :size="17" :class="{ spin: run.status === 'running' }" /></span>
            <span class="run-identity"><strong>{{ run.pipeline_name }}</strong><small>RUN-{{ String(run.id).padStart(5, '0') }} · {{ modeLabel(run.pipeline_mode) }}模式</small></span>
            <span><i class="trigger-pill" :class="`trigger-${run.trigger}`">{{ triggerLabel(run.trigger) }}</i></span>
            <span class="run-time"><strong>{{ formatDateTime(run.started_at) }}</strong><small>{{ timeAgo(run.started_at) }}</small></span>
            <span class="run-duration"><strong>{{ formatDuration(run.duration_ms) }}</strong><i><em :style="{ width: `${durationWidth(run.duration_ms)}%` }" :class="`bar-${run.status}`"></em></i></span>
            <span class="run-rows"><strong>{{ formatNumber(run.rows_written) }}</strong><small>{{ formatNumber(run.rows_read) }} 读取 · {{ formatNumber(run.rows_rejected) }} 拦截</small></span>
            <span class="run-quality"><strong>{{ run.status === 'failed' ? '—' : run.quality_score }}</strong><i v-if="run.status !== 'failed'"><em :style="{ width: `${run.quality_score}%` }"></em></i></span>
            <span class="run-open"><ChevronRight :size="17" /></span>
          </button>
        </div>
      </div>
      <div v-if="!filteredRuns.length" class="empty-state"><span><Activity :size="24" /></span><strong>没有符合条件的运行记录</strong><p>清除筛选看看全部记录，或者到流水线库手动运行一条。</p><button class="btn btn-ghost btn-sm" type="button" @click="clearFilters">清除筛选</button></div>
    </section>

    <Teleport to="body">
      <Transition name="drawer">
        <div v-if="selectedRun" class="drawer-layer" role="dialog" aria-modal="true" :aria-label="`运行详情 ${selectedRun.pipeline_name}`">
          <button class="drawer-backdrop" type="button" aria-label="关闭运行详情" @click="selectedRun = null"></button>
          <aside class="drawer-panel run-drawer">
            <header class="drawer-head">
              <div><span class="drawer-kicker">RUN-{{ String(selectedRun.id).padStart(5, '0') }}</span><h2>{{ selectedRun.pipeline_name }}</h2><p>{{ formatDateTime(selectedRun.started_at) }} · {{ triggerLabel(selectedRun.trigger) }}触发</p></div>
              <div class="drawer-head-actions"><StatusPill :status="selectedRun.status" /><button class="icon-btn" type="button" aria-label="关闭" @click="selectedRun = null"><X :size="19" /></button></div>
            </header>
            <div class="drawer-body">
              <div class="drawer-metrics"><div><span>耗时</span><strong>{{ formatDuration(selectedRun.duration_ms) }}</strong></div><div><span>读取</span><strong>{{ formatNumber(selectedRun.rows_read) }}</strong></div><div><span>写入</span><strong>{{ formatNumber(selectedRun.rows_written) }}</strong></div><div><span>质量分</span><strong>{{ selectedRun.status === 'failed' ? '—' : selectedRun.quality_score }}</strong></div></div>
              <div v-if="selectedRun.status === 'failed' && selectedRun.error_message" class="run-error-box"><AlertTriangle :size="17" /><div><strong>运行失败原因</strong><p>{{ selectedRun.error_message }}</p></div></div>
              <div class="drawer-section-head"><h3>节点执行日志</h3><span>{{ selectedRun.logs?.length || 0 }} 条</span></div>
              <div class="run-log-timeline">
                <div v-for="(log, index) in selectedRun.logs" :key="index" class="timeline-item" :class="log.level">
                  <div class="timeline-rail"><i><Check v-if="log.level !== 'error'" :size="12" /><X v-else :size="12" /></i><span v-if="index < selectedRun.logs.length - 1"></span></div>
                  <div class="timeline-copy"><div><strong>{{ log.step }}</strong><em>{{ log.duration_ms }}ms</em></div><p>{{ log.message }}</p><small>{{ formatTime(log.time) }}</small></div>
                </div>
              </div>
              <div class="drawer-info-grid"><div><span>字节处理量</span><strong>{{ compactNumber(selectedRun.bytes_processed) }} B</strong></div><div><span>拦截行数</span><strong>{{ formatNumber(selectedRun.rows_rejected) }}</strong></div><div><span>运行模式</span><strong>{{ modeLabel(selectedRun.pipeline_mode) }}</strong></div><div><span>触发方式</span><strong>{{ triggerLabel(selectedRun.trigger) }}</strong></div></div>
            </div>
            <footer class="drawer-foot"><button class="btn btn-ghost" type="button" @click="openStudio(selectedRun.pipeline_id)">在工作室打开</button><button class="btn btn-cobalt" type="button" :disabled="rerunning || state.runProgress?.status === 'running'" @click="rerun"><LoaderCircle v-if="rerunning" :size="14" class="spin" /><RotateCcw v-else :size="14" /> {{ rerunning ? '重新运行中…' : '再次运行' }}</button></footer>
          </aside>
        </div>
      </Transition>
    </Teleport>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  Activity, AlertTriangle, Check, CheckCircle2, ChevronRight, Filter, LoaderCircle, Plus, RefreshCw, RotateCcw, Search,
  Timer, X, XCircle,
} from 'lucide-vue-next'
import StatusPill from '../components/StatusPill.vue'
import { state, refreshAll, runPipeline, toast } from '../lib/store'
import { compactNumber, formatDateTime, formatDuration, formatNumber, formatTime, modeLabel, timeAgo, triggerLabel } from '../lib/format'

const route = useRoute()
const router = useRouter()
const search = ref('')
const statusFilter = ref('all')
const triggerFilter = ref('all')
const refreshing = ref(false)
const rerunning = ref(false)
const selectedRun = ref(null)

const statusOptions = [
  { value: 'all', label: '全部' }, { value: 'success', label: '成功', dot: 'green' },
  { value: 'failed', label: '失败', dot: 'red' }, { value: 'running', label: '运行中' },
]
const recent24Runs = computed(() => state.runs.filter((run) => new Date(run.started_at).getTime() >= Date.now() - 86400000))
const summary = computed(() => {
  const runs = recent24Runs.value
  const success = runs.filter((run) => run.status === 'success').length
  const failed = runs.filter((run) => run.status === 'failed').length
  return {
    total: runs.length,
    successRate: runs.length ? Number(((success / runs.length) * 100).toFixed(1)) : 100,
    avgDuration: runs.length ? Math.round(runs.reduce((sum, run) => sum + Number(run.duration_ms || 0), 0) / runs.length) : 0,
    rows: runs.reduce((sum, run) => sum + Number(run.rows_written || 0), 0),
    rejected: runs.reduce((sum, run) => sum + Number(run.rows_rejected || 0), 0),
    failed,
  }
})
const maxDuration = computed(() => Math.max(...state.runs.map((run) => Number(run.duration_ms || 0)), 1))
const filteredRuns = computed(() => {
  const keyword = search.value.trim().toLowerCase()
  return state.runs.filter((run) => {
    if (statusFilter.value !== 'all' && run.status !== statusFilter.value) return false
    if (triggerFilter.value !== 'all' && run.trigger !== triggerFilter.value) return false
    if (!keyword) return true
    return `${run.pipeline_name} run-${run.id} ${run.trigger}`.toLowerCase().includes(keyword)
  })
})
const hasFilters = computed(() => Boolean(search.value || statusFilter.value !== 'all' || triggerFilter.value !== 'all'))

function countByStatus(value) { return value === 'all' ? state.runs.length : state.runs.filter((run) => run.status === value).length }
function durationWidth(ms) { return Math.max(5, Math.min(100, (Number(ms || 0) / maxDuration.value) * 100)) }
function openRun(run) { selectedRun.value = run }
function openStudio(id) { selectedRun.value = null; router.push(`/app/studio/${id}`) }
function clearFilters() { search.value = ''; statusFilter.value = 'all'; triggerFilter.value = 'all' }
async function refresh() {
  refreshing.value = true
  try { await refreshAll(); toast('运行记录已刷新', 'info') } catch (error) { toast(error.message || '刷新失败', 'error') } finally { refreshing.value = false }
}
async function rerun() {
  if (!selectedRun.value || rerunning.value) return
  const pipelineId = selectedRun.value.pipeline_id
  rerunning.value = true
  try {
    const run = await runPipeline(pipelineId)
    selectedRun.value = run
    toast(run.status === 'success' ? '重新运行完成' : `重新运行失败：${run.error_message || ''}`, run.status === 'success' ? 'success' : 'error')
  } catch (error) { toast(error.message || '重新运行失败', 'error') } finally { rerunning.value = false }
}
onMounted(() => { if (route.query.status && ['success', 'failed', 'running'].includes(route.query.status)) statusFilter.value = route.query.status })
</script>

<style scoped>
.run-summary { display: grid; grid-template-columns: 1.7fr repeat(3, .62fr); background: #fff; border: 1px solid var(--line); border-radius: 21px; overflow: hidden; margin-bottom: 17px; box-shadow: 0 8px 26px rgba(13, 19, 33, .045); }
.run-summary-lead { display: flex; align-items: center; gap: 19px; padding: 21px 24px; background: var(--ink); color: #fff; }
.summary-ring { position: relative; width: 76px; height: 76px; flex: 0 0 auto; }
.summary-ring svg { width: 100%; height: 100%; transform: rotate(-90deg); }
.summary-ring circle { fill: none; stroke-width: 6; }
.ring-track { stroke: rgba(255, 255, 255, .13); }
.ring-fill { stroke: #5FE6B2; stroke-linecap: round; stroke-dasharray: 182; transition: stroke-dashoffset .5s ease; }
.summary-ring > div { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; }
.summary-ring strong { font-family: var(--font-display); font-size: 18px; line-height: 1; letter-spacing: -.04em; }
.summary-ring strong small { font-size: 8px; font-weight: 400; color: #A8B4CD; }
.summary-ring span { margin-top: 3px; color: #8E9BB6; font-size: 7px; }
.run-summary-lead > div:last-child { min-width: 0; }
.summary-kicker { font-family: var(--font-display); font-size: 8px; font-weight: 650; letter-spacing: .12em; color: #7D8EAD; }
.run-summary-lead h2 { margin: 6px 0 5px; font-size: 17px; letter-spacing: -.025em; }
.run-summary-lead p { margin: 0; color: #94A1BA; font-size: 10px; line-height: 1.6; }
.run-summary-stat { padding: 20px 19px; border-left: 1px solid var(--line-soft); display: flex; flex-direction: column; justify-content: center; }
.run-summary-stat > span { display: inline-flex; align-items: center; gap: 5px; color: #7F8BA1; font-size: 9px; font-weight: 600; }
.run-summary-stat strong { margin-top: 8px; font-family: var(--font-display); font-size: 23px; line-height: 1; letter-spacing: -.04em; }
.run-summary-stat small { margin-top: 6px; color: #929CB0; font-size: 8px; }
.run-summary-stat.danger strong { color: var(--signal); }
.runs-toolbar { display: flex; align-items: center; gap: 13px; flex-wrap: wrap; padding: 13px; border-radius: 16px; margin-bottom: 13px; }
.runs-search { flex: 1 1 240px; min-width: 220px; }
.runs-search .input { min-height: 38px; background: #F8FAFD; border-color: transparent; }
.runs-search .input:focus { background: #fff; border-color: var(--cobalt); }
.runs-filters { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.runs-filters .dot { width: 6px; height: 6px; border-radius: 50%; }
.dot.green { background: #16A76D; } .dot.red { background: #E14C3A; }
.trigger-filter { display: flex; align-items: center; gap: 4px; color: #7C889E; }
.trigger-filter select { border: 0; outline: 0; background: transparent; color: #5C6880; font-size: 11px; font-weight: 600; cursor: pointer; }
.runs-list-panel { overflow: hidden; }
.runs-list-head { display: flex; justify-content: space-between; align-items: center; padding: 14px 18px; color: #7E899F; font-size: 10px; border-bottom: 1px solid var(--line-soft); }
.runs-list-head b { color: var(--ink); font-family: var(--font-display); }
.runs-list-head button { display: inline-flex; align-items: center; gap: 4px; background: transparent; color: var(--cobalt); font-size: 10px; font-weight: 650; }
.run-table-scroll { overflow-x: auto; }
.run-table { min-width: 1000px; }
.run-table-head, .run-row { display: grid; grid-template-columns: 42px minmax(155px, 1.35fr) 70px 120px 105px minmax(125px, .9fr) 70px 20px; align-items: center; gap: 12px; padding: 0 17px; text-align: left; }
.run-table-head { height: 34px; background: #F7F9FC; color: #8A95AA; font-size: 9px; font-weight: 650; letter-spacing: .03em; border-bottom: 1px solid var(--line-soft); }
.run-row { width: 100%; min-height: 73px; background: #fff; border-bottom: 1px solid var(--line-soft); transition: background-color .15s ease; }
.run-row:hover { background: #F8FAFE; }
.run-row:last-child { border-bottom: 0; border-radius: 0 0 20px 20px; }
.run-state-icon { width: 31px; height: 31px; display: inline-flex; align-items: center; justify-content: center; border-radius: 9px; background: var(--success-soft); color: var(--success); }
.run-failed .run-state-icon { background: var(--danger-soft); color: var(--danger); }
.run-running .run-state-icon { background: var(--cobalt-soft); color: var(--cobalt); }
.run-identity { min-width: 0; display: flex; flex-direction: column; gap: 3px; }
.run-identity strong { color: var(--ink); font-size: 12px; font-weight: 640; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.run-identity small { color: #8D97AC; font-family: var(--font-display); font-size: 8px; }
.trigger-pill { display: inline-flex; padding: 3px 7px; border-radius: 6px; background: #F0F3F8; color: #657189; font-size: 9px; font-weight: 600; font-style: normal; }
.trigger-schedule { background: #EEF1FF; color: #334BC6; } .trigger-agent { background: var(--signal-soft); color: var(--signal); } .trigger-api { background: var(--purple-soft); color: var(--purple); }
.run-time { display: flex; flex-direction: column; gap: 2px; }
.run-time strong { color: #47536C; font-family: var(--font-display); font-size: 10px; font-weight: 500; }
.run-time small { color: #929CB0; font-size: 8px; }
.run-duration strong { display: block; font-family: var(--font-display); font-size: 10px; font-weight: 600; }
.run-duration i { display: block; width: 76px; height: 4px; margin-top: 5px; border-radius: 99px; background: #E8ECF3; overflow: hidden; }
.run-duration em { display: block; height: 100%; border-radius: inherit; background: var(--cobalt); }
.run-duration em.bar-failed { background: var(--signal); }
.run-rows strong { display: block; font-family: var(--font-display); font-size: 11px; color: var(--ink); }
.run-rows small { display: block; margin-top: 3px; color: #8B96AA; font-size: 8px; white-space: nowrap; }
.run-quality strong { display: block; font-family: var(--font-display); font-size: 11px; }
.run-quality i { display: block; width: 44px; height: 4px; margin-top: 5px; border-radius: 99px; background: #E8ECF3; overflow: hidden; }
.run-quality em { display: block; height: 100%; border-radius: inherit; background: #18A66C; }
.run-open { color: #A1AABD; }
.drawer-kicker { font-family: var(--font-display); font-size: 9px; font-weight: 650; letter-spacing: .08em; color: var(--cobalt); }
.drawer-head-actions { display: flex; align-items: center; gap: 6px; flex: 0 0 auto; }
.drawer-metrics { display: grid; grid-template-columns: repeat(4, 1fr); border: 1px solid var(--line); border-radius: 13px; overflow: hidden; margin-bottom: 17px; }
.drawer-metrics > div { padding: 12px 10px; border-left: 1px solid var(--line-soft); }
.drawer-metrics > div:first-child { border-left: 0; }
.drawer-metrics span { display: block; color: #8590A6; font-size: 8px; }
.drawer-metrics strong { display: block; margin-top: 5px; font-family: var(--font-display); font-size: 15px; letter-spacing: -.02em; }
.run-error-box { display: flex; align-items: flex-start; gap: 9px; margin-bottom: 17px; padding: 12px 13px; border-radius: 11px; background: var(--danger-soft); border: 1px solid #F5CBC5; color: #A92F22; }
.run-error-box svg { flex: 0 0 auto; margin-top: 1px; }
.run-error-box strong { display: block; font-size: 11px; }
.run-error-box p { margin: 3px 0 0; font-size: 10px; line-height: 1.6; color: #B94B3E; }
.drawer-section-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 11px; }
.drawer-section-head h3 { margin: 0; font-size: 13px; }
.drawer-section-head span { color: #8B96AA; font-family: var(--font-display); font-size: 9px; }
.run-log-timeline { display: flex; flex-direction: column; margin-bottom: 18px; }
.timeline-item { display: grid; grid-template-columns: 24px 1fr; gap: 9px; }
.timeline-rail { display: flex; flex-direction: column; align-items: center; }
.timeline-rail i { width: 22px; height: 22px; display: inline-flex; align-items: center; justify-content: center; border-radius: 50%; background: var(--success-soft); color: var(--success); }
.timeline-item.error .timeline-rail i { background: var(--danger-soft); color: var(--danger); }
.timeline-rail span { flex: 1; width: 1px; margin: 3px 0; background: #DDE2EC; }
.timeline-copy { padding-bottom: 16px; }
.timeline-copy > div { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
.timeline-copy strong { font-size: 11px; }
.timeline-copy em { font-family: var(--font-display); font-size: 9px; font-style: normal; color: #8B96AA; }
.timeline-copy p { margin: 4px 0 2px; color: #5F6B82; font-size: 10px; line-height: 1.6; }
.timeline-item.error .timeline-copy p { color: #B14133; }
.timeline-copy small { color: #9BA5B7; font-family: var(--font-display); font-size: 8px; }
.drawer-info-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; padding-top: 15px; border-top: 1px solid var(--line-soft); }
.drawer-info-grid > div { padding: 10px; border-radius: 9px; background: #F5F7FB; }
.drawer-info-grid span { display: block; color: #8A95AA; font-size: 8px; }
.drawer-info-grid strong { display: block; margin-top: 4px; font-size: 10px; }
@media (max-width: 1080px) { .run-summary { grid-template-columns: 1fr 1fr 1fr; } .run-summary-lead { grid-column: 1 / -1; } .run-summary-stat { border-top: 1px solid var(--line-soft); } .run-summary-stat:nth-child(2) { border-left: 0; } }
@media (max-width: 650px) { .run-summary { grid-template-columns: 1fr; } .run-summary-lead { grid-column: auto; padding: 19px; } .run-summary-stat { border-left: 0; border-top: 1px solid var(--line-soft); padding: 15px 19px; } .summary-ring { width: 62px; height: 62px; } .run-summary-lead h2 { font-size: 15px; } .drawer-metrics { grid-template-columns: 1fr 1fr; } .drawer-metrics > div:nth-child(3) { border-left: 0; border-top: 1px solid var(--line-soft); } .drawer-metrics > div:nth-child(4) { border-top: 1px solid var(--line-soft); } }
</style>
