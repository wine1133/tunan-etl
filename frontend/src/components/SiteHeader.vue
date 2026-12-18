<script setup>
import { onMounted, onUnmounted, ref } from 'vue'
import { ArrowUpRight, Menu, X } from 'lucide-vue-next'
import BrandMark from './BrandMark.vue'
import { isAdmin, isLoggedIn } from '../lib/auth'

const scrolled = ref(false)
const menuOpen = ref(false)
const onScroll = () => { scrolled.value = window.scrollY > 14 }

onMounted(() => window.addEventListener('scroll', onScroll, { passive: true }))
onUnmounted(() => window.removeEventListener('scroll', onScroll))
</script>

<template>
  <header class="site-header" :class="{ scrolled }">
    <div class="container header-inner">
      <RouterLink to="/" class="header-brand" aria-label="兔南研究台首页">
        <BrandMark />
      </RouterLink>

      <nav class="desktop-nav" aria-label="主导航">
        <a href="#capabilities">平台能力</a>
        <a href="#evidence-chain">证据链</a>
        <a href="#harness">Agent 执行</a>
        <RouterLink v-if="isLoggedIn" to="/front/graph">知识图谱</RouterLink>
      </nav>

      <div class="header-actions">
        <RouterLink v-if="isAdmin" to="/manager/home" class="admin-link">管理台</RouterLink>
        <RouterLink v-if="isLoggedIn" to="/front/home" class="btn btn-primary btn-sm">
          进入研究台
          <ArrowUpRight :size="15" />
        </RouterLink>
        <RouterLink v-else to="/login" class="btn btn-primary btn-sm">
          登录体验
          <ArrowUpRight :size="15" />
        </RouterLink>
        <button class="mobile-toggle" type="button" aria-label="切换导航" @click="menuOpen = !menuOpen">
          <X v-if="menuOpen" :size="20" />
          <Menu v-else :size="20" />
        </button>
      </div>
    </div>

    <Transition name="menu">
      <div v-if="menuOpen" class="mobile-menu">
        <a href="#capabilities" @click="menuOpen = false">平台能力</a>
        <a href="#evidence-chain" @click="menuOpen = false">证据链</a>
        <a href="#harness" @click="menuOpen = false">Agent 执行</a>
        <RouterLink v-if="isLoggedIn" to="/front/graph" @click="menuOpen = false">知识图谱</RouterLink>
        <RouterLink v-if="isAdmin" to="/manager/home" @click="menuOpen = false">管理台</RouterLink>
      </div>
    </Transition>
  </header>
</template>

<style scoped>
.site-header {
  position: fixed;
  z-index: 50;
  top: 0;
  left: 0;
  right: 0;
  height: 72px;
  border-bottom: 1px solid transparent;
  transition: background 180ms ease, border-color 180ms ease, box-shadow 180ms ease;
}

.site-header.scrolled {
  background: rgba(248, 250, 249, 0.92);
  border-color: var(--line-soft);
  box-shadow: 0 8px 30px rgba(16, 39, 41, 0.05);
  backdrop-filter: blur(16px);
}

.header-inner {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 28px;
}

.header-brand {
  flex: 0 0 auto;
}

.desktop-nav {
  display: flex;
  align-items: center;
  gap: 30px;
  margin-left: auto;
  font-size: 13.5px;
  font-weight: 540;
  color: var(--ink-3);
}

.desktop-nav a {
  position: relative;
  padding: 8px 0;
}

.desktop-nav a::after {
  content: "";
  position: absolute;
  left: 0;
  right: 100%;
  bottom: 2px;
  height: 1.5px;
  background: var(--signal);
  transition: right 180ms ease;
}

.desktop-nav a:hover::after {
  right: 0;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.admin-link {
  padding: 8px 10px;
  font-size: 13px;
  font-weight: 600;
  color: var(--ink-3);
}

.admin-link:hover {
  color: var(--signal-dark);
}

.mobile-toggle {
  display: none;
  width: 40px;
  height: 40px;
  align-items: center;
  justify-content: center;
  background: transparent;
  border: 1px solid var(--line);
  border-radius: 2px;
}

.mobile-menu {
  display: none;
  padding: 12px 20px 20px;
  background: rgba(248, 250, 249, 0.97);
  border-bottom: 1px solid var(--line);
  backdrop-filter: blur(16px);
}

.mobile-menu a {
  display: block;
  padding: 12px 4px;
  border-bottom: 1px solid var(--line-soft);
  font-weight: 580;
}

.menu-enter-active,
.menu-leave-active {
  transition: opacity 160ms ease, transform 160ms ease;
}

.menu-enter-from,
.menu-leave-to {
  opacity: 0;
  transform: translateY(-8px);
}

@media (max-width: 860px) {
  .desktop-nav,
  .admin-link {
    display: none;
  }

  .mobile-toggle {
    display: inline-flex;
  }

  .mobile-menu {
    display: block;
  }
}

@media (max-width: 520px) {
  .site-header {
    height: 64px;
  }

  .header-actions .btn {
    display: none;
  }
}
</style>
