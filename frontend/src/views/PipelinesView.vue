<template>
  <div class="pipelines-view">
    <header class="page-head">
      <div class="page-head-copy">
        <p class="page-eyebrow">PIPELINE LIBRARY</p>
        <h1 class="page-title">把每条数据链路，管得明明白白。</h1>
        <p class="page-subtitle">这里是你的流水线资产库。按状态和业务域筛选，直接看节点、运行，或者进入工作室继续编排。</p>
      </div>
      <div class="page-actions">
        <button class="btn btn-white" type="button" @click="router.push('/app/agent')"><Sparkles :size="16" /> 让 Agent 生成</button>
        <button class="btn btn-cobalt" type="button" @click="router.push('/app/studio/new')"><Plus :size="16" /> 新建流水线</button>
      </div>
    </header>

    <section class="pipeline-summary">
      <div class="summary-lead">
        <span class="summary-kicker">LIVE INVENTORY</span>
        <strong>{{ state.pipelines.length }}</strong>
        <span>条流水线资产</span>
      </div>
      <div class="summary-stat"><span><i class="dot green"></i> 在线运行</span><strong>{{ statusCounts.online }}</strong><small>持续产出中</small></div>
      <div class="summary-stat"><span><i class="dot amber"></i> 已暂停</span><strong>{{ statusCounts.paused }}</strong><small>等待重新启用</small></div>
      <div class="summary-stat"><span><i class="dot gray"></i> 草稿</span><strong>{{ statusCounts.draft }}</strong><small>Agent 与手工新建</small></div>
      <div class="summary-stat summary-quality"><span>平均成功率</span><strong>{{ averageSuccess }}%</strong><small>过去 30 天窗口</small></div>
    </section>

    <section class="pipeline-toolbar panel">
      <div class="toolbar-search input-with-icon"><Search :size="17" /><input v-model="search" class="input" type="search" placeholder="搜索流水线名称、描述或标签…" aria-label="搜索流水线" /></div>
      <div class="toolbar-filters" role="group" aria-label="按状态筛选">
        <button v-for="item in statusFilters" :key="item.value" type="button" class="filter-chip" :class="{ active: statusFilter === item.value }" @click="statusFilter = item.value"><span v-if="item.dot" :class="`dot ${item.dot}`"></span>{{ item.label }} <span>{{ statusCounts[item.value] ?? state.pipelines.length }}</span></button>
      </div>
      <div class="toolbar-folder">
        <Layers3 :size="15" />
        <select v-model="folderFilter" class="folder-select" aria-label="按业务域筛选">
          <option value="all">全部业务域</option>
          <option v-for="folder in folders" :key="folder" :value="folder">{{ folder }}</option>
        </select>
      </div>
    </section>

    <div class="pipeline-results-head"><span>显示 <b>{{ filteredPipelines.length }}</b> 条结果</span><span v-if="search || statusFilter !== 'all' || folderFilter !== 'all'"><button type="button" @click="clearFilters">清除筛选 <X :size="12" /></button></span></div>

    <section v-if="filteredPipelines.length" class="pipeline-deck">
      <article v-for="(pipeline, index) in filteredPipelines" :key="pipeline.id" class="pipeline-card" :class="`status-${pipeline.status}`" @click="openPipeline(pipeline.id)">
        <div class="pipeline-card-index">
          <span>{{ String(index + 1).padStart(2, '0') }}</span>
          <i :class="`mode-${pipeline.mode}`"><component :is="modeIcon(pipeline.mode)" :size="15" /></i>
        </div>

        <div class="pipeline-card-main">
          <div class="pipeline-card-title">
            <div class="pipeline-title-copy">
              <div class="pipeline-title-row"><h2>{{ pipeline.name }}</h2><StatusPill v-if="isRunning(pipeline.id)" status="running" label="正在运行" /><StatusPill v-else :status="pipeline.status" /></div>
              <p>{{ pipeline.description }}</p>
            </div>
            <div class="pipeline-tags"><span v-for="tag in pipeline.tags.slice(0, 4)" :key="tag" class="pipeline-tag">{{ tag }}</span><span class="pipeline-tag folder-tag">{{ pipeline.folder }}</span></div>
          </div>

          <div class="pipeline-flow-wrap">
            <div class="flow-caption"><span>执行拓扑</span><em>{{ pipeline.steps.length }} 个节点</em></div>
            <div class="pipeline-flow">
              <template v-for="(step, stepIndex) in pipeline.steps" :key="step.id">
                <div class="flow-step" :class="[`type-${step.type}`, { active: isRunning(pipeline.id) && state.runProgress.activeStepIndex === stepIndex, done: isRunning(pipeline.id) && state.runProgress.activeStepIndex > stepIndex }]" :title="step.name">
                  <span><component :is="stepIcon(step.type)" :size="14" /></span>
                  <small>{{ shortStepName(step.name) }}</small>
                </div>
                <i v-if="stepIndex < pipeline.steps.length - 1" class="flow-link"></i>
              </template>
            </div>
          </div>
        </div>

        <div class="pipeline-card-meta">
          <div class="meta-block">
            <span class="meta-label">数据源与目标</span>
            <div class="meta-source"><ConnectorIcon :icon-key="connectorIcon(pipeline.source_connector_id)" :color="connectorColor(pipeline.source_connector_id)" :size="16" /><div><strong>{{ pipeline.connector_name || '未选择数据源' }}</strong><small>→ {{ pipeline.target_name }}</small></div></div>
          </div>
          <div class="meta-row"><span><Clock3 :size="13" /> {{ relativeSchedule(pipeline.schedule) }}</span><span><ShieldCheck :size="13" /> {{ pipeline.quality_rules.length }} 条质量规则</span></div>
          <div class="meta-stats">
            <div><span>成功率</span><strong>{{ pipeline.success_rate }}%</strong><i><em :style="{ width: `${pipeline.success_rate}%` }"></em></i></div>
            <div><span>最近运行</span><strong class="time-strong">{{ timeAgo(pipeline.last_run_at) }}</strong><small>平均 {{ formatDuration(pipeline.avg_duration_ms) }}</small></div>
          </div>
        </div>

        <div class="pipeline-card-actions">
          <button class="btn btn-white btn-sm" type="button" :disabled="state.runProgress?.status === 'running'" @click.stop="run(pipeline)">
            <LoaderCircle v-if="isRunning(pipeline.id)" :size="14" class="spin" /><Play v-else :size="13" fill="currentColor" /> {{ isRunning(pipeline.id) ? '运行中' : '立即运行' }}
          </button>
          <button class="btn btn-cobalt btn-sm" type="button" @click.stop="openPipeline(pipeline.id)">打开工作室 <ArrowUpRight :size="14" /></button>
        </div>
      </article>
    </section>

    <section v-else class="empty-state panel">
      <span><Workflow :size="24" /></span>
      <strong>没有符合条件的流水线</strong>
      <p>换一个关键词或状态筛选，也可以直接新建一条流水线。</p>
      <div class="empty-actions"><button class="btn btn-ghost btn-sm" type="button" @click="clearFilters">清除筛选</button><button class="btn btn-cobalt btn-sm" type="button" @click="router.push('/app/studio/new')"><Plus :size="14" /> 新建流水线</button></div>
    </section>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  ArrowUpRight, Braces, CircleDot, Clock3, CopyCheck, Database, Filter, HardDriveDownload, Layers3, LoaderCircle,
  Play, Plus, RefreshCw, Search, ShieldCheck, Sigma, Sparkles, WandSparkles, Workflow, X,
} from 'lucide-vue-next'
import ConnectorIcon from '../components/ConnectorIcon.vue'
import StatusPill from '../components/StatusPill.vue'
import { state, runPipeline, toast } from '../lib/store'
import { formatDuration, relativeSchedule, timeAgo } from '../lib/format'

const router = useRouter()
const search = ref('')
const statusFilter = ref('all')
const folderFilter = ref('all')

const statusFilters = [
  { value: 'all', label: '全部' }, { value: 'online', label: '运行中', dot: 'green' },
  { value: 'paused', label: '已暂停', dot: 'amber' }, { value: 'draft', label: '草稿', dot: 'gray' },
]
const statusCounts = computed(() => {
  const counts = { all: state.pipelines.length, online: 0, paused: 0, draft: 0, error: 0 }
  state.pipelines.forEach((item) => { counts[item.status] = (counts[item.status] || 0) + 1 })
  return counts
})
const folders = computed(() => [...new Set(state.pipelines.map((item) => item.folder).filter(Boolean))])
const filteredPipelines = computed(() => {
  const keyword = search.value.trim().toLowerCase()
  return state.pipelines.filter((item) => {
    if (statusFilter.value !== 'all' && item.status !== statusFilter.value) return false
    if (folderFilter.value !== 'all' && item.folder !== folderFilter.value) return false
    if (!keyword) return true
    return `${item.name} ${item.description} ${(item.tags || []).join(' ')} ${item.connector_name || ''}`.toLowerCase().includes(keyword)
  })
})
const averageSuccess = computed(() => state.pipelines.length
  ? (state.pipelines.reduce((sum, item) => sum + Number(item.success_rate || 0), 0) / state.pipelines.length).toFixed(1)
  : '0.0')

const iconMap = { source: Database, agent_map: Sparkles, filter: Filter, dedupe: CopyCheck, cast: Braces, derive: WandSparkles, aggregate: Sigma, quality: ShieldCheck, sink: HardDriveDownload, sort: Layers3, limit: Layers3, transform: Sparkles }
const stepIcon = (type) => iconMap[type] || Sparkles
const modeIcon = (mode) => ({ stream: RefreshCw, batch: Clock3, agent: Sparkles }[mode] || Workflow)
const shortStepName = (name = '') => name.replace(/^Agent\s*·\s*/, '').replace(/^读取\s*·\s*/, '读取 ').slice(0, 8)
const isRunning = (id) => state.runProgress?.pipelineId === id && state.runProgress?.status === 'running'
const connectorIcon = (id) => state.connectors.find((item) => item.id === id)?.icon_key || 'database'
const connectorColor = (id) => state.connectors.find((item) => item.id === id)?.color || '#2038F5'

function openPipeline(id) { router.push(`/app/studio/${id}`) }
function clearFilters() { search.value = ''; statusFilter.value = 'all'; folderFilter.value = 'all' }
async function run(pipeline) {
  try { await runPipeline(pipeline.id) } catch (error) { toast(error.message || '运行失败', 'error') }
}
</script>

<style scoped>
.pipeline-summary { display: grid; grid-template-columns: 1.3fr repeat(4, 1fr); border-radius: 20px; overflow: hidden; background: #fff; border: 1px solid var(--line); box-shadow: 0 8px 26px rgba(13, 19, 33, .045); margin-bottom: 18px; }
.summary-lead { display: flex; align-items: baseline; flex-wrap: wrap; gap: 8px; padding: 22px 24px; background: var(--ink); color: #fff; }
.summary-kicker { width: 100%; font-family: var(--font-display); font-size: 8px; font-weight: 650; letter-spacing: .12em; color: #8C99B3; }
.summary-lead strong { font-family: var(--font-display); font-size: 34px; line-height: 1; letter-spacing: -.05em; }
.summary-lead > span:last-child { color: #A9B4CA; font-size: 12px; }
.summary-stat { position: relative; padding: 21px 20px; border-left: 1px solid var(--line-soft); }
.summary-stat > span { display: flex; align-items: center; gap: 6px; color: #748097; font-size: 10px; font-weight: 600; }
.summary-stat > strong { display: block; margin-top: 8px; font-family: var(--font-display); font-size: 25px; line-height: 1; letter-spacing: -.04em; }
.summary-stat > small { display: block; margin-top: 6px; color: #97A1B4; font-size: 9px; }
.dot { display: inline-block; width: 6px; height: 6px; flex: 0 0 auto; border-radius: 50%; }
.dot.green { background: #16A76D; } .dot.amber { background: #ED9A36; } .dot.gray { background: #A4ADBE; }
.summary-quality { background: #FAFBFE; }
.summary-quality > strong { color: var(--cobalt); }
.pipeline-toolbar { display: flex; align-items: center; gap: 13px; padding: 13px; border-radius: 16px; margin-bottom: 13px; flex-wrap: wrap; }
.toolbar-search { flex: 1 1 240px; min-width: 220px; }
.toolbar-search .input { min-height: 38px; background: #F9FAFD; border-color: transparent; }
.toolbar-search .input:focus { background: #fff; border-color: var(--cobalt); }
.toolbar-filters { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.toolbar-folder { display: flex; align-items: center; gap: 6px; color: #78849A; }
.folder-select { min-height: 34px; padding: 0 28px 0 8px; border: 0; outline: 0; background: transparent; color: #58647A; font-size: 11px; font-weight: 600; cursor: pointer; }
.pipeline-results-head { display: flex; align-items: center; justify-content: space-between; gap: 14px; margin: 0 2px 10px; color: #7C879E; font-size: 11px; }
.pipeline-results-head b { color: var(--ink); font-family: var(--font-display); }
.pipeline-results-head button { display: inline-flex; align-items: center; gap: 4px; background: transparent; color: var(--cobalt); font-size: 10px; font-weight: 650; }
.pipeline-deck { display: flex; flex-direction: column; gap: 12px; }
.pipeline-card { position: relative; display: grid; grid-template-columns: 50px minmax(0, 1.55fr) minmax(225px, .72fr) 142px; gap: 0; background: #fff; border: 1px solid var(--line); border-radius: 19px; overflow: hidden; cursor: pointer; transition: transform .18s ease, box-shadow .18s ease, border-color .18s ease; }
.pipeline-card:hover { transform: translateY(-2px); border-color: #C4CCDF; box-shadow: 0 16px 34px rgba(13, 19, 33, .09); }
.pipeline-card::before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 3px; background: #B7C0D3; }
.pipeline-card.status-online::before { background: #16A76D; }
.pipeline-card.status-paused::before { background: #EB9A39; }
.pipeline-card.status-draft::before { background: #9EA8BB; }
.pipeline-card-index { padding: 20px 0 18px 14px; display: flex; flex-direction: column; align-items: center; gap: 13px; border-right: 1px solid var(--line-soft); }
.pipeline-card-index > span { font-family: var(--font-display); font-size: 10px; font-weight: 650; color: #98A2B5; }
.pipeline-card-index > i { width: 30px; height: 30px; display: inline-flex; align-items: center; justify-content: center; border-radius: 9px; font-style: normal; background: #F0F3F9; color: #68748B; }
.pipeline-card-index > i.mode-stream { background: var(--purple-soft); color: var(--purple); }
.pipeline-card-index > i.mode-agent { background: var(--signal-soft); color: var(--signal); }
.pipeline-card-index > i.mode-batch { background: var(--cobalt-soft); color: var(--cobalt); }
.pipeline-card-main { min-width: 0; padding: 20px 22px 18px; }
.pipeline-card-title { display: flex; align-items: flex-start; justify-content: space-between; gap: 18px; }
.pipeline-title-copy { min-width: 0; }
.pipeline-title-row { display: flex; align-items: center; gap: 9px; flex-wrap: wrap; }
.pipeline-title-row h2 { margin: 0; font-size: 17px; letter-spacing: -.025em; }
.pipeline-title-copy p { max-width: 680px; margin: 6px 0 0; color: #69758C; font-size: 12px; line-height: 1.55; display: -webkit-box; -webkit-line-clamp: 1; -webkit-box-orient: vertical; overflow: hidden; }
.pipeline-tags { display: flex; align-items: center; justify-content: flex-end; gap: 5px; flex-wrap: wrap; flex: 0 0 auto; max-width: 210px; }
.pipeline-tag { padding: 3px 7px; border-radius: 6px; background: #F1F4F9; color: #617089; font-size: 9px; font-weight: 600; white-space: nowrap; }
.pipeline-tag.folder-tag { background: var(--cobalt-soft); color: var(--cobalt-deep); }
.pipeline-flow-wrap { margin-top: 17px; }
.flow-caption { display: flex; align-items: center; gap: 7px; color: #8E98AC; font-size: 9px; }
.flow-caption em { font-style: normal; color: #A0AABD; }
.pipeline-flow { display: flex; align-items: center; gap: 0; margin-top: 6px; overflow-x: auto; padding-bottom: 3px; scrollbar-width: none; }
.pipeline-flow::-webkit-scrollbar { display: none; }
.flow-step { flex: 0 0 auto; display: flex; align-items: center; gap: 5px; padding: 5px 7px 5px 5px; border-radius: 8px; background: #F7F9FC; border: 1px solid #E8ECF3; color: #657189; transition: all .2s ease; }
.flow-step > span { width: 21px; height: 21px; display: inline-flex; align-items: center; justify-content: center; border-radius: 6px; background: #fff; color: #6A768D; }
.flow-step small { max-width: 58px; font-size: 9px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.flow-step.type-source > span, .flow-step.type-sink > span { color: var(--cobalt); background: var(--cobalt-soft); }
.flow-step.type-agent_map > span, .flow-step.type-quality > span { color: var(--signal); background: var(--signal-soft); }
.flow-step.active { border-color: var(--cobalt); background: var(--cobalt-soft); color: var(--cobalt); box-shadow: 0 0 0 3px rgba(32, 56, 245, .09); }
.flow-step.done { border-color: #C8EBDD; background: #F0FBF6; color: var(--success); }
.flow-link { flex: 0 0 12px; height: 1px; background: repeating-linear-gradient(90deg, #C6CEDD 0 3px, transparent 3px 6px); }
.pipeline-card-meta { padding: 19px 20px 17px; border-left: 1px solid var(--line-soft); background: #FCFDFF; display: flex; flex-direction: column; gap: 12px; }
.meta-label { display: block; color: #8D97AB; font-size: 9px; }
.meta-source { display: flex; align-items: center; gap: 8px; margin-top: 6px; }
.meta-source :deep(.connector-icon) { width: 31px; height: 31px; border-radius: 9px; }
.meta-source > div { min-width: 0; display: flex; flex-direction: column; gap: 1px; }
.meta-source strong { font-size: 10px; font-weight: 640; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.meta-source small { color: #8B96AB; font-family: var(--font-display); font-size: 8px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.meta-row { display: flex; align-items: center; flex-wrap: wrap; gap: 7px 12px; color: #738097; font-size: 9px; }
.meta-row span { display: inline-flex; align-items: center; gap: 4px; }
.meta-stats { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; padding-top: 10px; border-top: 1px solid var(--line-soft); }
.meta-stats > div > span { display: block; color: #8D97AB; font-size: 9px; }
.meta-stats strong { display: block; margin-top: 3px; font-family: var(--font-display); font-size: 12px; line-height: 1.2; }
.meta-stats .time-strong { font-family: var(--font-sans); font-size: 10px; }
.meta-stats small { display: block; margin-top: 3px; color: #919BAF; font-size: 8px; }
.meta-stats i { display: block; height: 3px; margin-top: 5px; border-radius: 99px; background: #E5EAF2; overflow: hidden; }
.meta-stats em { display: block; height: 100%; border-radius: inherit; background: #18A66C; }
.pipeline-card-actions { padding: 19px 16px; display: flex; flex-direction: column; justify-content: center; gap: 8px; border-left: 1px solid var(--line-soft); }
.pipeline-card-actions .btn { width: 100%; padding: 0 9px; }
.empty-actions { display: flex; gap: 8px; }
@media (max-width: 1240px) {
  .pipeline-card { grid-template-columns: 46px minmax(0, 1fr) 220px; }
  .pipeline-card-actions { grid-column: 2 / -1; flex-direction: row; justify-content: flex-end; border-left: 0; border-top: 1px solid var(--line-soft); padding: 12px 20px; background: #FCFDFF; }
  .pipeline-card-actions .btn { width: auto; }
}
@media (max-width: 900px) {
  .pipeline-summary { grid-template-columns: 1fr 1fr 1fr; }
  .summary-lead { grid-column: 1 / -1; }
  .summary-stat { border-top: 1px solid var(--line-soft); }
  .summary-stat:nth-child(2) { border-left: 0; }
  .pipeline-card { grid-template-columns: 42px minmax(0, 1fr); }
  .pipeline-card-meta { grid-column: 2; border-left: 0; border-top: 1px solid var(--line-soft); }
  .pipeline-card-actions { grid-column: 2; }
  .pipeline-card-title { flex-direction: column; gap: 9px; }
  .pipeline-tags { justify-content: flex-start; max-width: none; }
}
@media (max-width: 620px) {
  .pipeline-summary { grid-template-columns: 1fr 1fr; }
  .summary-lead { grid-column: 1 / -1; }
  .summary-stat { padding: 16px; }
  .summary-stat:nth-child(2) { border-left: 0; }
  .summary-quality { grid-column: 1 / -1; border-left: 0; }
  .pipeline-toolbar { align-items: stretch; }
  .toolbar-search { flex-basis: 100%; }
  .pipeline-card { grid-template-columns: 38px minmax(0, 1fr); }
  .pipeline-card-index { padding-left: 8px; }
  .pipeline-card-main { padding: 16px 14px; }
  .pipeline-card-meta { padding: 14px; }
  .pipeline-card-actions { padding: 12px 14px; flex-wrap: wrap; }
  .pipeline-card-actions .btn { flex: 1; }
  .pipeline-title-copy p { -webkit-line-clamp: 2; }
}
</style>
