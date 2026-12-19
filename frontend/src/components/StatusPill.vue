<template>
  <span class="status-pill" :class="[`tone-${tone}`, { pulse: status === 'running' }]">
    <i aria-hidden="true"></i>
    <span>{{ label || statusLabel(status) }}</span>
  </span>
</template>

<script setup>
import { computed } from 'vue'
import { statusLabel, statusTone } from '../lib/format'

const props = defineProps({
  status: { type: String, default: 'neutral' },
  label: { type: String, default: '' },
})
const tone = computed(() => statusTone(props.status))
</script>
