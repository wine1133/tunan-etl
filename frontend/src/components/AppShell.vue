<script setup>
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  Activity,
  ArrowUpRight,
  BookOpenText,
  ChevronRight,
  Gauge,
  LibraryBig,
  LogOut,
  Menu,
  MessageSquareText,
  Microscope,
  Network,
  X,
} from 'lucide-vue-next'
import BrandMark from './BrandMark.vue'
import { authState, clearUser, isAdmin, isLoggedIn } from '../lib/auth'

const route = useRoute()
const router = useRouter()
const mobileOpen = ref(false)

const pageTitles = {
  workspace: ['问答研究台', '让答案回到原文证据'],
  graph: ['知识图谱', '沿实体关系继续追问'],
  knowledge: ['资料与入库', '手册、表格与页面元素'],
  research: ['专题研究', 'Deep Agents 持续取证'],
  admin: ['运行总览', '观测资料、工具与 Agent'],
}

const currentTitle = computed(() => pageTitles[route.name] || ['研究台', 'Deep Agents GraphRAG'])

const userNav = [
  { to: '/front/home', label: '问答研究台', icon: MessageSquareText },
  { to: '/front/graph', label: '知识图谱', icon: Network },
  { to: '/front/knowledge', label: '资料与入库', icon: LibraryBig },
  { to: '/front/research', label: '专题研究', icon: Microscope },
]

const navItems = computed(() => {
  if (!isAdmin.value) return userNav
  return [{ to: '/manager/home', label: '运行总览', icon: Gauge }, ...userNav]
})

const roleLabel = computed(() => (isAdmin.value ? '管理员' : '研究员'))
const initial = computed(() => (authState.user.nickname || authState.user.username || '研').slice(0, 1))

function logout() {
  clearUser()
  mobileOpen.value = false
  router.push('/')
}
</script>

<template>
  <div class="app-shell">
    <Transition name="overlay">
      <button v-if="mobileOpen" class="sidebar-overlay" type="button" aria-label="关闭侧边栏" @click="mobileOpen = false"></button>
    </Transition>

    <aside class="sidebar" :class="{ open: mobileOpen }">
      <div class="sidebar-head">
        <RouterLink to="/" class="sidebar-brand" aria-label="返回首页">
          <BrandMark inverse />
        </RouterLink>
        <button class="sidebar-close" type="button" aria-label="关闭菜单" @click="mobileOpen = false">
          <X :size="19" />
        </button>
      </div>

      <div class="workspace-id">
        <div class="workspace-kicker">当前知识空间</div>
        <div class="workspace-name">设备知识中枢</div>
        <div class="workspace-state"><i></i> 在线 · 数据已同步</div>
      </div>

      <nav class="side-nav" aria-label="工作台导航">
        <div class="nav-caption">{{ isAdmin ? '管理与研究' : '研究工作区' }}</div>
        <RouterLink
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="nav-link"
          :class="{ active: route.path === item.to }"
          @click="mobileOpen = false"
        >
          <component :is="item.icon" :size="17" :stroke-width="1.8" />
          <span>{{ item.label }}</span>
          <ChevronRight v-if="route.path === item.to" :size="14" class="nav-arrow" />
        </RouterLink>
      </nav>

      <div class="sidebar-note">
        <Activity :size="16" />
        <div>
          <strong>证据链已启用</strong>
          <span>每条回答保留原文引用与图谱关系</span>
        </div>
      </div>

      <div class="sidebar-foot">
        <div class="user-chip">
          <span class="avatar">{{ initial }}</span>
          <div class="user-meta">
            <strong>{{ authState.user.nickname || authState.user.username }}</strong>
            <span>{{ roleLabel }} · {{ authState.user.username }}</span>
          </div>
        </div>
        <div class="foot-actions">
          <RouterLink to="/" class="foot-link">
            官网
            <ArrowUpRight :size="13" />
          </RouterLink>
          <button type="button" class="foot-link" @click="logout">
            <LogOut :size="13" />
            退出
          </button>
        </div>
      </div>
    </aside>

    <div class="main-column">
      <header class="topbar">
        <div class="topbar-left">
          <button class="mobile-menu-button" type="button" aria-label="打开菜单" @click="mobileOpen = true">
            <Menu :size="20" />
          </button>
          <div>
            <span class="topbar-kicker">TUNAN / {{ route.path.startsWith('/manager') ? 'MANAGER' : 'RESEARCH' }}</span>
            <h1>{{ currentTitle[0] }}</h1>
          </div>
        </div>
        <div class="topbar-right">
          <span class="topbar-subtitle">{{ currentTitle[1] }}</span>
          <span class="live-badge"><i></i> 服务在线</span>
        </div>
      </header>

      <main class="app-content">
        <RouterView />
      </main>
    </div>
  </div>
</template>

<style scoped>
.app-shell {
  min-height: 100vh;
  background:
    linear-gradient(90deg, rgba(184, 202, 204, 0.15) 1px, transparent 1px) 0 0 / 42px 42px,
    linear-gradient(rgba(184, 202, 204, 0.12) 1px, transparent 1px) 0 0 / 42px 42px,
    var(--mist);
}

.sidebar {
  position: fixed;
  z-index: 70;
  inset: 0 auto 0 0;
  width: 244px;
  display: flex;
  flex-direction: column;
  padding: 0 14px 16px;
  background: var(--ink);
  color: #e8f0ef;
  overflow-y: auto;
}

.sidebar::after {
  content: "";
  position: absolute;
  inset: 0 0 auto auto;
  width: 1px;
  background: rgba(255, 255, 255, 0.08);
}

.sidebar-head {
  height: 70px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 8px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.sidebar-brand {
  display: inline-flex;
}

.sidebar-close {
  display: none;
  width: 36px;
  height: 36px;
  align-items: center;
  justify-content: center;
  background: transparent;
  color: #d5e4e2;
  border: 1px solid rgba(255, 255, 255, 0.14);
}

.workspace-id {
  margin: 18px 4px 12px;
  padding: 13px 12px;
  border: 1px solid rgba(255, 255, 255, 0.12);
  background: rgba(255, 255, 255, 0.035);
}

.workspace-kicker {
  font-size: 10px;
  letter-spacing: 0.8px;
  color: #86a3a5;
}

.workspace-name {
  margin-top: 4px;
  font-size: 14px;
  font-weight: 650;
  color: #f6faf9;
}

.workspace-state {
  margin-top: 7px;
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 10.5px;
  color: #98b1b2;
}

.workspace-state i,
.live-badge i {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #52c69a;
  box-shadow: 0 0 0 3px rgba(82, 198, 154, 0.14);
}

.side-nav {
  padding-top: 8px;
}

.nav-caption {
  padding: 8px 10px;
  font-size: 10px;
  letter-spacing: 0.9px;
  color: #6f8d90;
}

.nav-link {
  position: relative;
  display: flex;
  align-items: center;
  gap: 11px;
  min-height: 43px;
  margin-bottom: 3px;
  padding: 0 11px;
  border: 1px solid transparent;
  color: #aec2c3;
  font-size: 13.5px;
  font-weight: 520;
  transition: color 140ms ease, background 140ms ease, border-color 140ms ease;
}

.nav-link:hover {
  color: #f4f8f7;
  background: rgba(255, 255, 255, 0.055);
}

.nav-link.active {
  color: #fff;
  background: rgba(22, 108, 115, 0.44);
  border-color: rgba(126, 191, 197, 0.28);
}

.nav-link.active::before {
  content: "";
  position: absolute;
  left: -1px;
  top: 7px;
  bottom: 7px;
  width: 3px;
  background: var(--signal);
}

.nav-arrow {
  margin-left: auto;
  opacity: 0.7;
}

.sidebar-note {
  display: flex;
  gap: 10px;
  margin: auto 4px 12px;
  padding: 12px;
  background: rgba(255, 255, 255, 0.035);
  border-left: 2px solid var(--signal);
  color: #c7d8d8;
}

.sidebar-note svg {
  flex: 0 0 auto;
  margin-top: 2px;
  color: #f0a185;
}

.sidebar-note strong,
.sidebar-note span {
  display: block;
}

.sidebar-note strong {
  font-size: 11.5px;
  color: #edf5f4;
}

.sidebar-note span {
  margin-top: 3px;
  font-size: 10px;
  line-height: 1.45;
  color: #7f9c9e;
}

.sidebar-foot {
  padding: 12px 4px 0;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
}

.user-chip {
  display: flex;
  align-items: center;
  gap: 10px;
}

.avatar {
  width: 34px;
  height: 34px;
  display: grid;
  place-items: center;
  background: var(--signal);
  color: #fff;
  font-size: 13px;
  font-weight: 720;
}

.user-meta {
  min-width: 0;
}

.user-meta strong,
.user-meta span {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.user-meta strong {
  font-size: 12.5px;
  color: #f3f8f7;
}

.user-meta span {
  margin-top: 2px;
  font-size: 10px;
  color: #7f9c9e;
}

.foot-actions {
  display: flex;
  gap: 10px;
  margin-top: 12px;
}

.foot-link {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 2px;
  background: transparent;
  color: #91aaac;
  font-size: 11px;
  cursor: pointer;
}

.foot-link:hover {
  color: #fff;
}

.main-column {
  margin-left: 244px;
  min-height: 100vh;
}

.topbar {
  position: sticky;
  z-index: 35;
  top: 0;
  height: 70px;
  padding: 0 28px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  border-bottom: 1px solid var(--line);
  background: rgba(248, 250, 249, 0.9);
  backdrop-filter: blur(14px);
}

.topbar-left,
.topbar-right {
  display: flex;
  align-items: center;
}

.topbar-left {
  gap: 12px;
}

.topbar-kicker {
  display: block;
  font-family: var(--font-display);
  font-size: 9px;
  font-weight: 650;
  letter-spacing: 0.12em;
  color: var(--muted-2);
}

.topbar h1 {
  margin: 2px 0 0;
  font-size: 17px;
  line-height: 1.2;
  font-weight: 680;
  letter-spacing: -0.015em;
}

.topbar-right {
  gap: 18px;
}

.topbar-subtitle {
  font-size: 12px;
  color: var(--muted);
}

.live-badge {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 5px 9px;
  border: 1px solid #acd1c9;
  background: #e8f4f0;
  color: #15644f;
  font-size: 11px;
  font-weight: 620;
  white-space: nowrap;
}

.mobile-menu-button {
  display: none;
  width: 38px;
  height: 38px;
  align-items: center;
  justify-content: center;
  background: #fff;
  border: 1px solid var(--line);
  cursor: pointer;
}

.app-content {
  padding: 26px 28px 48px;
}

.sidebar-overlay {
  display: none;
}

.overlay-enter-active,
.overlay-leave-active {
  transition: opacity 180ms ease;
}

.overlay-enter-from,
.overlay-leave-to {
  opacity: 0;
}

@media (max-width: 1020px) {
  .sidebar {
    transform: translateX(-100%);
    transition: transform 200ms ease;
    box-shadow: 24px 0 60px rgba(0, 0, 0, 0.24);
  }

  .sidebar.open {
    transform: translateX(0);
  }

  .sidebar-close {
    display: inline-flex;
  }

  .sidebar-overlay {
    display: block;
    position: fixed;
    z-index: 65;
    inset: 0;
    background: rgba(8, 22, 24, 0.55);
    border: 0;
  }

  .main-column {
    margin-left: 0;
  }

  .mobile-menu-button {
    display: inline-flex;
  }
}

@media (max-width: 720px) {
  .topbar {
    height: 64px;
    padding: 0 16px;
  }

  .topbar-subtitle {
    display: none;
  }

  .app-content {
    padding: 20px 16px 40px;
  }
}
</style>
