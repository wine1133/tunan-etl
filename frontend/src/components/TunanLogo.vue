<template>
  <RouterLink class="brand-lockup" :class="{ compact, light }" to="/" aria-label="兔南 TUNAN 首页">
    <svg class="brand-mark" viewBox="0 0 44 44" aria-hidden="true">
      <rect width="44" height="44" rx="12" class="brand-mark-bg" />
      <path d="M12.5 9.5 20 20.2 12.5 9.5Zm19 0L24 20.2l7.5-10.7Z" class="brand-ears" />
      <path d="M12.5 9.5 18.8 16 15 11.2 12.5 9.5ZM31.5 9.5 25.2 16l3.8-4.8 2.5-1.7Z" class="brand-ears-fill" />
      <path d="M13.5 22.2 22 28l8.5-5.8v6.7L22 35l-8.5-6.1v-6.7Z" class="brand-face" />
      <circle cx="18.1" cy="25.6" r="1.45" class="brand-eye" />
      <circle cx="25.9" cy="25.6" r="1.45" class="brand-eye" />
      <path d="M20 29.2h4" class="brand-nose" />
    </svg>
    <span v-if="!markOnly" class="brand-copy">
      <strong>兔南</strong>
      <small>TUNAN</small>
    </span>
  </RouterLink>
</template>

<script setup>
defineProps({
  compact: { type: Boolean, default: false },
  light: { type: Boolean, default: false },
  markOnly: { type: Boolean, default: false },
})
</script>
