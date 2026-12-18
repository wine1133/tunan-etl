<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import {
  ArrowRight, Crosshair, GitBranch, LoaderCircle, Maximize2, Minus,
  Network, Plus, RefreshCw, Route, Search, SlidersHorizontal, X,
} from 'lucide-vue-next'
import { api } from '../lib/api'
import { formatNumber } from '../lib/format'

const loading = ref(true)
const error = ref('')
const graphData = ref({ nodes: [], links: [], stats: {} })
const selectedId = ref('')
const selectedLink = ref(null)
const searchTerm = ref('')
const searchResults = ref(null)
const searching = ref(false)
const zoom = ref(1)
const categoryFilter = ref('全部')
const pathSource = ref('')
const pathTarget = ref('')
const pathResult = ref(null)
const pathLoading = ref(false)

const palette = {
  设备: '#df542f', 系统: '#8a6530', 部件: '#166c73', 现象: '#c47b1a',
  动作: '#3f7858', 参数: '#4d73a1', 规范: '#715b96', 方法: '#9a5677', 物料: '#597a72', 概念: '#617577',
}

const categories = computed(() => {
  const counts = {}
  for (const node of graphData.value.nodes) counts[node.category] = (counts[node.category] || 0) + 1
  return [['全部', graphData.value.nodes.length], ...Object.entries(counts).sort((a, b) => b[1] - a[1])]
})
const filteredNodes = computed(() => categoryFilter.value === '全部' ? graphData.value.nodes : graphData.value.nodes.filter((n) => n.category === categoryFilter.value))
const filteredIds = computed(() => new Set(filteredNodes.value.map((n) => n.id)))
const filteredLinks = computed(() => graphData.value.links.filter((l) => filteredIds.value.has(l.source) && filteredIds.value.has(l.target)))
const nodeById = computed(() => new Map(filteredNodes.value.map((n) => [n.id, n])))
const selectedNode = computed(() => nodeById.value.get(selectedId.value) || graphData.value.nodes.find((n) => n.id === selectedId.value) || (searchResults.value?.entities || []).find((n) => String(n.id) === String(selectedId.value)) || null)
const adjacentLinks = computed(() => selectedId.value ? graphData.value.links.filter((l) => l.source === selectedId.value || l.target === selectedId.value) : [])
const connectedIds = computed(() => {
  const ids = new Set(selectedId.value ? [selectedId.value] : [])
  for (const link of adjacentLinks.value) { ids.add(link.source); ids.add(link.target) }
  return ids
})
const pathNodeIds = computed(() => new Set((pathResult.value?.path || []).map((n) => n.id)))
const pathLinkKeys = computed(() => new Set((pathResult.value?.links || []).map((l) => `${l.source}-${l.target}`)))
const viewBox = computed(() => {
  const w = 1280
  const h = 780
  const scale = Math.min(1.8, Math.max(0.75, zoom.value))
  const vw = w / scale
  const vh = h / scale
  return `${(w - vw) / 2} ${(h - vh) / 2} ${vw} ${vh}`
})
const searchMatchIds = computed(() => new Set((searchResults.value?.entities || []).map((e) => e.id)))

onMounted(loadGraph)

async function loadGraph() {
  loading.value = true
  error.value = ''
  pathResult.value = null
  try {
    graphData.value = await api('/api/graph?limit=56')
    const preferred = graphData.value.nodes.find((n) => n.name === '轴承温度') || graphData.value.nodes.find((n) => n.name === '离心泵') || graphData.value.nodes[0]
    if (preferred) selectNode(preferred)
  } catch (err) {
    error.value = err.message || '图谱加载失败'
  } finally {
    loading.value = false
  }
}

function selectNode(node, link = null) {
  selectedId.value = node.id
  selectedLink.value = link || graphData.value.links.find((item) => item.source === node.id || item.target === node.id) || null
}

function categoryColor(node) { return palette[node.category] || palette['概念'] }
function radius(node) { return 7 + Math.min(6, Math.sqrt(node.degree || 1) * 1.25) }

function edgePath(link) {
  const source = nodeById.value.get(link.source)
  const target = nodeById.value.get(link.target)
  if (!source || !target) return ''
  const dx = target.x - source.x
  const dy = target.y - source.y
  const length = Math.hypot(dx, dy) || 1
  const ux = dx / length
  const uy = dy / length
  const x1 = source.x + ux * (radius(source) + 3)
  const y1 = source.y + uy * (radius(source) + 3)
  const x2 = target.x - ux * (radius(target) + 8)
  const y2 = target.y - uy * (radius(target) + 8)
  const bend = Math.min(36, length * .075) * (Number(link.id) % 2 ? 1 : -1)
  return `M ${x1.toFixed(1)} ${y1.toFixed(1)} Q ${((x1 + x2) / 2 - uy * bend).toFixed(1)} ${((y1 + y2) / 2 + ux * bend).toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}`
}

function isLinkActive(link) {
  if (pathResult.value?.links?.some((p) => (p.source === link.source && p.target === link.target) || (p.source === link.target && p.target === link.source))) return true
  return link.source === selectedId.value || link.target === selectedId.value
}

function isLinkDimmed(link) {
  if (pathNodeIds.value.size) return !isLinkActive(link)
  return selectedId.value && !isLinkActive(link)
}

async function searchGraph() {
  const q = searchTerm.value.trim()
  if (!q) { searchResults.value = null; return }
  searching.value = true
  try {
    searchResults.value = await api(`/api/graph/query?q=${encodeURIComponent(q)}`)
    const hit = graphData.value.nodes.find((n) => n.name === searchResults.value?.matched?.[0])
    if (hit) selectNode(hit)
  } catch (err) {
    error.value = err.message
  } finally {
    searching.value = false
  }
}

function clearSearch() {
  searchTerm.value = ''
  searchResults.value = null
}

function runPath() {
  if (!pathSource.value || !pathTarget.value) return
  pathLoading.value = true
  api(`/api/graph/path?source_id=${pathSource.value}&target_id=${pathTarget.value}`)
    .then((data) => { pathResult.value = data })
    .catch((err) => { error.value = err.message })
    .finally(() => { pathLoading.value = false })
}

function clearPath() { pathResult.value = null }
function zoomBy(delta) { zoom.value = Math.min(1.7, Math.max(.75, zoom.value + delta)) }
</script>

<template>
  <div class="graph-page">
    <div class="page-heading">
      <div><h1>知识图谱</h1><p>实体、关系与来源句子一起保存。点击节点查看邻居，或查找两个实体之间的最短证据链。</p></div>
      <button type="button" class="btn btn-outline" :disabled="loading" @click="loadGraph"><RefreshCw :size="16" :class="{ spin: loading }" /> 刷新图谱</button>
    </div>

    <div v-if="error" class="graph-error"><X :size="15" /> {{ error }}</div>

    <div v-if="loading" class="graph-loading panel"><div class="loading-line"></div><p><LoaderCircle :size="17" class="spin" /> 正在构建 NetworkX 图和布局…</p></div>

    <div v-else class="graph-workspace">
      <section class="canvas-panel panel-cut">
        <div class="canvas-toolbar">
          <form class="graph-search" @submit.prevent="searchGraph">
            <Search :size="16" />
            <input v-model="searchTerm" type="search" placeholder="搜索实体，如：轴承温度 / 气蚀" />
            <button v-if="searchTerm" type="button" aria-label="清空搜索" @click="clearSearch"><X :size="14" /></button>
            <button type="submit" class="search-go" :disabled="searching">{{ searching ? '…' : '定位' }}</button>
          </form>
          <div class="canvas-note"><Network :size="14" /> 当前展示连接度最高的 {{ filteredNodes.length }} 个实体</div>
        </div>

        <div class="category-rail">
          <button v-for="[category, count] in categories" :key="category" type="button" :class="{ active: categoryFilter === category }" @click="categoryFilter = category">
            <i v-if="category !== '全部'" :style="{ background: palette[category] || palette['概念'] }"></i>
            {{ category }} <span class="mono">{{ count }}</span>
          </button>
        </div>

        <div class="canvas-wrap">
          <svg class="graph-canvas" :viewBox="viewBox" role="img" aria-label="知识图谱交互画布">
            <defs>
              <pattern id="graph-grid-large" width="44" height="44" patternUnits="userSpaceOnUse">
                <path d="M 44 0 L 0 0 0 44" fill="none" stroke="#9ab3b6" stroke-width=".65" opacity=".4" />
                <circle cx="0" cy="0" r="1.1" fill="#769497" opacity=".48" />
              </pattern>
              <marker id="g-arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M 0 0 L 8 4 L 0 8 z" fill="#6c8587" /></marker>
              <marker id="g-arrow-active" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7.5" markerHeight="7.5" orient="auto-start-reverse"><path d="M 0 0 L 8 4 L 0 8 z" fill="#df542f" /></marker>
            </defs>
            <rect x="0" y="0" width="1280" height="780" fill="#edf3f2" />
            <rect x="0" y="0" width="1280" height="780" fill="url(#graph-grid-large)" />

            <g class="canvas-edges">
              <path
                v-for="link in filteredLinks"
                :key="link.id"
                :d="edgePath(link)"
                fill="none"
                :stroke="isLinkActive(link) ? '#df542f' : '#688285'"
                :stroke-width="isLinkActive(link) ? 2 : .85"
                :opacity="isLinkDimmed(link) ? .07 : isLinkActive(link) ? .8 : .25"
                :marker-end="isLinkActive(link) ? 'url(#g-arrow-active)' : 'url(#g-arrow)'"
                @click="selectedLink = link"
              />
            </g>

            <g class="canvas-nodes">
              <g
                v-for="node in filteredNodes"
                :key="node.id"
                class="node"
                :class="{ selected: node.id === selectedId, connected: connectedIds.has(node.id), dimmed: selectedId && !connectedIds.has(node.id) && !(searchMatchIds.has(node.id) || pathNodeIds.has(node.id)), onpath: pathNodeIds.has(node.id), matched: searchMatchIds.has(node.id) }"
                :transform="`translate(${node.x}, ${node.y})`"
                role="button"
                tabindex="0"
                :aria-label="`${node.name}，${node.category}`"
                @click="selectNode(node)"
                @keydown.enter.prevent="selectNode(node)"
              >
                <circle v-if="node.id === selectedId || pathNodeIds.has(node.id)" :r="radius(node) + 9" fill="none" :stroke="pathNodeIds.has(node.id) ? '#4d73a1' : '#df542f'" stroke-width="1.2" stroke-dasharray="3 5" />
                <circle :r="radius(node)" :fill="categoryColor(node)" :stroke="node.id === selectedId ? '#102729' : '#f8faf9'" :stroke-width="node.id === selectedId ? 3 : 1.8" />
                <circle v-if="searchMatchIds.has(node.id)" :r="radius(node) + 5" fill="none" stroke="#edbf4f" stroke-width="2" />
                <text :y="radius(node) + 17" text-anchor="middle" class="node-text" :class="{ strong: node.id === selectedId || pathNodeIds.has(node.id) }">{{ node.name }}</text>
                <title>{{ node.name }} · {{ node.category }} · {{ node.degree }} 条关系</title>
              </g>
            </g>
          </svg>

          <div class="zoom-controls">
            <button type="button" aria-label="放大" @click="zoomBy(.15)"><Plus :size="16" /></button>
            <button type="button" aria-label="缩小" @click="zoomBy(-.15)"><Minus :size="16" /></button>
            <button type="button" aria-label="重置缩放" @click="zoom = 1"><Maximize2 :size="15" /></button>
          </div>

          <div v-if="pathResult" class="path-banner" :class="{ missing: !pathResult.exists }">
            <Route :size="16" />
            <div v-if="pathResult.exists">
              <strong>{{ pathResult.path.length - 1 }} 跳关系路径</strong>
              <span>{{ pathResult.path.map((n) => n.name).join(' → ') }}</span>
            </div>
            <div v-else><strong>当前有效图谱中暂无连接路径</strong><span>可以尝试换一个起点或终点</span></div>
            <button type="button" aria-label="清除路径" @click="clearPath"><X :size="15" /></button>
          </div>

          <div v-if="searchResults && searchResults.entities.length" class="search-popover">
            <div class="popover-title">匹配到 {{ searchResults.entities.length }} 个实体</div>
            <button v-for="entity in searchResults.entities.slice(0, 6)" :key="entity.id" type="button" @click="selectNode(nodeById.get(entity.id) || entity)">
              <span class="search-dot" :style="{ background: palette[entity.category] || palette['概念'] }"></span>
              <div><strong>{{ entity.name }}</strong><small>{{ entity.category }} · {{ entity.degree }} 条关系</small></div>
              <ArrowRight :size="14" />
            </button>
          </div>
        </div>
      </section>

      <aside class="graph-inspector panel">
        <div class="inspector-top">
          <span class="eyebrow">ENTITY INSPECTOR</span>
          <template v-if="selectedNode">
            <div class="selected-heading"><span class="entity-color" :style="{ background: categoryColor(selectedNode) }"></span><div><small>{{ selectedNode.category }}</small><h2>{{ selectedNode.name }}</h2></div></div>
            <p class="entity-desc">{{ selectedNode.description || '从资料中抽取的知识实体。' }}</p>
            <div class="entity-metrics"><div><strong class="mono">{{ selectedNode.degree }}</strong><span>关系</span></div><div><strong class="mono">{{ Math.round((selectedNode.confidence || .8) * 100) }}%</strong><span>置信度</span></div><div><strong class="mono">{{ selectedNode.community ?? '—' }}</strong><span>主题社区</span></div></div>
          </template>
          <div v-else class="no-selection"><Crosshair :size="22" /><span>点击画布上的实体查看详情</span></div>
        </div>

        <div class="path-finder">
          <div class="section-title"><GitBranch :size="14" /> 查找关系路径</div>
          <div class="path-selects">
            <select v-model="pathSource" class="select"><option value="">起点实体</option><option v-for="node in graphData.nodes" :key="node.id" :value="node.id">{{ node.name }}</option></select>
            <select v-model="pathTarget" class="select"><option value="">终点实体</option><option v-for="node in graphData.nodes" :key="node.id" :value="node.id">{{ node.name }}</option></select>
          </div>
          <button type="button" class="btn btn-dark btn-sm path-button" :disabled="!pathSource || !pathTarget || pathLoading" @click="runPath"><LoaderCircle v-if="pathLoading" :size="14" class="spin" /><Route v-else :size="14" /> 查找最短路径</button>
        </div>

        <div class="relations-block">
          <div class="section-title"><SlidersHorizontal :size="14" /> 相邻关系 <span class="mono">{{ adjacentLinks.length }}</span></div>
          <div v-if="adjacentLinks.length" class="relation-scroll">
            <article v-for="link in adjacentLinks" :key="link.id" class="relation-card" :class="{ active: selectedLink?.id === link.id }" @click="selectedLink = link">
              <div class="relation-line">
                <button type="button" @click.stop="selectNode(nodeById.get(link.source) || selectedNode)">{{ nodeById.get(link.source)?.name || '实体' }}</button>
                <span>{{ link.type }}</span>
                <button type="button" @click.stop="selectNode(nodeById.get(link.target) || selectedNode)">{{ nodeById.get(link.target)?.name || '实体' }}</button>
              </div>
              <p>{{ link.evidence }}</p>
              <small class="mono">置信度 {{ Math.round((link.confidence || .8) * 100) }}%</small>
            </article>
          </div>
          <div v-else class="no-relations">当前筛选下没有相邻关系。</div>
        </div>

        <div class="graph-stats">
          <div><strong class="mono">{{ formatNumber(graphData.stats.entities) }}</strong><span>有效实体</span></div>
          <div><strong class="mono">{{ formatNumber(graphData.stats.relations) }}</strong><span>有效关系</span></div>
          <div><strong class="mono">{{ graphData.stats.communities || 0 }}</strong><span>知识主题</span></div>
        </div>
      </aside>
    </div>
  </div>
</template>

<style scoped>
.graph-page { max-width: 1480px; margin: 0 auto; }
.graph-error { display: flex; align-items: center; gap: 7px; margin-bottom: 14px; padding: 10px 12px; border: 1px solid #e8b3aa; background: #fae8e4; color: #a63130; font-size: 12px; }
.graph-loading { min-height: 520px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 13px; background: #fff; }
.graph-loading .loading-line { width: 220px; }
.graph-loading p { margin: 0; display: flex; align-items: center; gap: 7px; color: var(--muted); font-size: 12px; }
.graph-workspace { display: grid; grid-template-columns: minmax(0, 1fr) 352px; gap: 18px; height: calc(100vh - 172px); min-height: 680px; }
.canvas-panel { position: relative; display: flex; flex-direction: column; min-width: 0; overflow: hidden; border: 1px solid #a8bec0; background: #edf3f2; box-shadow: var(--shadow-md); }
.canvas-toolbar { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 12px 14px; border-bottom: 1px solid var(--line); background: rgba(248, 250, 249, .92); }
.graph-search { width: min(400px, 100%); display: flex; align-items: center; gap: 8px; padding-left: 10px; border: 1px solid var(--line); background: #fff; color: var(--muted); }
.graph-search input { flex: 1; min-width: 0; height: 36px; border: 0; outline: 0; background: transparent; font-size: 12px; color: var(--ink); }
.graph-search > button:not(.search-go) { display: grid; place-items: center; width: 25px; height: 25px; background: transparent; color: var(--muted); cursor: pointer; }
.search-go { align-self: stretch; padding: 0 12px; border-left: 1px solid var(--line); background: var(--ink); color: #fff; font-size: 11.5px; font-weight: 620; cursor: pointer; }
.search-go:disabled { opacity: .6; }
.canvas-note { display: flex; align-items: center; gap: 6px; color: var(--muted); font-size: 10.5px; white-space: nowrap; }
.category-rail { display: flex; gap: 0; overflow-x: auto; padding: 7px 12px; border-bottom: 1px solid var(--line); background: var(--mist); scrollbar-width: thin; }
.category-rail button { flex: 0 0 auto; display: inline-flex; align-items: center; gap: 6px; min-height: 29px; padding: 0 10px; border-right: 1px solid var(--line-soft); background: transparent; color: var(--muted); font-size: 10.5px; cursor: pointer; }
.category-rail button:first-child { padding-left: 3px; }
.category-rail button.active { color: var(--ink); font-weight: 680; }
.category-rail button i { width: 7px; height: 7px; display: inline-block; }
.category-rail button span { color: var(--muted-2); font-size: 9.5px; }
.canvas-wrap { position: relative; flex: 1; min-height: 0; overflow: hidden; }
.graph-canvas { width: 100%; height: 100%; min-height: 500px; touch-action: none; }
.canvas-edge, .canvas-edges path { cursor: pointer; transition: opacity 150ms ease, stroke 150ms ease; }
.node { cursor: pointer; outline: 0; transition: opacity 150ms ease; }
.node.dimmed { opacity: .22; }
.node.matched, .node.onpath { opacity: 1; }
.node:hover .node-text, .node:focus-visible .node-text { fill: var(--ink); font-weight: 700; }
.node-text { fill: #496366; font-family: var(--font-sans); font-size: 12px; font-weight: 540; paint-order: stroke; stroke: rgba(237, 243, 242, .95); stroke-width: 4px; stroke-linejoin: round; pointer-events: none; }
.node-text.strong { fill: var(--ink); font-weight: 720; }
.zoom-controls { position: absolute; right: 14px; bottom: 14px; display: grid; grid-template-columns: repeat(3, 34px); border: 1px solid var(--line); background: #fff; box-shadow: var(--shadow-sm); }
.zoom-controls button { width: 34px; height: 34px; display: grid; place-items: center; border-right: 1px solid var(--line-soft); background: #fff; cursor: pointer; }
.zoom-controls button:last-child { border-right: 0; }
.zoom-controls button:hover { background: var(--mist); }
.path-banner { position: absolute; left: 14px; top: 14px; max-width: calc(100% - 28px); display: flex; align-items: center; gap: 10px; padding: 9px 11px; border: 1px solid #aecbc9; background: rgba(232, 244, 240, .96); box-shadow: var(--shadow-sm); color: var(--teal-deep); }
.path-banner.missing { border-color: #e0c38d; background: #fbf0d7; color: #80530a; }
.path-banner > div { min-width: 0; }
.path-banner strong, .path-banner span { display: block; }
.path-banner strong { font-size: 11.5px; }
.path-banner span { margin-top: 2px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 10px; }
.path-banner button { width: 25px; height: 25px; flex: 0 0 auto; display: grid; place-items: center; margin-left: auto; background: transparent; cursor: pointer; }
.search-popover { position: absolute; z-index: 5; left: 14px; top: 52px; width: min(330px, calc(100% - 28px)); border: 1px solid var(--line); background: #fff; box-shadow: var(--shadow-md); }
.popover-title { padding: 8px 10px; border-bottom: 1px solid var(--line-soft); background: var(--mist); color: var(--muted); font-size: 10px; }
.search-popover button { width: 100%; display: flex; align-items: center; gap: 9px; padding: 9px 10px; border-bottom: 1px solid var(--line-soft); background: #fff; text-align: left; cursor: pointer; }
.search-popover button:last-child { border-bottom: 0; }
.search-popover button:hover { background: var(--mist); }
.search-dot { width: 8px; height: 8px; flex: 0 0 auto; border-radius: 50%; }
.search-popover button div { flex: 1; }
.search-popover strong, .search-popover small { display: block; }
.search-popover strong { font-size: 11.5px; }
.search-popover small { color: var(--muted); font-size: 9.5px; }
.graph-inspector { display: flex; flex-direction: column; min-width: 0; overflow: hidden; background: var(--paper); }
.inspector-top { padding: 16px 17px 14px; border-bottom: 1px solid var(--line); background: #fff; }
.selected-heading { display: flex; align-items: flex-start; gap: 10px; margin-top: 12px; }
.entity-color { width: 9px; height: 42px; flex: 0 0 auto; }
.selected-heading small { display: block; color: var(--muted); font-size: 10px; }
.selected-heading h2 { margin: 2px 0 0; font-size: 24px; letter-spacing: -.035em; line-height: 1.15; }
.entity-desc { margin: 11px 0 0; color: var(--ink-3); font-size: 11.5px; line-height: 1.62; }
.entity-metrics { display: grid; grid-template-columns: repeat(3, 1fr); margin-top: 14px; border-top: 1px solid var(--line-soft); border-bottom: 1px solid var(--line-soft); }
.entity-metrics > div { padding: 8px 0 8px 9px; border-right: 1px solid var(--line-soft); }
.entity-metrics > div:first-child { padding-left: 0; }
.entity-metrics > div:last-child { border-right: 0; }
.entity-metrics strong, .entity-metrics span { display: block; }
.entity-metrics strong { font-size: 17px; }
.entity-metrics span { color: var(--muted); font-size: 9.5px; }
.no-selection { display: flex; align-items: center; gap: 8px; margin-top: 16px; color: var(--muted); font-size: 12px; }
.path-finder { padding: 14px 16px; border-bottom: 1px solid var(--line); background: #f4f8f7; }
.section-title { display: flex; align-items: center; gap: 6px; margin-bottom: 8px; color: var(--ink-3); font-size: 11px; font-weight: 680; }
.section-title .mono { margin-left: auto; color: var(--muted); font-size: 10px; }
.path-selects { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
.path-selects .select { min-width: 0; padding: 7px 8px; font-size: 11px; }
.path-button { width: 100%; margin-top: 8px; }
.relations-block { flex: 1; min-height: 0; display: flex; flex-direction: column; padding: 13px 16px 0; }
.relation-scroll { flex: 1; min-height: 0; overflow-y: auto; padding-right: 3px; }
.relation-card { margin-bottom: 7px; padding: 9px 10px; border: 1px solid var(--line-soft); background: #fff; cursor: pointer; transition: border-color 130ms ease, background 130ms ease; }
.relation-card:hover, .relation-card.active { border-color: #c3a8a0; background: #fffaf8; }
.relation-line { display: flex; flex-wrap: wrap; align-items: center; gap: 4px; }
.relation-line button { padding: 0; background: transparent; color: var(--ink); font-size: 10.5px; font-weight: 650; cursor: pointer; }
.relation-line button:hover { color: var(--signal-dark); }
.relation-line span { padding: 1px 5px; border: 1px solid #d7c4df; background: #f6effa; color: #6e508c; font-size: 9px; }
.relation-card p { margin: 6px 0 4px; color: var(--muted); font-size: 9.5px; line-height: 1.5; }
.relation-card small { color: var(--muted-2); font-size: 9px; }
.no-relations { padding: 24px 8px; color: var(--muted); font-size: 11px; text-align: center; }
.graph-stats { display: grid; grid-template-columns: repeat(3, 1fr); border-top: 1px solid var(--line); background: #fff; }
.graph-stats > div { padding: 10px 9px; border-right: 1px solid var(--line-soft); }
.graph-stats > div:last-child { border-right: 0; }
.graph-stats strong, .graph-stats span { display: block; }
.graph-stats strong { font-size: 16px; }
.graph-stats span { color: var(--muted); font-size: 9px; }
@media (max-width: 1150px) {
  .graph-workspace { grid-template-columns: 1fr; height: auto; }
  .canvas-panel { height: 680px; }
  .graph-inspector { max-height: 640px; }
  .relation-scroll { max-height: 280px; }
}
@media (max-width: 760px) {
  .canvas-toolbar { align-items: stretch; flex-direction: column; gap: 8px; }
  .graph-search { width: 100%; }
  .canvas-note { display: none; }
  .canvas-panel { height: 570px; }
  .graph-canvas { min-height: 420px; }
  .path-selects { grid-template-columns: 1fr; }
}
</style>
