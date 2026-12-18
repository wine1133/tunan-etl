<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  Activity, AlertTriangle, ArrowUpRight, BookOpenText, Bot, Database, GitBranch,
  Gauge, Layers3, LoaderCircle, RefreshCw, ShieldCheck, Users, Wrench,
} from 'lucide-vue-next'
import { api } from '../lib/api'
import { formatDate, formatNumber } from '../lib/format'

const summary = ref(null)
const users = ref([])
const loading = ref(true)
const error = ref('')

const counts = computed(() => summary.value?.counts || {})
const toolStats = computed(() => summary.value?.tool_stats || [])
const maxToolCalls = computed(() => Math.max(1, ...toolStats.value.map((item) => item.calls || 0)))
const pipelineStages = computed(() => {
  const base = ['待解析', '待描述', '待切分', '待向量化', '待抽取', '已完成']
  const map = Object.fromEntries((summary.value?.stages || []).map((item) => [item.stage, item.count]))
  return base.map((stage) => ({ stage, count: map[stage] || 0 }))
})

onMounted(loadAll)

async function loadAll() {
  loading.value = true
  error.value = ''
  try {
    const [overview, userList] = await Promise.all([api('/api/admin/summary'), api('/api/admin/users')])
    summary.value = overview
    users.value = userList
  } catch (err) {
    error.value = err.message || '管理数据加载失败'
  } finally {
    loading.value = false
  }
}

function statusClass(status) {
  if (status === '成功') return 'tag-success'
  if (status === '失败' || status === '已中断') return 'tag-danger'
  return 'tag-warning'
}

function runTypeLabel(type) {
  return { qa: '问答', research: '专题研究', image: '以图搜图' }[type] || type
}
</script>

<template>
  <div class="admin-page">
    <div class="page-heading">
      <div><h1>运行总览</h1><p>只读观察资料处理、Agent 工具调用、用户与模型状态。这里不展示或暴露任何模型密钥。</p></div>
      <button type="button" class="btn btn-outline" :disabled="loading" @click="loadAll"><RefreshCw :size="16" :class="{ spin: loading }" /> 刷新数据</button>
    </div>

    <div v-if="error" class="admin-error"><AlertTriangle :size="16" /> {{ error }}</div>
    <div v-if="loading" class="admin-loading panel"><div class="loading-line"></div><p><LoaderCircle :size="17" class="spin" /> 正在汇总运行数据…</p></div>

    <template v-else-if="summary">
      <section class="kpi-strip panel-cut">
        <div class="kpi-lead"><span class="eyebrow">SYSTEM PULSE</span><h2>平台运行脉搏</h2><p>{{ summary.llm?.provider }} {{ summary.llm?.model }} · {{ summary.llm?.enabled ? '在线生成已启用' : '仅本地证据增强' }}</p></div>
        <div v-for="item in [
          { label: '资料文档', value: counts.documents, icon: BookOpenText },
          { label: '知识片段', value: counts.chunks, icon: Layers3 },
          { label: '图谱实体', value: counts.entities, icon: GitBranch },
          { label: '有效关系', value: counts.relations, icon: Database },
          { label: 'Agent 运行', value: counts.runs, icon: Bot },
        ]" :key="item.label" class="kpi-cell">
          <component :is="item.icon" :size="17" :stroke-width="1.7" />
          <strong class="mono">{{ formatNumber(item.value) }}</strong>
          <span>{{ item.label }}</span>
        </div>
      </section>

      <div class="admin-grid">
        <section class="pipeline-panel panel">
          <div class="panel-head"><div><span class="eyebrow">INGESTION PIPELINE</span><h3>资料处理阶段</h3></div><span class="mono">{{ counts.documents }} 文档</span></div>
          <div class="pipeline-bars">
            <div v-for="(item, index) in pipelineStages" :key="item.stage" class="pipeline-bar-row">
              <span class="bar-index mono">{{ String(index + 1).padStart(2, '0') }}</span>
              <div class="bar-label"><strong>{{ item.stage }}</strong><small>{{ item.stage === '已完成' ? '已可用于问答与抽取' : item.stage === '待解析' ? '等待上传处理' : '五阶段流水线状态' }}</small></div>
              <div class="bar-track"><i :style="{ width: `${Math.max(item.count ? 18 : 0, (item.count / Math.max(1, counts.documents)) * 100)}%`, background: item.stage === '已完成' ? 'var(--teal)' : 'var(--signal)' }"></i></div>
              <strong class="mono bar-count">{{ item.count }}</strong>
            </div>
          </div>
        </section>

        <section class="tool-panel panel">
          <div class="panel-head"><div><span class="eyebrow">TOOL CALLS</span><h3>工具调用分布</h3></div><span class="mono">{{ toolStats.reduce((a, b) => a + (b.calls || 0), 0) }} 次</span></div>
          <div class="tool-list">
            <div v-for="tool in toolStats" :key="tool.tool_name" class="tool-row">
              <div class="tool-name"><Wrench :size="13" /><span>{{ tool.tool_name }}</span></div>
              <div class="tool-track"><i :style="{ width: `${(tool.calls / maxToolCalls) * 100}%` }"></i></div>
              <span class="mono">{{ tool.calls }} 次</span>
              <small class="mono">{{ tool.total_ms }} ms</small>
            </div>
            <div v-if="!toolStats.length" class="empty-line">还没有工具调用记录。</div>
          </div>
        </section>
      </div>

      <div class="admin-lower-grid">
        <section class="runs-panel panel">
          <div class="panel-head"><div><span class="eyebrow">RECENT RUNS</span><h3>最近运行记录</h3></div><span class="mono">只读</span></div>
          <div class="table-wrap">
            <table class="data-table"><thead><tr><th>类型</th><th>任务 / 问题</th><th>用户</th><th>状态</th><th>耗时</th><th>Token</th><th>时间</th></tr></thead>
              <tbody>
                <tr v-for="run in summary.recent_runs" :key="run.id">
                  <td><span class="run-type">{{ runTypeLabel(run.run_type) }}</span></td>
                  <td><strong class="run-title">{{ run.title }}</strong></td>
                  <td>{{ run.nickname || run.username || '游客' }}</td>
                  <td><span class="tag" :class="statusClass(run.status)">{{ run.status }}</span></td>
                  <td class="mono">{{ run.duration_ms }} ms</td>
                  <td class="mono">{{ formatNumber(run.token_usage) }}</td>
                  <td class="date-cell">{{ formatDate(run.created_at) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <section class="users-panel panel">
          <div class="panel-head"><div><span class="eyebrow">PEOPLE & ROLES</span><h3>用户列表</h3></div><span class="mono">{{ users.length }} 人</span></div>
          <div class="user-list">
            <div v-for="user in users" :key="user.id" class="user-row">
              <span class="user-avatar">{{ (user.nickname || user.username).slice(0, 1) }}</span>
              <div class="user-info"><strong>{{ user.nickname || user.username }}</strong><span>{{ user.username }} · {{ user.role === 'ADMIN' ? '管理员' : '研究员' }}</span></div>
              <div class="user-usage"><span class="mono">{{ user.qa_count }}</span><small>问答</small></div>
              <div class="user-usage"><span class="mono">{{ user.research_count }}</span><small>研究</small></div>
              <span class="tag" :class="user.status === 'ACTIVE' ? 'tag-success' : 'tag-danger'">{{ user.status === 'ACTIVE' ? '正常' : '停用' }}</span>
            </div>
          </div>
        </section>
      </div>

      <section class="docs-overview panel">
        <div class="panel-head"><div><span class="eyebrow">DOCUMENT REGISTRY</span><h3>最近资料</h3></div><RouterLink to="/front/knowledge" class="btn btn-ghost btn-sm">进入资料库 <ArrowUpRight :size="14" /></RouterLink></div>
        <div class="table-wrap">
          <table class="data-table"><thead><tr><th>文档</th><th>知识库</th><th>阶段</th><th>进度</th><th>页数</th><th>更新时间</th></tr></thead>
            <tbody><tr v-for="doc in summary.documents" :key="doc.id"><td><strong>{{ doc.name }}</strong></td><td>{{ doc.kb_name }}</td><td><span class="tag" :class="doc.process_stage === '已完成' ? 'tag-success' : 'tag-warning'">{{ doc.process_stage }}</span></td><td><div class="doc-progress"><i :style="{ width: `${doc.progress}%` }"></i><span class="mono">{{ doc.progress }}%</span></div></td><td class="mono">{{ doc.pages }}</td><td class="date-cell">{{ formatDate(doc.updated_at) }}</td></tr></tbody>
          </table>
        </div>
      </section>
    </template>
  </div>
</template>


<style scoped>
.admin-page { max-width: 1480px; margin: 0 auto; }
.admin-error { display: flex; align-items: center; gap: 8px; margin-bottom: 13px; padding: 10px 12px; border: 1px solid #e8b3aa; background: #fae8e4; color: #a63120; font-size: 12px; }
.admin-loading { min-height: 500px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 12px; background: #fff; }
.admin-loading .loading-line { width: 210px; }
.admin-loading p { margin: 0; display: flex; align-items: center; gap: 7px; color: var(--muted); font-size: 12px; }
.kpi-strip { display: grid; grid-template-columns: 1.35fr repeat(5, 1fr); margin-bottom: 18px; border: 1px solid #a9c0c2; background: #eaf2f1; box-shadow: var(--shadow-sm); }
.kpi-lead { padding: 19px 21px; border-right: 1px solid var(--line); }
.kpi-lead h2 { margin: 7px 0 4px; font-family: var(--font-display); font-size: 25px; letter-spacing: -.04em; }
.kpi-lead p { margin: 0; color: var(--muted); font-size: 10px; }
.kpi-cell { display: flex; flex-direction: column; justify-content: center; padding: 14px 15px; border-right: 1px solid var(--line-soft); background: rgba(255, 255, 255, .42); }
.kpi-cell:last-child { border-right: 0; }
.kpi-cell svg { margin-bottom: 13px; color: var(--teal-deep); }
.kpi-cell strong { font-size: 25px; line-height: 1.05; letter-spacing: -.04em; }
.kpi-cell span { margin-top: 5px; color: var(--muted); font-size: 10px; }
.admin-grid, .admin-lower-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; margin-bottom: 18px; }
.panel-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; padding: 15px 17px 12px; border-bottom: 1px solid var(--line); }
.panel-head h3 { margin: 4px 0 0; font-size: 17px; }
.panel-head > .mono { padding: 3px 6px; border: 1px solid var(--line); background: var(--mist); color: var(--muted); font-size: 9.5px; }
.pipeline-panel, .tool-panel, .runs-panel, .users-panel, .docs-overview { background: #fff; overflow: hidden; }
.pipeline-bars { padding: 11px 16px 15px; }
.pipeline-bar-row { display: grid; grid-template-columns: 29px 150px 1fr 27px; align-items: center; gap: 9px; padding: 9px 0; border-bottom: 1px solid var(--line-soft); }
.pipeline-bar-row:last-child { border-bottom: 0; }
.bar-index { color: var(--signal-dark); font-size: 10px; font-weight: 700; }
.bar-label strong, .bar-label small { display: block; }
.bar-label strong { font-size: 11.5px; }
.bar-label small { margin-top: 2px; color: var(--muted); font-size: 9px; }
.bar-track { height: 8px; background: var(--mist-2); }
.bar-track i { display: block; min-width: 0; height: 100%; transition: width 400ms ease; }
.bar-count { font-size: 11px; text-align: right; }
.tool-list { padding: 12px 16px 15px; }
.tool-row { display: grid; grid-template-columns: 145px 1fr 48px 62px; align-items: center; gap: 9px; padding: 9px 0; border-bottom: 1px solid var(--line-soft); }
.tool-row:last-child { border-bottom: 0; }
.tool-name { display: flex; align-items: center; gap: 5px; min-width: 0; }
.tool-name span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 10px; }
.tool-track { height: 6px; background: var(--mist-2); }
.tool-track i { display: block; height: 100%; background: var(--teal); }
.tool-row > .mono { font-size: 9.5px; text-align: right; }
.tool-row > small { color: var(--muted); font-size: 8.5px; text-align: right; }
.empty-line { padding: 25px; color: var(--muted); text-align: center; font-size: 11px; }
.runs-panel, .docs-overview { grid-column: 1 / -1; }
.table-wrap { overflow-x: auto; }
.runs-panel .data-table, .docs-overview .data-table { min-width: 780px; }
.run-type { padding: 3px 6px; background: var(--mist); border: 1px solid var(--line); font-size: 10px; white-space: nowrap; }
.run-title { display: block; max-width: 340px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 11.5px; }
.date-cell { color: var(--muted); font-size: 10px; white-space: nowrap; }
.user-list { padding: 4px 15px 10px; }
.user-row { display: grid; grid-template-columns: 34px 1fr 44px 44px auto; gap: 10px; align-items: center; padding: 11px 0; border-bottom: 1px solid var(--line-soft); }
.user-row:last-child { border-bottom: 0; }
.user-avatar { width: 32px; height: 32px; display: grid; place-items: center; background: var(--ink); color: #fff; font-size: 11px; font-weight: 700; }
.user-info strong, .user-info span { display: block; }
.user-info strong { font-size: 11.5px; }
.user-info span { margin-top: 2px; color: var(--muted); font-size: 9px; }
.user-usage { text-align: center; }
.user-usage span, .user-usage small { display: block; }
.user-usage span { font-size: 14px; }
.user-usage small { color: var(--muted); font-size: 8px; }
.doc-progress { display: flex; align-items: center; gap: 7px; }
.doc-progress i { display: block; width: 62px; height: 4px; background: var(--teal); }
.doc-progress .mono { color: var(--muted); font-size: 9px; }
@media (max-width: 1200px) {
  .kpi-strip { grid-template-columns: 1.2fr repeat(3, 1fr); }
  .kpi-lead { grid-row: span 2; }
  .kpi-cell:nth-child(4) { border-right: 0; }
  .kpi-cell:nth-child(n + 5) { border-top: 1px solid var(--line-soft); }
}
@media (max-width: 900px) {
  .admin-grid, .admin-lower-grid { grid-template-columns: 1fr; }
  .kpi-strip { grid-template-columns: 1fr 1fr; }
  .kpi-lead { grid-column: 1 / -1; grid-row: auto; border-right: 0; border-bottom: 1px solid var(--line); }
  .kpi-cell:nth-child(odd) { border-right: 0; }
  .kpi-cell:nth-child(n + 4) { border-top: 1px solid var(--line-soft); }
}
@media (max-width: 600px) {
  .pipeline-bar-row { grid-template-columns: 26px 112px 1fr 23px; }
  .tool-row { grid-template-columns: 110px 1fr 42px; }
  .tool-row > small { display: none; }
  .user-row { grid-template-columns: 32px 1fr 38px 38px; }
  .user-row > .tag { grid-column: 2 / -1; justify-self: start; }
}
</style>
