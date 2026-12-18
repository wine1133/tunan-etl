<script setup>
import { computed } from 'vue'
import { renderMarkdown } from '../lib/format'

const props = defineProps({
  content: { type: String, default: '' },
})

const html = computed(() => renderMarkdown(props.content))
</script>

<template>
  <div class="markdown-body" v-html="html"></div>
</template>
