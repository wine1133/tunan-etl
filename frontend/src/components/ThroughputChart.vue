<template>
  <div class="throughput-chart">
    <svg :viewBox="`0 0 ${W} ${H}`" role="img" :aria-label="ariaLabel">
      <defs>
        <linearGradient :id="gradientId" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stop-color="#2038F5" stop-opacity="0.34" />
          <stop offset="1" stop-color="#2038F5" stop-opacity="0.015" />
        </linearGradient>
      </defs>
      <g class="chart-grid">
        <line v-for="tick in ticks" :key="tick.y" :x1="left" :x2="W - right" :y1="tick.y" :y2="tick.y" />
      </g>
      <g class="chart-y-labels">
        <text v-for="tick in ticks" :key="tick.label" :x="left - 12" :y="tick.y + 4" text-anchor="end">{{ tick.label }}</text>
      </g>
      <g v-if="values.length">
        <rect
          v-for="(value, index) in values" :key="`bar-${index}`" class="chart-bar"
          :x="xFor(index) - barWidth / 2" :y="y(value)" :width="barWidth" :height="Math.max(baseY - y(value), 0)"
          rx="5" :style="{ opacity: 0.18 + (index / Math.max(values.length - 1, 1)) * 0.25 }"
        >
          <title>{{ data[index]?.label }}：{{ compactNumber(value) }} 行</title>
        </rect>
        <path class="chart-area" :d="areaPath" :fill="`url(#${gradientId})`" />
        <path class="chart-line" :d="linePath" />
        <g v-for="(value, index) in values" :key="`point-${index}`">
          <circle :cx="xFor(index)" :cy="y(value)" :r="index === values.length - 1 ? 6 : 3.4" :class="index === values.length - 1 ? 'chart-point-last' : 'chart-point'" tabindex="0">
            <title>{{ data[index]?.label }}：{{ formatNumber(value) }} 行</title>
          </circle>
        </g>
        <g class="chart-x-labels">
          <text v-for="(item, index) in data" :key="item.label + index" :x="point(index).x" :y="H - 14" text-anchor="middle">{{ item.label }}</text>
        </g>
      </g>
    </svg>
    <table class="sr-only">
      <caption>近 24 小时数据写入吞吐量</caption>
      <thead><tr><th>时间</th><th>写入行数</th><th>运行次数</th></tr></thead>
      <tbody><tr v-for="item in data" :key="item.label"><td>{{ item.label }}</td><td>{{ item.rows }}</td><td>{{ item.runs }}</td></tr></tbody>
    </table>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { compactNumber, formatNumber } from '../lib/format'

const props = defineProps({
  data: { type: Array, default: () => [] },
  ariaLabel: { type: String, default: '近 24 小时数据写入吞吐量趋势图' },
})
const W = 760
const H = 270
const left = 58
const right = 18
const top = 18
const bottom = 40
const gradientId = `throughput-${Math.random().toString(36).slice(2, 8)}`
const values = computed(() => props.data.map((item) => Number(item.rows || 0)))
const maxValue = computed(() => Math.max(...values.value, 1) * 1.12)
const baseY = computed(() => H - bottom)
const barWidth = computed(() => Math.max(10, Math.min(26, ((W - left - right) / Math.max(values.value.length, 1)) * 0.34)))
const point = (index) => {
  const count = Math.max(values.value.length - 1, 1)
  return { x: left + ((W - left - right) * index) / count, y: 0 }
}
const xFor = (index) => {
  const count = Math.max(values.value.length, 1)
  return left + ((W - left - right) * (index + 0.5)) / count
}
const y = (value) => baseY.value - (Number(value || 0) / maxValue.value) * (baseY.value - top)
const linePoints = computed(() => values.value.map((value, index) => ({ x: xFor(index), y: y(value) })))
const linePath = computed(() => linePoints.value.map((item, index) => `${index ? 'L' : 'M'} ${item.x.toFixed(1)} ${item.y.toFixed(1)}`).join(' '))
const areaPath = computed(() => {
  if (!linePoints.value.length) return ''
  return `${linePath.value} L ${linePoints.value.at(-1).x.toFixed(1)} ${baseY.value} L ${linePoints.value[0].x.toFixed(1)} ${baseY.value} Z`
})
const ticks = computed(() => [1, 0.5, 0].map((ratio) => ({
  y: baseY.value - ratio * (baseY.value - top),
  label: compactNumber(maxValue.value * ratio),
})))
</script>
