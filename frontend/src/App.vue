<template>
  <RouterView />
  <ToastHost />
</template>

<script setup>
import { onMounted } from 'vue'
import ToastHost from './components/ToastHost.vue'
import { bootstrap } from './lib/store'

onMounted(() => { bootstrap() })
</script>
