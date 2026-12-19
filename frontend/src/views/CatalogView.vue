<template>
  <div class="catalog-view">
    <header class="page-head">
      <div class="page-head-copy">
        <p class="page-eyebrow">DATA CATALOG & LINEAGE</p>
        <h1 class="page-title">数据不是表，是有来路的结果。</h1>
        <p class="page-subtitle">每个数据集都能看到样例、字段覆盖率、质量分和完整血缘。出问题时，沿着一张表就能追到源连接器和具体流水线。</p>
      </div>
      <div class="page-actions">
        <button class="btn btn-white" type="button" :disabled="refreshing" @click="refresh"><LoaderCircle v-if="refreshing" :size="15" class="spin" /><RefreshCw v-else :size="15" /> {{ refreshing ? '刷新中…' : '刷新目录' }}</button>
        <button class="btn btn-cobalt" type="button" @click="router.push('/app/agent')"><Sparkles :size="16" /> 问 Agent 要数据</button>
      </div>
    </header>

    <section class="catalog-strip">
      <div class="catalog-strip-lead"><span class="catalog-orb"><Database :size="20" /></span><div><span>CATALOG INVENTORY</span><h2>{{ state.datasets.length }} 个可复用数据资产</h2></div></div>
      <div class="catalog-stat"><span>总行数</span><strong>{{ compactNumber(totalRows) }}</strong><small>已物化与登记</small></div>
      <div class="catalog-stat"><span>平均质量分</span><strong>{{ averageQuality }}</strong><small>满分 100</small></div>
      <div class="catalog-stat"><span>最新更新</span><strong class="stat-time">{{ latestFreshness }}</strong><small>自动刷新</small></div>
    </section>

    <div class="catalog-layout">
      <aside class="catalog-list-panel panel">
        <div class="catalog-list-head"><div><h2>数据资产</h2><p>{{ filteredDatasets.length }} 个结果</p></div><div class="catalog-search input-with-icon"><Search :size="15" /><input v-model="search" class="input" type="search" placeholder="搜索表名或业务域…" aria-label="搜索数据集" /></div></div>
        <div class="catalog-domain-chips"><button type="button" :class="{ active: domainFilter === 'all' }" @click="domainFilter = 'all'">全部</button><button v-for="domain in domains" :key="domain" type="button" :class="{ active: domainFilter === domain }" @click="domainFilter = domain">{{ domain }}</button></div>
        <div class="dataset-list">
          <button v-for="dataset in filteredDatasets" :key="dataset.id" type="button" class="dataset-list-item" :class="{ active: selectedId === dataset.id }" @click="selectDataset(dataset.id)">
            <span class="dataset-list-icon"><Database :size="17" /></span>
            <span class="dataset-list-copy"><strong>{{ dataset.name }}</strong><code>{{ dataset.table_name }}</code><small>{{ dataset.domain }} · {{ compactNumber(dataset.rows_count) }} 行</small></span>
            <span class="dataset-list-score" :class="{ warning: dataset.quality_score < 95 }"><i></i>{{ dataset.quality_score }}</span>
          </button>
          <div v-if="!filteredDatasets.length" class="catalog-list-empty"><Database :size="21" /><p>没有匹配的数据集</p></div>
        </div>
      </aside>

      <section v-if="selectedDataset" class="dataset-detail panel">
        <header class="dataset-detail-head">
          <div class="dataset-title-block"><div class="dataset-title-row"><span class="dataset-domain">{{ selectedDataset.domain }}</span><StatusPill :status="selectedDataset.quality_score >= 95 ? 'connected' : 'degraded'" :label="selectedDataset.quality_score >= 95 ? '质量达标' : '需关注'" /></div><h2>{{ selectedDataset.name }}</h2><p>{{ selectedDataset.description }}</p><div class="dataset-table-code"><code>{{ selectedDataset.table_name }}</code><button type="button" @click="copyTableName"><Copy :size="12" /> 复制</button></div></div>
          <div class="dataset-title-actions"><button class="btn btn-white btn-sm" type="button" @click="openPipeline(selectedDataset.pipeline_id)"><Workflow :size="14" /> 打开来源流水线</button></div>
        </header>

        <div class="dataset-metrics">
          <div><span>数据量</span><strong>{{ formatNumber(selectedDataset.rows_count) }} <small>行</small></strong><p>最近写入 {{ timeAgo(selectedDataset.freshness_at) }}</p></div>
          <div><span>质量得分</span><strong>{{ selectedDataset.quality_score }} <small>/ 100</small></strong><p>{{ selectedDataset.quality_score >= 95 ? '处于健康区间' : '建议检查质量门' }}</p></div>
          <div><span>字段数量</span><strong>{{ selectedDataset.columns?.length || 0 }} <small>列</small></strong><p>已识别类型与覆盖率</p></div>
          <div><span>负责人</span><strong class="owner-name">{{ selectedDataset.owner_name || '兔南管理员' }}</strong><p>来源 {{ selectedDataset.connector_name || '演示数据源' }}</p></div>
        </div>

        <div class="dataset-tabs" role="tablist" aria-label="数据集详情视图">
          <button type="button" role="tab" :aria-selected="activeTab === 'preview'" :class="{ active: activeTab === 'preview' }" @click="activeTab = 'preview'"><Table2 :size="15" /> 数据预览</button>
          <button type="button" role="tab" :aria-selected="activeTab === 'schema'" :class="{ active: activeTab === 'schema' }" @click="activeTab = 'schema'"><Columns3 :size="15" /> 字段结构 <span>{{ selectedDataset.columns?.length || 0 }}</span></button>
          <button type="button" role="tab" :aria-selected="activeTab === 'lineage'" :class="{ active: activeTab === 'lineage' }" @click="activeTab = 'lineage'"><GitBranch :size="15" /> 数据血缘</button>
        </div>

        <div class="dataset-tab-body">
          <template v-if="activeTab === 'preview'">
            <div class="preview-note"><span><CheckCircle2 :size="14" /> 以下为最近一次运行产出的样例数据</span><span>共 {{ formatNumber(selectedDataset.rows_count) }} 行 · 展示前 {{ Math.min(selectedDataset.sample?.length || 0, 6) }} 行</span></div>
            <div class="dataset-table-wrap"><table class="dataset-table"><thead><tr><th>#</th><th v-for="column in visibleColumns" :key="column.name"><span>{{ column.name }}</span><small>{{ column.type }}</small></th></tr></thead><tbody><tr v-for="(row, index) in (selectedDataset.sample || []).slice(0, 6)" :key="index"><td class="row-index">{{ String(index + 1).padStart(2, '0') }}</td><td v-for="column in visibleColumns" :key="column.name" :class="{ 'cell-number': typeof row[column.name] === 'number' }">{{ formatCell(row[column.name]) }}</td></tr></tbody></table></div>
            <div class="preview-footer"><span>{{ selectedDataset.sample?.length ? '预览数据来自实际物化样例' : '该数据集尚未生成样例，请先运行流水线' }}</span><button class="btn btn-soft btn-sm" type="button" @click="openPipeline(selectedDataset.pipeline_id)">运行并刷新数据 <ArrowUpRight :size="14" /></button></div>
          </template>

          <template v-else-if="activeTab === 'schema'">
            <div class="schema-summary"><div><span>字段总数</span><strong>{{ selectedDataset.columns?.length || 0 }}</strong></div><div><span>完整覆盖字段</span><strong>{{ fullCoverageCount }}</strong></div><div><span>存在空值字段</span><strong>{{ nullableCount }}</strong></div><div><span>Schema 状态</span><strong class="schema-ok">已识别</strong></div></div>
            <div class="schema-list">
              <div class="schema-head"><span>字段名</span><span>类型</span><span>覆盖率</span><span>可空</span></div>
              <div v-for="column in selectedDataset.columns" :key="column.name" class="schema-row"><code>{{ column.name }}</code><span class="type-badge" :class="`type-${column.type}`">{{ column.type }}</span><div class="coverage-bar"><i><em :style="{ width: `${column.coverage ?? 100}%` }"></em></i><span>{{ column.coverage ?? 100 }}%</span></div><span :class="['nullable-tag', { yes: column.nullable }]">{{ column.nullable ? '可空' : '必填' }}</span></div>
            </div>
          </template>

          <template v-else>
            <div class="lineage-canvas">
              <div class="lineage-grid" aria-hidden="true"></div>
              <div class="lineage-flow">
                <div class="lineage-node lineage-source"><span class="lineage-icon"><PlugZap :size="19" /></span><small>数据源</small><strong>{{ selectedDataset.lineage?.sources?.[0] || selectedDataset.connector_name || '演示数据源' }}</strong><em>{{ selectedDataset.lineage?.sources?.slice(1).join('、') || '增量读取' }}</em></div>
                <div class="lineage-connector"><i></i><span>抽取</span><i></i></div>
                <div class="lineage-node lineage-pipeline"><span class="lineage-icon"><Workflow :size="19" /></span><small>处理流水线</small><strong>{{ selectedDataset.lineage?.pipeline || selectedDataset.pipeline_name || '数据清洗' }}</strong><em>{{ selectedDataset.lineage?.steps?.length || 0 }} 个节点</em></div>
                <div class="lineage-connector"><i></i><span>写入</span><i></i></div>
                <div class="lineage-node lineage-target"><span class="lineage-icon"><Database :size="19" /></span><small>数据资产</small><strong>{{ selectedDataset.table_name }}</strong><em>{{ selectedDataset.domain }} · {{ selectedDataset.quality_score }} 分</em></div>
              </div>
            </div>
            <div class="lineage-steps"><h3>链路处理步骤</h3><div class="lineage-step-list"><div v-for="(stepName, index) in selectedDataset.lineage?.steps || []" :key="index" class="lineage-step"><span>{{ String(index + 1).padStart(2, '0') }}</span><p>{{ stepName }}</p><CheckCircle2 :size="14" /></div></div></div>
            <div class="lineage-foot-note"><ShieldCheck :size="15" /><p>血缘关系由流水线运行时自动写入。修改流水线节点后，下一次运行会同步更新这里。</p></div>
          </template>
        </div>
      </section>

      <section v-else class="empty-state panel"><span><Database :size="25" /></span><strong>还没有数据资产</strong><p>运行任意一条流水线，输出表会自动出现在数据目录。</p><button class="btn btn-cobalt btn-sm" type="button" @click="router.push('/app/pipelines')">去看流水线</button></section>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import {
  ArrowUpRight, CheckCircle2, Columns3, Copy, Database, GitBranch, LoaderCircle, PlugZap, RefreshCw, Search, ShieldCheck,
  Sparkles, Table2, Workflow,
} from 'lucide-vue-next'
import StatusPill from '../components/StatusPill.vue'
import { state, refreshAll, toast } from '../lib/store'
import { compactNumber, formatNumber, timeAgo } from '../lib/format'

const router = useRouter()
const search = ref('')
const domainFilter = ref('all')
const selectedId = ref(null)
const activeTab = ref('preview')
const refreshing = ref(false)

const domains = computed(() => [...new Set(state.datasets.map((item) => item.domain).filter(Boolean))])
const filteredDatasets = computed(() => {
  const keyword = search.value.trim().toLowerCase()
  return state.datasets.filter((item) => {
    if (domainFilter.value !== 'all' && item.domain !== domainFilter.value) return false
    if (!keyword) return true
    return `${item.name} ${item.table_name} ${item.domain} ${item.description}`.toLowerCase().includes(keyword)
  })
})
const selectedDataset = computed(() => state.datasets.find((item) => item.id === selectedId.value) || null)
const totalRows = computed(() => state.datasets.reduce((sum, item) => sum + Number(item.rows_count || 0), 0))
const averageQuality = computed(() => state.datasets.length ? (state.datasets.reduce((sum, item) => sum + Number(item.quality_score || 0), 0) / state.datasets.length).toFixed(1) : '100.0')
const latestFreshness = computed(() => {
  const latest = state.datasets.map((item) => new Date(item.freshness_at || 0).getTime()).filter(Boolean).sort((a, b) => b - a)[0]
  return latest ? timeAgo(new Date(latest).toISOString()) : '—'
})
const visibleColumns = computed(() => (selectedDataset.value?.columns || []).slice(0, 8))
const fullCoverageCount = computed(() => (selectedDataset.value?.columns || []).filter((column) => Number(column.coverage ?? 100) >= 100).length)
const nullableCount = computed(() => (selectedDataset.value?.columns || []).filter((column) => column.nullable).length)

function selectDataset(id) { selectedId.value = id; activeTab.value = 'preview' }
function formatCell(value) {
  if (value === null || value === undefined || value === '') return '—'
  if (typeof value === 'number') return Number.isInteger(value) ? value.toLocaleString('zh-CN') : value.toFixed(2)
  return String(value)
}
function openPipeline(id) { if (id) router.push(`/app/studio/${id}`); else router.push('/app/pipelines') }
async function copyTableName() {
  try { await navigator.clipboard.writeText(selectedDataset.value.table_name); toast('表名已复制', 'success') } catch (error) { toast('浏览器未允许剪贴板访问', 'warning') }
}
async function refresh() {
  refreshing.value = true
  try { await refreshAll(); toast('数据目录已刷新', 'info') } catch (error) { toast(error.message || '刷新失败', 'error') } finally { refreshing.value = false }
}

watch(() => state.datasets.map((item) => item.id).join(','), () => {
  if (!selectedDataset.value && state.datasets.length) selectedId.value = state.datasets[0].id
}, { immediate: true })
watch(filteredDatasets, (items) => {
  if (items.length && !items.some((item) => item.id === selectedId.value)) selectedId.value = items[0].id
  if (!items.length) selectedId.value = null
})
onMounted(() => { if (!selectedId.value && state.datasets.length) selectedId.value = state.datasets[0].id })
</script>

<style scoped>
.catalog-strip { display: grid; grid-template-columns: 1.55fr repeat(3, .62fr); border-radius: 21px; overflow: hidden; background: var(--ink); color: #fff; margin-bottom: 17px; box-shadow: 0 16px 36px rgba(13, 19, 33, .15); }
.catalog-strip-lead { display: flex; align-items: center; gap: 13px; padding: 21px 25px; }
.catalog-orb { width: 42px; height: 42px; flex: 0 0 auto; display: inline-flex; align-items: center; justify-content: center; border-radius: 13px; background: var(--cobalt); color: #fff; box-shadow: 0 8px 18px rgba(32, 56, 245, .32); }
.catalog-strip-lead span:last-child { display: block; font-family: var(--font-display); font-size: 8px; font-weight: 650; letter-spacing: .12em; color: #8190AE; }
.catalog-strip-lead h2 { margin: 6px 0 0; font-size: 18px; letter-spacing: -.025em; }
.catalog-stat { padding: 20px 19px; display: flex; flex-direction: column; justify-content: center; border-left: 1px solid rgba(255, 255, 255, .09); }
.catalog-stat span { color: #8795B1; font-size: 9px; }
.catalog-stat strong { margin-top: 7px; font-family: var(--font-display); font-size: 24px; line-height: 1; letter-spacing: -.04em; }
.catalog-stat .stat-time { font-family: var(--font-sans); font-size: 14px; }
.catalog-stat small { margin-top: 6px; color: #657491; font-size: 8px; }
.catalog-layout { display: grid; grid-template-columns: 286px minmax(0, 1fr); gap: 15px; align-items: start; }
.catalog-list-panel { overflow: hidden; position: sticky; top: calc(var(--topbar-height) + 14px); }
.catalog-list-head { padding: 18px 16px 10px; }
.catalog-list-head h2 { margin: 0; font-size: 15px; letter-spacing: -.02em; }
.catalog-list-head p { margin: 3px 0 11px; color: #8A95AA; font-size: 9px; }
.catalog-search .input { min-height: 35px; padding-left: 32px; background: #F8FAFD; border-color: transparent; font-size: 11px; }
.catalog-search > svg { left: 10px; }
.catalog-domain-chips { display: flex; gap: 5px; overflow-x: auto; padding: 0 16px 11px; scrollbar-width: none; }
.catalog-domain-chips::-webkit-scrollbar { display: none; }
.catalog-domain-chips button { flex: 0 0 auto; padding: 4px 8px; border-radius: 99px; background: #F1F3F8; color: #7B869D; font-size: 9px; font-weight: 600; }
.catalog-domain-chips button.active { background: var(--ink); color: #fff; }
.dataset-list { max-height: 640px; overflow-y: auto; border-top: 1px solid var(--line-soft); }
.dataset-list-item { width: 100%; display: flex; align-items: center; gap: 9px; padding: 12px 13px; background: #fff; border-bottom: 1px solid var(--line-soft); text-align: left; transition: background-color .15s ease; position: relative; }
.dataset-list-item:hover { background: #F8FAFE; }
.dataset-list-item.active { background: #F0F3FF; }
.dataset-list-item.active::before { content: ""; position: absolute; left: 0; top: 11px; bottom: 11px; width: 3px; border-radius: 0 3px 3px 0; background: var(--cobalt); }
.dataset-list-icon { width: 32px; height: 32px; flex: 0 0 auto; display: inline-flex; align-items: center; justify-content: center; border-radius: 9px; background: #EEF2F9; color: #64718A; }
.dataset-list-item.active .dataset-list-icon { background: var(--cobalt); color: #fff; }
.dataset-list-copy { min-width: 0; flex: 1; display: flex; flex-direction: column; gap: 2px; }
.dataset-list-copy strong { font-size: 11px; font-weight: 640; color: var(--ink); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.dataset-list-copy code { color: #63718A; font-family: var(--font-display); font-size: 8px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.dataset-list-copy small { color: #929CB0; font-size: 8px; }
.dataset-list-score { display: inline-flex; align-items: center; gap: 4px; font-family: var(--font-display); font-size: 9px; font-weight: 650; color: var(--success); }
.dataset-list-score i { width: 5px; height: 5px; border-radius: 50%; background: currentColor; }
.dataset-list-score.warning { color: var(--warning); }
.catalog-list-empty { padding: 35px 15px; text-align: center; color: #8C97AB; font-size: 10px; }
.catalog-list-empty svg { margin: 0 auto 7px; color: #B0BACB; }

.dataset-detail { overflow: hidden; min-width: 0; }
.dataset-detail-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 20px; padding: 22px 24px 18px; }
.dataset-title-block { min-width: 0; }
.dataset-title-row { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
.dataset-domain { padding: 3px 8px; border-radius: 99px; background: var(--cobalt-soft); color: var(--cobalt-deep); font-size: 9px; font-weight: 650; }
.dataset-title-block h2 { margin: 0; font-size: 24px; letter-spacing: -.035em; }
.dataset-title-block > p { margin: 6px 0 10px; color: #66728A; font-size: 12px; line-height: 1.65; }
.dataset-table-code { display: inline-flex; align-items: center; gap: 9px; }
.dataset-table-code code { padding: 4px 7px; border-radius: 6px; background: #F1F4F9; color: #495770; font-family: var(--font-display); font-size: 9px; }
.dataset-table-code button { display: inline-flex; align-items: center; gap: 4px; padding: 0; background: transparent; color: var(--cobalt); font-size: 9px; font-weight: 650; }
.dataset-title-actions { flex: 0 0 auto; }
.dataset-metrics { display: grid; grid-template-columns: repeat(4, 1fr); margin: 0 24px; border: 1px solid var(--line); border-radius: 13px; overflow: hidden; background: #FBFCFE; }
.dataset-metrics > div { padding: 13px 15px; border-left: 1px solid var(--line-soft); }
.dataset-metrics > div:first-child { border-left: 0; }
.dataset-metrics span { display: block; color: #8691A6; font-size: 9px; }
.dataset-metrics strong { display: block; margin-top: 5px; font-family: var(--font-display); font-size: 17px; line-height: 1.2; letter-spacing: -.03em; }
.dataset-metrics strong small { font-family: var(--font-sans); font-size: 9px; font-weight: 400; color: #8B96AB; letter-spacing: 0; }
.dataset-metrics .owner-name { font-family: var(--font-sans); font-size: 12px; }
.dataset-metrics p { margin: 4px 0 0; color: #99A3B6; font-size: 8px; }
.dataset-tabs { display: flex; gap: 3px; padding: 16px 24px 0; border-bottom: 1px solid var(--line-soft); }
.dataset-tabs button { position: relative; display: inline-flex; align-items: center; gap: 6px; padding: 0 11px 11px; background: transparent; color: #7B879E; font-size: 11px; font-weight: 620; }
.dataset-tabs button:hover { color: var(--ink); }
.dataset-tabs button.active { color: var(--cobalt); }
.dataset-tabs button.active::after { content: ""; position: absolute; left: 8px; right: 8px; bottom: -1px; height: 2px; border-radius: 2px; background: var(--cobalt); }
.dataset-tabs button span { padding: 1px 5px; border-radius: 99px; background: #EEF1F7; color: #77839A; font-family: var(--font-display); font-size: 8px; }
.dataset-tab-body { padding: 16px 24px 24px; min-height: 390px; }
.preview-note { display: flex; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin-bottom: 9px; color: #7D899F; font-size: 9px; }
.preview-note span:first-child { display: inline-flex; align-items: center; gap: 5px; color: var(--success); }
.dataset-table-wrap { overflow-x: auto; border: 1px solid var(--line); border-radius: 11px; }
.dataset-table { width: 100%; min-width: 660px; border-collapse: collapse; }
.dataset-table th { padding: 10px 12px; text-align: left; background: #F6F8FC; color: #536078; font-size: 10px; font-weight: 650; border-bottom: 1px solid var(--line); white-space: nowrap; }
.dataset-table th small { margin-left: 6px; color: #97A2B5; font-family: var(--font-display); font-size: 8px; font-weight: 400; }
.dataset-table td { padding: 11px 12px; border-bottom: 1px solid var(--line-soft); color: #566279; font-size: 10px; white-space: nowrap; }
.dataset-table tr:last-child td { border-bottom: 0; }
.dataset-table tbody tr:hover { background: #FAFBFE; }
.dataset-table .row-index { width: 42px; color: #A1ABBD; font-family: var(--font-display); font-size: 9px; }
.dataset-table .cell-number { font-family: var(--font-display); color: var(--ink); }
.preview-footer { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-top: 12px; }
.preview-footer > span { color: #8B96AA; font-size: 9px; }
.schema-summary { display: grid; grid-template-columns: repeat(4, 1fr); gap: 9px; margin-bottom: 15px; }
.schema-summary > div { padding: 10px 12px; border-radius: 10px; background: #F4F7FB; }
.schema-summary span { display: block; color: #8893A8; font-size: 8px; }
.schema-summary strong { display: block; margin-top: 4px; font-family: var(--font-display); font-size: 15px; }
.schema-summary .schema-ok { color: var(--success); font-family: var(--font-sans); font-size: 11px; }
.schema-list { border: 1px solid var(--line); border-radius: 11px; overflow: hidden; }
.schema-head, .schema-row { display: grid; grid-template-columns: minmax(130px, 1.1fr) 105px minmax(130px, 1.1fr) 58px; gap: 12px; align-items: center; padding: 0 13px; }
.schema-head { height: 33px; background: #F6F8FC; color: #8B96AA; font-size: 9px; font-weight: 650; border-bottom: 1px solid var(--line); }
.schema-row { min-height: 45px; border-bottom: 1px solid var(--line-soft); }
.schema-row:last-child { border-bottom: 0; }
.schema-row code { color: #34415A; font-family: var(--font-display); font-size: 10px; font-weight: 600; }
.type-badge { justify-self: start; padding: 3px 7px; border-radius: 6px; background: #F0F3F8; color: #657189; font-family: var(--font-display); font-size: 8px; }
.type-badge.type-string { background: #EEF1FF; color: #4056C4; } .type-badge.type-decimal, .type-badge.type-integer { background: #EAF8F0; color: #167E54; } .type-badge.type-timestamp, .type-badge.type-date { background: #FFF4E5; color: #A8621A; }
.coverage-bar { display: flex; align-items: center; gap: 7px; }
.coverage-bar > i { flex: 1; height: 4px; border-radius: 99px; background: #E7ECF3; overflow: hidden; }
.coverage-bar em { display: block; height: 100%; border-radius: inherit; background: var(--cobalt); }
.coverage-bar span { color: #77849B; font-family: var(--font-display); font-size: 8px; }
.nullable-tag { color: #6F7C93; font-size: 9px; }
.nullable-tag.yes { color: var(--warning); }
.lineage-canvas { position: relative; overflow: hidden; border: 1px solid var(--line); border-radius: 14px; background: #F3F6FC; padding: 24px 18px; }
.lineage-grid { position: absolute; inset: 0; background-image: radial-gradient(#C7D0E0 1px, transparent 1px); background-size: 20px 20px; opacity: .7; }
.lineage-flow { position: relative; z-index: 1; display: flex; align-items: center; justify-content: center; gap: 8px; }
.lineage-node { flex: 1 1 0; max-width: 190px; min-width: 130px; padding: 14px; border-radius: 13px; border: 1px solid #D4DCEB; background: #fff; display: flex; flex-direction: column; align-items: flex-start; box-shadow: 0 7px 16px rgba(28, 39, 72, .06); }
.lineage-icon { width: 31px; height: 31px; display: inline-flex; align-items: center; justify-content: center; border-radius: 9px; background: var(--cobalt-soft); color: var(--cobalt); margin-bottom: 10px; }
.lineage-pipeline .lineage-icon { background: var(--signal-soft); color: var(--signal); }
.lineage-target .lineage-icon { background: var(--success-soft); color: var(--success); }
.lineage-node small { color: #8B96AB; font-size: 8px; }
.lineage-node strong { margin-top: 4px; font-size: 11px; line-height: 1.45; }
.lineage-node em { margin-top: 4px; color: #8893A8; font-size: 8px; font-style: normal; line-height: 1.45; }
.lineage-connector { flex: 0 1 72px; display: flex; align-items: center; gap: 4px; color: #8A95AA; font-size: 8px; }
.lineage-connector i { flex: 1; height: 1px; background: repeating-linear-gradient(90deg, #AAB7CC 0 4px, transparent 4px 8px); }
.lineage-steps { margin-top: 17px; }
.lineage-steps h3 { margin: 0 0 8px; font-size: 11px; }
.lineage-step-list { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
.lineage-step { display: flex; align-items: center; gap: 7px; padding: 8px 9px; border: 1px solid var(--line-soft); border-radius: 8px; background: #FAFBFE; }
.lineage-step > span { font-family: var(--font-display); font-size: 8px; font-weight: 650; color: var(--cobalt); }
.lineage-step p { flex: 1; margin: 0; color: #5E6A82; font-size: 9px; }
.lineage-step svg { color: var(--success); }
.lineage-foot-note { display: flex; align-items: flex-start; gap: 7px; margin-top: 14px; padding: 9px 10px; border-radius: 9px; background: var(--cobalt-soft); color: #55648A; }
.lineage-foot-note svg { flex: 0 0 auto; color: var(--cobalt); }
.lineage-foot-note p { margin: 0; font-size: 9px; line-height: 1.55; }
@media (max-width: 1080px) { .catalog-strip { grid-template-columns: 1fr 1fr 1fr; } .catalog-strip-lead { grid-column: 1 / -1; } .catalog-stat { border-top: 1px solid rgba(255, 255, 255, .09); } .catalog-stat:nth-child(2) { border-left: 0; } .catalog-layout { grid-template-columns: 1fr; } .catalog-list-panel { position: static; } .dataset-list { display: flex; overflow-x: auto; max-height: none; } .dataset-list-item { flex: 0 0 220px; border-right: 1px solid var(--line-soft); border-bottom: 0; } }
@media (max-width: 700px) { .catalog-strip { grid-template-columns: 1fr; } .catalog-strip-lead { grid-column: auto; padding: 19px; } .catalog-stat { border-left: 0; padding: 15px 19px; } .catalog-strip-lead h2 { font-size: 16px; } .dataset-detail-head { flex-direction: column; padding: 18px; } .dataset-title-actions { width: 100%; } .dataset-title-actions .btn { width: 100%; } .dataset-metrics { grid-template-columns: 1fr 1fr; margin: 0 18px; } .dataset-metrics > div:nth-child(3) { border-left: 0; border-top: 1px solid var(--line-soft); } .dataset-metrics > div:nth-child(4) { border-top: 1px solid var(--line-soft); } .dataset-tabs { padding-left: 12px; padding-right: 12px; overflow-x: auto; } .dataset-tabs button { white-space: nowrap; } .dataset-tab-body { padding: 14px 18px 20px; } .schema-summary { grid-template-columns: 1fr 1fr; } .schema-head, .schema-row { grid-template-columns: minmax(95px, 1fr) 78px minmax(90px, 1fr); } .schema-head > span:last-child, .schema-row > span:last-child { display: none; } .lineage-flow { flex-direction: column; align-items: stretch; } .lineage-node { max-width: none; min-width: 0; } .lineage-connector { flex: 0 0 25px; justify-content: center; } .lineage-connector i { width: 1px; height: 100%; flex: 0 0 1px; background: repeating-linear-gradient(180deg, #AAB7CC 0 4px, transparent 4px 8px); } .lineage-step-list { grid-template-columns: 1fr; } .preview-footer { align-items: flex-start; flex-direction: column; } }
</style>
