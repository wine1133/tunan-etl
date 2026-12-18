<script setup>
import { computed, ref, watch } from 'vue'

const props = defineProps({
  nodes: { type: Array, default: () => [] },
  links: { type: Array, default: () => [] },
  highlightNames: { type: Array, default: () => [] },
})

const emit = defineEmits(['select'])
const selectedId = ref('')

const palette = {
  设备: '#df542f',
  系统: '#8a6530',
  部件: '#166c73',
  现象: '#c47b1a',
  动作: '#3f7858',
  参数: '#4d73a1',
  规范: '#715b96',
  方法: '#9a5677',
  物料: '#597a72',
  概念: '#617577',
}

const nodeById = computed(() => new Map(props.nodes.map((node) => [node.id, node])))

const nodeIds = computed(() => new Set(props.nodes.map((node) => node.id)))
const visibleLinks = computed(() =>
  props.links.filter((link) => nodeIds.value.has(link.source) && nodeIds.value.has(link.target)),
)

const initialNode = computed(() => {
  if (!props.nodes.length) return null
  const hinted = props.nodes.find((node) => props.highlightNames.some((name) => node.name.includes(name)))
  if (hinted) return hinted
  return [...props.nodes].sort((a, b) => (b.degree || 0) - (a.degree || 0))[0]
})

watch(
  initialNode,
  (node) => {
    if (node && !selectedId.value) selectedId.value = node.id
  },
  { immediate: true },
)

watch(
  () => props.nodes,
  () => {
    if (!props.nodes.some((node) => node.id === selectedId.value)) {
      selectedId.value = initialNode.value?.id || ''
    }
  },
)

const selected = computed(() => nodeById.value.get(selectedId.value) || null)

const connectedIds = computed(() => {
  if (!selectedId.value) return new Set()
  const ids = new Set([selectedId.value])
  for (const link of visibleLinks.value) {
    if (link.source === selectedId.value) ids.add(link.target)
    if (link.target === selectedId.value) ids.add(link.source)
  }
  return ids
})

function selectNode(node) {
  selectedId.value = node.id
  emit('select', node)
}

function colorFor(node) {
  return palette[node.category] || palette['概念']
}

function nodeRadius(node) {
  return 8 + Math.min(7, Math.sqrt(node.degree || 1) * 1.45)
}

function edgePath(link) {
  const source = nodeById.value.get(link.source)
  const target = nodeById.value.get(link.target)
  if (!source || !target) return ''
  const dx = target.x - source.x
  const dy = target.y - source.y
  const length = Math.hypot(dx, dy) || 1
  const ux = dx / length
  const uy = dy / length
  const start = nodeRadius(source) + 4
  const end = nodeRadius(target) + 8
  const x1 = source.x + ux * start
  const y1 = source.y + uy * start
  const x2 = target.x - ux * end
  const y2 = target.y - uy * end
  const bend = Math.min(40, length * 0.08) * (Number(link.id) % 2 ? 1 : -1)
  const cx = (x1 + x2) / 2 - uy * bend
  const cy = (y1 + y2) / 2 + ux * bend
  return `M ${x1.toFixed(1)} ${y1.toFixed(1)} Q ${cx.toFixed(1)} ${cy.toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}`
}

function isEdgeActive(link) {
  return link.source === selectedId.value || link.target === selectedId.value
}
</script>

<template>
  <div class="evidence-graph">
    <svg v-if="nodes.length" class="graph-svg" viewBox="0 0 1120 690" role="img" aria-label="设备知识实体关系图">
      <defs>
        <pattern id="blueprint-grid" width="34" height="34" patternUnits="userSpaceOnUse">
          <path d="M 34 0 L 0 0 0 34" fill="none" stroke="#9fb7b9" stroke-width="0.65" opacity="0.38" />
          <circle cx="0" cy="0" r="1.25" fill="#7f9c9f" opacity="0.45" />
        </pattern>
        <marker id="arrow-muted" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
          <path d="M 0 0 L 8 4 L 0 8 z" fill="#6d8587" opacity="0.5" />
        </marker>
        <marker id="arrow-active" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="8" markerHeight="8" orient="auto-start-reverse">
          <path d="M 0 0 L 8 4 L 0 8 z" fill="#df542f" />
        </marker>
      </defs>

      <rect width="1120" height="690" fill="url(#blueprint-grid)" />

      <g class="edges">
        <path
          v-for="link in visibleLinks"
          :key="link.id"
          :d="edgePath(link)"
          fill="none"
          :stroke="isEdgeActive(link) ? '#df542f' : '#688285'"
          :stroke-width="isEdgeActive(link) ? 1.8 : 0.85"
          :opacity="isEdgeActive(link) ? 0.82 : selectedId ? 0.16 : 0.36"
          :marker-end="isEdgeActive(link) ? 'url(#arrow-active)' : 'url(#arrow-muted)'"
          class="graph-edge"
        />
      </g>

      <g class="nodes">
        <g
          v-for="node in nodes"
          :key="node.id"
          class="graph-node"
          :class="{ selected: node.id === selectedId, connected: connectedIds.has(node.id), dimmed: selectedId && !connectedIds.has(node.id) }"
          :transform="`translate(${node.x}, ${node.y})`"
          role="button"
          tabindex="0"
          :aria-label="`${node.name}，${node.category}，连接 ${node.degree} 条关系`"
          @click="selectNode(node)"
          @keydown.enter.prevent="selectNode(node)"
          @keydown.space.prevent="selectNode(node)"
        >
          <circle v-if="node.id === selectedId" :r="nodeRadius(node) + 10" fill="none" stroke="#df542f" stroke-width="1.2" stroke-dasharray="3 5" class="selected-ring" />
          <circle
            :r="nodeRadius(node)"
            :fill="colorFor(node)"
            :stroke="node.id === selectedId ? '#102729' : '#f8faf9'"
            :stroke-width="node.id === selectedId ? 3 : 2"
          />
          <circle v-if="node.id === selectedId" r="2.6" fill="#fff" />
          <text
            :y="nodeRadius(node) + 18"
            text-anchor="middle"
            class="node-label"
            :class="{ strong: node.id === selectedId }"
          >{{ node.name }}</text>
          <title>{{ node.name }} · {{ node.category }}</title>
        </g>
      </g>
    </svg>
    <div v-else class="graph-empty">正在等待图谱数据…</div>
    <div class="graph-legend" aria-hidden="true">
      <span><i style="background:#df542f"></i>设备</span>
      <span><i style="background:#166c73"></i>部件</span>
      <span><i style="background:#c47b1a"></i>现象</span>
      <span><i style="background:#4d73a1"></i>参数</span>
      <span><i style="background:#3f7858"></i>动作</span>
    </div>
  </div>
</template>

<style scoped>
.evidence-graph {
  position: relative;
  width: 100%;
  height: 100%;
  min-height: 360px;
}

.graph-svg {
  width: 100%;
  height: 100%;
  overflow: visible;
}

.graph-node {
  cursor: pointer;
  outline: none;
  transition: opacity 160ms ease;
}

.graph-node.dimmed {
  opacity: 0.28;
}

.graph-node:hover .node-label,
.graph-node:focus-visible .node-label {
  fill: var(--ink);
  font-weight: 700;
}

.node-label {
  fill: #486366;
  font-family: var(--font-sans);
  font-size: 14px;
  font-weight: 560;
  paint-order: stroke;
  stroke: rgba(248, 250, 249, 0.94);
  stroke-width: 4px;
  stroke-linejoin: round;
  pointer-events: none;
  transition: fill 140ms ease;
}

.node-label.strong {
  fill: var(--ink);
  font-weight: 720;
}

.selected-ring {
  animation: ring-spin 10s linear infinite;
}

.graph-edge {
  transition: opacity 180ms ease, stroke 180ms ease, stroke-width 180ms ease;
}

.graph-empty {
  height: 100%;
  display: grid;
  place-items: center;
  color: var(--muted);
  font-size: 13px;
}

.graph-legend {
  position: absolute;
  left: 20px;
  bottom: 16px;
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  padding: 7px 10px;
  border: 1px solid rgba(184, 202, 204, 0.9);
  background: rgba(248, 250, 249, 0.9);
  backdrop-filter: blur(8px);
  font-size: 11px;
  color: var(--ink-3);
}

.graph-legend span {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}

.graph-legend i {
  width: 7px;
  height: 7px;
  display: inline-block;
}

@keyframes ring-spin {
  to { transform: rotate(360deg); }
}

@media (max-width: 640px) {
  .node-label {
    font-size: 18px;
    stroke-width: 5px;
  }

  .graph-legend {
    left: 10px;
    right: 10px;
    bottom: 10px;
  }
}
</style>
