<script setup>
defineProps({
  inverse: { type: Boolean, default: false },
  compact: { type: Boolean, default: false },
})
</script>

<template>
  <div class="brand" :class="{ inverse, compact }">
    <svg class="brand-mark" viewBox="0 0 38 38" aria-hidden="true">
      <path d="M8 9.5 19 19l11-9.5M19 19v11.5" fill="none" stroke="currentColor" stroke-width="1.8" />
      <rect x="4.5" y="6" width="7" height="7" fill="var(--signal)" />
      <rect x="26.5" y="6" width="7" height="7" fill="currentColor" />
      <rect x="15.5" y="27" width="7" height="7" fill="currentColor" />
      <circle cx="19" cy="19" r="3.8" fill="currentColor" />
    </svg>
    <div v-if="!compact" class="brand-word">
      <strong>兔南</strong>
      <span>TUNAN · GR</span>
    </div>
  </div>
</template>

<style scoped>
.brand {
  display: inline-flex;
  align-items: center;
  gap: 11px;
  color: var(--ink);
}

.brand.inverse {
  color: #f2f7f6;
}

.brand-mark {
  width: 34px;
  height: 34px;
  flex: 0 0 auto;
}

.brand-word {
  display: flex;
  flex-direction: column;
  line-height: 1;
}

.brand-word strong {
  font-size: 19px;
  font-weight: 740;
  letter-spacing: 0.08em;
}

.brand-word span {
  margin-top: 5px;
  font-family: var(--font-display);
  font-size: 8.5px;
  font-weight: 650;
  letter-spacing: 0.13em;
  opacity: 0.62;
}

.brand.compact .brand-mark {
  width: 30px;
  height: 30px;
}
</style>
