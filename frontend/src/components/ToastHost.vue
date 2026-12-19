<template>
  <Teleport to="body">
    <div class="toast-host" aria-live="polite" aria-atomic="false">
      <TransitionGroup name="toast">
        <div v-for="item in state.toasts" :key="item.id" class="toast-item" :class="`toast-${item.type}`" role="status">
          <span class="toast-icon">
            <CheckCircle2 v-if="item.type === 'success'" :size="18" />
            <AlertTriangle v-else-if="item.type === 'error' || item.type === 'warning'" :size="18" />
            <Info v-else :size="18" />
          </span>
          <span class="toast-message">{{ item.message }}</span>
          <button class="toast-close" type="button" aria-label="关闭提示" @click="dismissToast(item.id)"><X :size="16" /></button>
        </div>
      </TransitionGroup>
    </div>
  </Teleport>
</template>

<script setup>
import { AlertTriangle, CheckCircle2, Info, X } from 'lucide-vue-next'
import { state, dismissToast } from '../lib/store'
</script>
