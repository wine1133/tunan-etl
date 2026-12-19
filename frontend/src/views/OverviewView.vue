<template>
  <div class="overview-view">
    <header class="page-head">
      <div class="page-head-copy">
        <p class="page-eyebrow">CONTROL ROOM / {{ shortDate }}</p>
        <h1 class="page-title">数据运行得怎么样？</h1>
        <p class="page-subtitle">早上好，{{ state.user?.nickname || '兔南管理员' }}。这是你的数据集成指挥台：先看健康度，再看需要你拍板的事。</p>
      </div>
      <div class="page-actions">
        <button class="btn btn-white" type="button" @click="router.push('/app/studio/new')"><Plus :size="16" /> 新建流水线</button>
        <button class="btn btn-cobalt" type="button" @click="router.push('/app/agent')"><Sparkles :size="16" /> 让 Agent 搭一条</button>
      </div>
    </header>

    <section class="overview-hero">
      <div class="health-panel">
        <div class="health-pattern" aria-hidden="true"></div>
        <div class="health-top">
          <span class="health-label"><i></i> DATA HEALTH / LIVE</span>
          <span class="health-env">华东 · 生产环境</span>
        </div>
        <div class="health-main">
          <div class="health-score">
            <strong>{{ healthScore }}</strong>
            <span>/ 100</span>
          </div>
          <div class="health-copy">
            <h2>{{ Number(healthScore) >= 95 ? '数据健康度优秀' : '数据健康度良好' }}</h2>
            <p>核心链路的成功率、质量分与连接状态整体稳定；有异常时，Agent 会在这里给出可执行建议。</p>
          </div>
        </div>
        <div class="health-bars">
          <div v-for="item in healthDimensions" :key="item.label">
            <span>{{ item.label }} <b>{{ item.value }}%</b></span>
            <i><em :style="{ width: `${item.value}%` }"></em></i>
          </div>
        </div>
        <div class="health-foot">
          <span><CheckCircle2 :size="14" /> {{ stats.online_pipelines }} 条流水线在线</span>
          <span><Database :size="14" /> {{ compactNumber(stats.rows_written_24h) }} 行已写入</span>
          <span><Clock3 :size="14" /> 最近同步 {{ timeAgo(stats.latest_freshness) }}</span>
        </div>
      </div>

      <div class="kpi-board panel">
        <div class="kpi-board-head">
          <div><span>24H OPERATIONS</span><h2>今日运行脉搏</h2></div>
          <span class="live-chip"><i></i> 实时更新</span>
        </div>
        <div class="kpi-grid">
          <div class="kpi-item"><span>流水线</span><strong>{{ stats.online_pipelines }}<small> / {{ stats.pipelines_total }}</small></strong><p>在线 / 全部</p></div>
          <div class="kpi-item"><span>运行次数</span><strong>{{ formatNumber(stats.runs_24h) }}</strong><p>过去 24 小时</p></div>
          <div class="kpi-item"><span>写入行数</span><strong>{{ compactNumber(stats.rows_written_24h) }}</strong><p>全部目标表</p></div>
          <div class="kpi-item"><span>成功率</span><strong>{{ stats.success_rate }}<small>%</small></strong><p>{{ stats.runs_24h ? '较昨日稳定' : '等待运行' }}</p></div>
        </div>
        <div class="kpi-foot">
          <span><Zap :size="14" /> 平均单次耗时 {{ formatDuration(stats.avg_duration_ms) }}</span>
          <span><ShieldCheck :size="14" /> 质量均分 {{ stats.quality_avg }}</span>
        </div>
      </div>
    </section>

    <div class="overview-layout">
      <div class="overview-main">
        <section class="panel throughput-panel">
          <div class="panel-head throughput-head">
            <div>
              <p class="panel-kicker">THROUGHPUT</p>
              <h2>数据写入吞吐</h2>
              <p>过去 24 小时写入目标层的行数变化</p>
            </div>
            <div class="throughput-total">
              <span>累计写入</span>
              <strong>{{ formatNumber(totalThroughput) }} <small>行</small></strong>
              <em><TrendingUp :size="13" /> +12.8%</em>
            </div>
          </div>
          <div class="panel-body throughput-body">
            <ThroughputChart :data="throughput" aria-label="过去 24 小时兔南数据写入吞吐趋势" />
            <div class="chart-legend"><span><i class="legend-bar"></i> 写入行数</span><span><i class="legend-line"></i> 趋势曲线</span><span><i class="legend-dot"></i> 最新时点</span></div>
          </div>
        </section>

        <section class="panel pipelines-panel">
          <div class="panel-head">
            <div><h2>正在奔跑的流水线</h2><p>按成功率排序，点击进入编排工作室</p></div>
            <RouterLink class="text-link" to="/app/pipelines">查看全部 <ArrowRight :size="14" /></RouterLink>
          </div>
          <div class="pipeline-list">
            <div v-for="(pipeline, index) in topPipelines" :key="pipeline.id" class="pipeline-row" @click="router.push(`/app/studio/${pipeline.id}`)">
              <div class="pipeline-rank">{{ String(index + 1).padStart(2, '0') }}</div>
              <div class="pipeline-identity">
                <div class="pipeline-name-line"><strong>{{ pipeline.name }}</strong><StatusPill v-if="state.runProgress?.pipelineId === pipeline.id && state.runProgress?.status === 'running'" status="running" label="运行中" /><StatusPill v-else :status="pipeline.status" /></div>
                <span>{{ pipeline.folder }} · {{ pipeline.connector_name || '未选数据源' }} · {{ relativeSchedule(pipeline.schedule) }}</span>
              </div>
              <div class="mini-flow" aria-hidden="true">
                <span v-for="(item, stepIndex) in pipeline.steps.slice(0, 5)" :key="item.id" :class="`type-${item.type}`" :title="item.name"><component :is="stepIcon(item.type)" :size="12" /></span>
                <i v-if="pipeline.steps.length > 5" class="mini-more">+{{ pipeline.steps.length - 5 }}</i>
              </div>
              <div class="pipeline-rate">
                <strong>{{ pipeline.success_rate }}%</strong>
                <span>成功率</span>
              </div>
              <button class="btn btn-xs btn-soft pipeline-run" type="button" :disabled="state.runProgress?.status === 'running'" @click.stop="quickRun(pipeline.id)">
                <LoaderCircle v-if="state.runProgress?.pipelineId === pipeline.id && state.runProgress?.status === 'running'" :size="12" class="spin" />
                <Play v-else :size="12" fill="currentColor" /> 运行
              </button>
              <ChevronRight :size="17" class="pipeline-arrow" />
            </div>
            <div v-if="!topPipelines.length" class="empty-state"><span><Workflow :size="22" /></span><strong>还没有在线流水线</strong><p>新建一条流水线，或者让 ETL-Agent 从一句话开始。</p><button class="btn btn-cobalt btn-sm" @click="router.push('/app/studio/new')">新建流水线</button></div>
          </div>
        </section>

        <section class="panel runs-panel">
          <div class="panel-head">
            <div><h2>最近运行</h2><p>每一次执行都有输入、输出与质量证据</p></div>
            <RouterLink class="text-link" to="/app/runs">运行观测 <ArrowRight :size="14" /></RouterLink>
          </div>
          <div class="table-shell">
            <table class="data-table">
              <thead><tr><th>流水线</th><th>触发方式</th><th>状态</th><th>开始时间</th><th>耗时</th><th>写入行数</th><th>质量分</th></tr></thead>
              <tbody>
                <tr v-for="run in recentRuns.slice(0, 6)" :key="run.id">
                  <td><RouterLink class="run-pipeline-link" :to="`/app/studio/${run.pipeline_id}`">{{ run.pipeline_name }}</RouterLink></td>
                  <td><span class="trigger-tag">{{ triggerLabel(run.trigger) }}</span></td>
                  <td><StatusPill :status="run.status" /></td>
                  <td class="cell-muted">{{ formatDateTime(run.started_at) }}</td>
                  <td class="cell-mono">{{ formatDuration(run.duration_ms) }}</td>
                  <td class="cell-mono cell-strong">{{ formatNumber(run.rows_written) }}</td>
                  <td><span class="quality-inline"><i :style="{ width: `${Math.max(Number(run.quality_score || 0), 4)}%` }"></i></span><b>{{ run.quality_score }}</b></td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </div>

      <aside class="overview-aside">
        <section class="insights-panel">
          <div class="insights-head">
            <span class="insight-orb"><Sparkles :size="17" /></span>
            <div><small>ETL-AGENT / INSIGHTS</small><h2>Agent 的 {{ insights.length }} 条发现</h2></div>
            <span class="insight-count">{{ insights.length }}</span>
          </div>
          <div class="insight-list">
            <article v-for="(insight, index) in insights" :key="insight.title" class="insight-item" :class="`tone-${insight.tone}`">
              <div class="insight-top"><span class="insight-no">0{{ index + 1 }}</span><span class="insight-tone-dot"></span></div>
              <h3>{{ insight.title }}</h3>
              <p>{{ insight.body }}</p>
              <button type="button" @click="router.push(insight.target)">{{ insight.action }} <ArrowUpRight :size="13" /></button>
            </article>
          </div>
          <RouterLink to="/app/agent" class="insights-cta">和 Agent 继续聊 <ArrowRight :size="14" /></RouterLink>
        </section>

        <section class="panel connector-panel">
          <div class="panel-head">
            <div><h2>连接器健康</h2><p>{{ stats.connectors_connected }} / {{ stats.connectors_total }} 个正常在线</p></div>
            <RouterLink class="icon-btn" to="/app/connectors" aria-label="查看全部连接器"><ArrowUpRight :size="16" /></RouterLink>
          </div>
          <div class="connector-health-list">
            <RouterLink v-for="connector in connectorHealth.slice(0, 5)" :key="connector.id" to="/app/connectors" class="connector-health-row">
              <ConnectorIcon :icon-key="connector.icon_key" :color="connector.color" :size="18" />
              <div><strong>{{ connector.name }}</strong><span>{{ connector.type }} · {{ timeAgo(connector.last_sync_at) }}</span></div>
              <div class="connector-health-score"><strong>{{ connector.health_score }}</strong><i><em :style="{ width: `${connector.health_score}%`, background: connector.health_score < 85 ? '#FF5B2E' : '#17A66B' }"></em></i></div>
            </RouterLink>
          </div>
        </section>

        <section class="activity-panel panel">
          <div class="panel-head"><div><h2>空间动态</h2><p>最近发生的关键动作</p></div></div>
          <div class="activity-list">
            <div v-for="item in activity" :key="item.id" class="activity-row"><i></i><div><p>{{ item.detail }}</p><span>{{ item.user_name }} · {{ timeAgo(item.created_at) }}</span></div></div>
          </div>
        </section>
      </aside>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import {
  Activity, AlertTriangle, ArrowRight, ArrowUpRight, Braces, CheckCircle2, ChevronRight, Clock3, CopyCheck, Database,
  Filter, HardDriveDownload, Info, Layers3, LoaderCircle, Play, Plus, ShieldCheck, Sigma, Sparkles, TrendingUp, WandSparkles,
  Workflow, Zap,
} from 'lucide-vue-next'
import ThroughputChart from '../components/ThroughputChart.vue'
import StatusPill from '../components/StatusPill.vue'
import ConnectorIcon from '../components/ConnectorIcon.vue'
import { state, runPipeline, toast } from '../lib/store'
import { compactNumber, formatDate, formatDateTime, formatDuration, formatNumber, relativeSchedule, timeAgo, triggerLabel } from '../lib/format'

const router = useRouter()
const stats = computed(() => state.overview.stats || {})
const throughput = computed(() => state.overview.throughput || [])
const recentRuns = computed(() => state.overview.recent_runs?.length ? state.overview.recent_runs : state.runs.slice(0, 8))
const topPipelines = computed(() => state.overview.top_pipelines?.length ? state.overview.top_pipelines : state.pipelines.filter((item) => item.status === 'online').slice(0, 5))
const connectorHealth = computed(() => state.overview.connector_health?.length ? state.overview.connector_health : state.connectors.slice(0, 6))
const insights = computed(() => state.overview.insights || [])
const activity = computed(() => state.overview.activity || [])
const shortDate = computed(() => new Date().toLocaleDateString('zh-CN', { month: '2-digit', day: '2-digit', weekday: 'short' }).replace(/\//g, '.'))
const totalThroughput = computed(() => throughput.value.reduce((sum, item) => sum + Number(item.rows || 0), 0))
const healthScore = computed(() => {
  const rate = Number(stats.value.success_rate || 100)
  const quality = Number(stats.value.quality_avg || 100)
  const connector = stats.value.connectors_total ? (stats.value.connectors_connected / stats.value.connectors_total) * 100 : 100
  return Math.min(99.9, rate * .45 + quality * .35 + connector * .2).toFixed(1)
})
const healthDimensions = computed(() => [
  { label: '运行稳定性', value: Number(stats.value.success_rate || 100).toFixed(1) },
  { label: '数据质量', value: Number(stats.value.quality_avg || 100).toFixed(1) },
  { label: '连接可用性', value: stats.value.connectors_total ? ((stats.value.connectors_connected / stats.value.connectors_total) * 100).toFixed(1) : '100.0' },
])

const iconMap = { source: Database, agent_map: Sparkles, filter: Filter, dedupe: CopyCheck, cast: Braces, derive: WandSparkles, aggregate: Sigma, quality: ShieldCheck, sink: HardDriveDownload, sort: Layers3, limit: Layers3, transform: Sparkles }
const stepIcon = (type) => iconMap[type] || Sparkles

async function quickRun(id) {
  try {
    await runPipeline(id)
  } catch (error) {
    toast(error.message || '启动运行失败', 'error')
  }
}
</script>

<style scoped>
.overview-hero { display: grid; grid-template-columns: 1.12fr .88fr; gap: 18px; margin-bottom: 20px; }
.health-panel { position: relative; min-height: 310px; padding: 27px 30px 23px; border-radius: 24px; background: linear-gradient(135deg, #1A30E1 0%, #2038F5 54%, #1124B7 100%); color: #fff; overflow: hidden; box-shadow: 0 20px 46px rgba(32, 56, 245, .21); display: flex; flex-direction: column; }
.health-pattern { position: absolute; inset: 0; background-image: linear-gradient(rgba(255, 255, 255, .07) 1px, transparent 1px), linear-gradient(90deg, rgba(255, 255, 255, .07) 1px, transparent 1px); background-size: 38px 38px; mask-image: linear-gradient(90deg, transparent, #000); }
.health-panel::after { content: ""; position: absolute; width: 280px; height: 280px; right: -95px; top: -115px; border-radius: 50%; border: 1px solid rgba(255, 255, 255, .18); box-shadow: 0 0 0 42px rgba(255, 255, 255, .035), 0 0 0 84px rgba(255, 255, 255, .02); }
.health-panel > *:not(.health-pattern) { position: relative; z-index: 1; }
.health-top { display: flex; justify-content: space-between; gap: 16px; font-family: var(--font-display); font-size: 10px; font-weight: 650; letter-spacing: .07em; color: #C6D0FF; }
.health-label { display: inline-flex; align-items: center; gap: 7px; }
.health-label i { width: 6px; height: 6px; border-radius: 50%; background: #60EBBA; box-shadow: 0 0 0 4px rgba(96, 235, 186, .16); }
.health-env { color: #B3BFFF; }
.health-main { display: flex; align-items: center; gap: 28px; margin-top: 23px; }
.health-score { display: flex; align-items: baseline; gap: 5px; flex: 0 0 auto; }
.health-score strong { font-family: var(--font-display); font-size: clamp(62px, 6vw, 82px); line-height: .92; font-weight: 680; letter-spacing: -.07em; }
.health-score span { font-family: var(--font-display); font-size: 13px; color: #C5D0FF; }
.health-copy { max-width: 330px; padding-left: 25px; border-left: 1px solid rgba(255, 255, 255, .2); }
.health-copy h2 { margin: 0 0 8px; font-size: 21px; letter-spacing: -.03em; }
.health-copy p { margin: 0; color: #D5DCFF; font-size: 12px; line-height: 1.7; }
.health-bars { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; margin-top: auto; padding-top: 22px; }
.health-bars > div > span { display: flex; justify-content: space-between; gap: 8px; font-size: 10px; color: #CED6FF; }
.health-bars b { font-family: var(--font-display); color: #fff; font-weight: 600; }
.health-bars i { display: block; height: 4px; margin-top: 7px; border-radius: 99px; background: rgba(255, 255, 255, .18); overflow: hidden; }
.health-bars em { display: block; height: 100%; border-radius: inherit; background: #fff; }
.health-foot { display: flex; align-items: center; gap: 17px; flex-wrap: wrap; margin-top: 18px; padding-top: 13px; border-top: 1px solid rgba(255, 255, 255, .16); color: #D4DCFF; font-size: 10px; }
.health-foot span { display: inline-flex; align-items: center; gap: 5px; }
.kpi-board { padding: 24px; display: flex; flex-direction: column; }
.kpi-board-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; }
.kpi-board-head span:first-child { font-family: var(--font-display); font-size: 9px; font-weight: 650; letter-spacing: .1em; color: #8A95AB; }
.kpi-board-head h2 { margin: 6px 0 0; font-size: 18px; letter-spacing: -.025em; }
.live-chip { display: inline-flex; align-items: center; gap: 5px; padding: 5px 8px; border-radius: 99px; background: var(--success-soft); color: var(--success); font-size: 10px; font-weight: 650; }
.live-chip i { width: 5px; height: 5px; border-radius: 50%; background: currentColor; animation: pulseDot 1.5s infinite; }
@keyframes pulseDot { 50% { opacity: .4; } }
.kpi-grid { flex: 1; display: grid; grid-template-columns: 1fr 1fr; margin-top: 17px; border-top: 1px solid var(--line-soft); border-left: 1px solid var(--line-soft); }
.kpi-item { padding: 16px 14px 11px 16px; border-right: 1px solid var(--line-soft); border-bottom: 1px solid var(--line-soft); }
.kpi-item > span { color: #7E899F; font-size: 10px; }
.kpi-item strong { display: block; margin-top: 6px; font-family: var(--font-display); font-size: 28px; line-height: 1; letter-spacing: -.045em; color: var(--ink); }
.kpi-item strong small { font-size: 12px; font-weight: 500; color: #8993A8; letter-spacing: 0; }
.kpi-item p { margin: 6px 0 0; color: #9AA4B7; font-size: 9px; }
.kpi-foot { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; padding-top: 14px; color: #6C7890; font-size: 10px; }
.kpi-foot span { display: inline-flex; align-items: center; gap: 5px; }
.kpi-foot svg { color: var(--cobalt); }

.overview-layout { display: grid; grid-template-columns: minmax(0, 1fr) 328px; gap: 18px; align-items: start; }
.overview-main, .overview-aside { display: flex; flex-direction: column; gap: 18px; min-width: 0; }
.panel-kicker { margin: 0 0 5px; font-family: var(--font-display); font-size: 9px; font-weight: 650; letter-spacing: .1em; color: var(--cobalt); }
.throughput-head { padding-bottom: 4px; }
.throughput-total { text-align: right; }
.throughput-total > span { display: block; color: #8A94A9; font-size: 9px; }
.throughput-total strong { display: block; margin-top: 2px; font-family: var(--font-display); font-size: 22px; line-height: 1.2; letter-spacing: -.04em; }
.throughput-total strong small { font-family: var(--font-sans); font-size: 10px; font-weight: 500; color: #818CA3; }
.throughput-total em { display: inline-flex; align-items: center; gap: 3px; margin-top: 4px; color: var(--success); font-family: var(--font-display); font-size: 10px; font-style: normal; font-weight: 650; }
.throughput-body { padding-top: 10px; padding-bottom: 16px; }
.throughput-chart { width: 100%; }
.throughput-chart svg { width: 100%; height: auto; overflow: visible; }
.chart-grid line { stroke: #E8ECF3; stroke-width: 1; stroke-dasharray: 3 5; }
.chart-y-labels text, .chart-x-labels text { fill: #8A95AA; font-family: var(--font-display); font-size: 9px; }
.chart-bar { fill: var(--cobalt); }
.chart-area { pointer-events: none; }
.chart-line { fill: none; stroke: var(--cobalt); stroke-width: 2.4; stroke-linecap: round; stroke-linejoin: round; pointer-events: none; }
.chart-point { fill: #fff; stroke: var(--cobalt); stroke-width: 2; }
.chart-point-last { fill: var(--signal); stroke: #fff; stroke-width: 2.5; filter: drop-shadow(0 3px 5px rgba(255, 91, 46, .35)); }
.chart-legend { display: flex; align-items: center; gap: 18px; flex-wrap: wrap; padding: 0 0 2px 53px; color: #7D889F; font-size: 10px; }
.chart-legend span { display: inline-flex; align-items: center; gap: 6px; }
.legend-bar { width: 8px; height: 8px; border-radius: 2px; background: rgba(32, 56, 245, .5); }
.legend-line { width: 14px; height: 2px; border-radius: 2px; background: var(--cobalt); }
.legend-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--signal); }

.pipelines-panel .panel-head { padding-bottom: 16px; }
.pipeline-list { border-top: 1px solid var(--line-soft); }
.pipeline-row { position: relative; display: grid; grid-template-columns: 35px minmax(160px, 1.4fr) minmax(125px, .9fr) 68px 70px 18px; align-items: center; gap: 13px; padding: 15px 24px; border-bottom: 1px solid var(--line-soft); cursor: pointer; transition: background-color .15s ease; }
.pipeline-row:last-child { border-bottom: 0; border-radius: 0 0 20px 20px; }
.pipeline-row:hover { background: #F8FAFE; }
.pipeline-rank { font-family: var(--font-display); font-size: 10px; font-weight: 650; color: #9AA4B7; }
.pipeline-identity { min-width: 0; }
.pipeline-name-line { display: flex; align-items: center; gap: 8px; }
.pipeline-name-line strong { font-size: 13px; color: var(--ink); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.pipeline-identity > span { display: block; margin-top: 4px; color: #8791A7; font-size: 10px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.mini-flow { display: flex; align-items: center; gap: 4px; }
.mini-flow > span { width: 28px; height: 28px; display: inline-flex; align-items: center; justify-content: center; border-radius: 8px; background: #F1F4FA; color: #748097; border: 1px solid #E2E7F0; }
.mini-flow > span.type-source, .mini-flow > span.type-sink { background: var(--cobalt-soft); color: var(--cobalt); border-color: #D2D9FF; }
.mini-flow > span.type-agent_map, .mini-flow > span.type-quality { background: var(--signal-soft); color: var(--signal); border-color: #FFD8C8; }
.mini-more { font-family: var(--font-display); font-size: 9px; color: #8D97AA; font-style: normal; }
.pipeline-rate { text-align: right; }
.pipeline-rate strong { display: block; font-family: var(--font-display); font-size: 13px; line-height: 1.1; }
.pipeline-rate span { color: #8D97AA; font-size: 9px; }
.pipeline-run { justify-self: end; }
.pipeline-arrow { color: #A5AEC0; }
.runs-panel .panel-head { padding-bottom: 16px; }
.run-pipeline-link { color: var(--ink); font-weight: 640; }
.run-pipeline-link:hover { color: var(--cobalt); }
.trigger-tag { display: inline-flex; padding: 3px 7px; border-radius: 6px; background: #F1F3F8; color: #657088; font-size: 10px; font-weight: 600; }
.quality-inline { display: inline-block; width: 42px; height: 4px; margin-right: 6px; vertical-align: middle; border-radius: 99px; background: #E5E9F1; overflow: hidden; }
.quality-inline i { display: block; height: 100%; border-radius: inherit; background: var(--cobalt); }
.runs-panel td b { font-family: var(--font-display); font-size: 10px; }

.insights-panel { padding: 24px; border-radius: 22px; background: var(--ink); color: #fff; box-shadow: 0 16px 36px rgba(13, 19, 33, .15); }
.insights-head { display: flex; align-items: center; gap: 10px; }
.insight-orb { width: 37px; height: 37px; border-radius: 11px; display: inline-flex; align-items: center; justify-content: center; background: var(--signal); color: #fff; flex: 0 0 auto; }
.insights-head > div { min-width: 0; flex: 1; }
.insights-head small { display: block; font-family: var(--font-display); font-size: 8px; font-weight: 650; letter-spacing: .08em; color: #8D9AB5; }
.insights-head h2 { margin: 2px 0 0; font-size: 16px; letter-spacing: -.025em; }
.insight-count { width: 27px; height: 27px; display: inline-flex; align-items: center; justify-content: center; border-radius: 50%; background: rgba(255, 255, 255, .09); font-family: var(--font-display); font-size: 11px; color: #BDC7DC; }
.insight-list { display: flex; flex-direction: column; gap: 0; margin-top: 19px; }
.insight-item { padding: 15px 0; border-top: 1px solid rgba(255, 255, 255, .1); }
.insight-top { display: flex; align-items: center; justify-content: space-between; }
.insight-no { font-family: var(--font-display); font-size: 9px; color: #687793; }
.insight-tone-dot { width: 6px; height: 6px; border-radius: 50%; background: #FF9A70; }
.insight-item.tone-success .insight-tone-dot { background: #45E3A9; }
.insight-item.tone-info .insight-tone-dot { background: #7F99FF; }
.insight-item h3 { margin: 8px 0 5px; font-size: 13px; letter-spacing: -.01em; color: #F4F6FB; }
.insight-item p { margin: 0; color: #9DA9C1; font-size: 11px; line-height: 1.68; }
.insight-item button { display: inline-flex; align-items: center; gap: 4px; margin-top: 9px; padding: 0; background: transparent; color: #FFB197; font-size: 10px; font-weight: 650; }
.insight-item button:hover { color: #fff; }
.insights-cta { display: flex; align-items: center; justify-content: space-between; margin-top: 3px; padding: 11px 12px; border-radius: 10px; background: rgba(255, 255, 255, .07); color: #DCE3F2; font-size: 11px; font-weight: 620; }
.insights-cta:hover { background: var(--cobalt); color: #fff; }
.connector-panel .panel-head, .activity-panel .panel-head { padding-bottom: 13px; }
.connector-health-list { padding: 0 18px 10px; }
.connector-health-row { display: flex; align-items: center; gap: 9px; padding: 10px 3px; border-top: 1px solid var(--line-soft); }
.connector-health-row:first-child { border-top: 0; }
.connector-health-row :deep(.connector-icon) { width: 32px; height: 32px; border-radius: 9px; }
.connector-health-row > div:nth-child(2) { min-width: 0; flex: 1; display: flex; flex-direction: column; gap: 1px; }
.connector-health-row strong { font-size: 11px; font-weight: 630; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.connector-health-row span { color: #8994A9; font-size: 9px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.connector-health-score { width: 38px; text-align: right; }
.connector-health-score strong { display: block; font-family: var(--font-display); font-size: 11px; }
.connector-health-score i { display: block; height: 3px; margin-top: 4px; border-radius: 99px; background: #E6EAF2; overflow: hidden; }
.connector-health-score em { display: block; height: 100%; border-radius: inherit; }
.activity-list { padding: 0 24px 18px; }
.activity-row { position: relative; display: flex; gap: 11px; padding: 9px 0 3px; }
.activity-row::before { content: ""; position: absolute; left: 3px; top: 20px; bottom: -12px; width: 1px; background: #DEE3ED; }
.activity-row:last-child::before { display: none; }
.activity-row > i { width: 7px; height: 7px; flex: 0 0 auto; margin-top: 6px; border-radius: 50%; background: var(--cobalt); box-shadow: 0 0 0 4px var(--cobalt-soft); z-index: 1; }
.activity-row p { margin: 0; color: #4D5971; font-size: 11px; line-height: 1.55; }
.activity-row span { color: #8D97AB; font-size: 9px; }

@media (max-width: 1280px) {
  .overview-layout { grid-template-columns: minmax(0, 1fr) 300px; }
  .pipeline-row { grid-template-columns: 30px minmax(160px, 1fr) 64px 68px 18px; }
  .mini-flow { display: none; }
}
@media (max-width: 1080px) {
  .overview-hero { grid-template-columns: 1fr; }
  .overview-layout { grid-template-columns: 1fr; }
  .overview-aside { display: grid; grid-template-columns: 1fr 1fr; align-items: start; }
  .insights-panel { grid-row: span 2; }
}
@media (max-width: 760px) {
  .health-panel { padding: 22px 20px; min-height: 320px; }
  .health-main { align-items: flex-start; flex-direction: column; gap: 16px; }
  .health-copy { padding-left: 0; border-left: 0; }
  .health-bars { grid-template-columns: 1fr; gap: 10px; }
  .health-foot { gap: 10px; }
  .kpi-board { padding: 20px; }
  .pipeline-row { grid-template-columns: 22px minmax(0, 1fr) 62px 18px; padding: 13px 17px; gap: 8px; }
  .pipeline-rate { display: none; }
  .pipeline-run { width: 34px; padding: 0; }
  .pipeline-run span, .pipeline-run:not(:has(svg)) { font-size: 0; }
  .overview-aside { grid-template-columns: 1fr; }
  .insights-panel { grid-row: auto; }
  .throughput-head { flex-direction: column; }
  .throughput-total { text-align: left; }
  .chart-legend { padding-left: 0; }
}
</style>
