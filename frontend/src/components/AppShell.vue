<template>
  <div class="app-shell">
    <a class="skip-link" href="#main-content">跳到主要内容</a>
    <button v-if="mobileOpen" class="shell-backdrop" type="button" aria-label="关闭导航" @click="mobileOpen = false"></button>

    <aside class="sidebar" :class="{ 'is-open': mobileOpen }" aria-label="工作台导航">
      <div class="sidebar-head">
        <TunanLogo light />
        <button class="icon-btn sidebar-close" type="button" aria-label="关闭导航" @click="mobileOpen = false"><X :size="20" /></button>
      </div>

      <div class="workspace-switch">
        <span class="workspace-avatar">增</span>
        <span>
          <strong>增长数据空间</strong>
          <small>生产环境 · 华东</small>
        </span>
        <ChevronDown :size="15" aria-hidden="true" />
      </div>

      <nav class="side-nav">
        <p class="side-label">工作空间</p>
        <RouterLink
          v-for="item in primaryNav" :key="item.to" :to="item.to" class="side-link"
          :class="{ active: isActive(item), 'is-agent': item.agent }" @click="mobileOpen = false"
        >
          <component :is="item.icon" :size="19" :stroke-width="1.9" aria-hidden="true" />
          <span>{{ item.label }}</span>
          <span v-if="item.badge" class="side-badge">{{ item.badge }}</span>
          <Sparkles v-if="item.agent" :size="13" class="side-spark" aria-hidden="true" />
        </RouterLink>

        <p class="side-label side-label-second">资源</p>
        <RouterLink
          v-for="item in resourceNav" :key="item.to" :to="item.to" class="side-link"
          :class="{ active: isActive(item) }" @click="mobileOpen = false"
        >
          <component :is="item.icon" :size="19" :stroke-width="1.9" aria-hidden="true" />
          <span>{{ item.label }}</span>
          <span v-if="item.count !== undefined" class="side-count">{{ item.count }}</span>
        </RouterLink>
      </nav>

      <div class="sidebar-spacer"></div>

      <section class="quota-card" aria-label="本月用量">
        <div class="quota-top">
          <span><Zap :size="14" aria-hidden="true" /> 本月运行额度</span>
          <strong>62%</strong>
        </div>
        <div class="quota-track"><i style="width: 62%"></i></div>
        <p>已用 12,480 / 50,000 次<br />按当前速度可用至月底</p>
      </section>

      <div class="sidebar-user">
        <span class="user-avatar" :style="{ background: state.user?.avatar_color || '#2038F5' }">{{ initials(state.user?.nickname || '兔') }}</span>
        <span class="sidebar-user-copy">
          <strong>{{ state.user?.nickname || '兔南访客' }}</strong>
          <small>{{ state.user?.role === 'ADMIN' ? '空间管理员' : '数据团队成员' }}</small>
        </span>
        <button class="icon-btn light-icon" type="button" title="退出空间" aria-label="退出空间" @click="handleLogout"><LogOut :size="17" /></button>
      </div>
    </aside>

    <div class="shell-main">
      <header class="topbar">
        <div class="topbar-left">
          <button class="icon-btn mobile-menu" type="button" aria-label="打开导航" @click="mobileOpen = true"><Menu :size="21" /></button>
          <nav class="breadcrumb" aria-label="面包屑">
            <RouterLink to="/app">工作台</RouterLink>
            <ChevronRight :size="14" aria-hidden="true" />
            <span>{{ currentTitle }}</span>
          </nav>
        </div>

        <div class="topbar-actions">
          <span class="env-lozenge"><i></i>{{ state.staticMode ? 'Pages 演示版' : 'FastAPI 在线' }}</span>
          <button class="command-trigger" type="button" aria-label="打开全局搜索" @click="openPalette">
            <Search :size="17" aria-hidden="true" />
            <span>搜索流水线、连接器…</span>
            <kbd>Ctrl K</kbd>
          </button>
          <button class="icon-btn topbar-icon" type="button" aria-label="通知" @click="toast('目前没有新的待处理通知', 'info')"><Bell :size="19" /></button>
          <button class="topbar-avatar" type="button" aria-label="打开账户菜单" @click="userMenuOpen = !userMenuOpen">
            <span :style="{ background: state.user?.avatar_color || '#2038F5' }">{{ initials(state.user?.nickname || '兔') }}</span>
          </button>
        </div>

        <div v-if="userMenuOpen" class="user-menu-backdrop" @click="userMenuOpen = false"></div>
        <div v-if="userMenuOpen" class="user-menu">
          <div class="user-menu-head">
            <span class="user-avatar" :style="{ background: state.user?.avatar_color || '#2038F5' }">{{ initials(state.user?.nickname || '兔') }}</span>
            <div><strong>{{ state.user?.nickname || '兔南访客' }}</strong><small>@{{ state.user?.username || 'guest' }}</small></div>
          </div>
          <button v-if="state.staticMode" type="button" @click="handleReset"><RotateCcw :size="16" /> 恢复演示数据</button>
          <button type="button" @click="go('/app/agent')"><Sparkles :size="16" /> 打开 ETL-Agent</button>
          <button type="button" class="danger-text" @click="handleLogout"><LogOut :size="16" /> 退出当前空间</button>
        </div>
      </header>

      <main id="main-content" class="shell-content" tabindex="-1">
        <RouterView v-slot="{ Component }">
          <Transition name="page" mode="out-in">
            <component :is="Component" :key="route.path" />
          </Transition>
        </RouterView>
      </main>
    </div>

    <Teleport to="body">
      <Transition name="palette">
        <div v-if="paletteOpen" class="palette-layer" role="dialog" aria-modal="true" aria-label="全局搜索">
          <button class="palette-backdrop" type="button" aria-label="关闭搜索" @click="paletteOpen = false"></button>
          <section class="command-palette">
            <div class="palette-input-row">
              <Search :size="20" aria-hidden="true" />
              <input ref="paletteInput" v-model="paletteQuery" type="search" placeholder="搜索页面、流水线或动作…" aria-label="搜索内容" @keydown.esc="paletteOpen = false" />
              <kbd>ESC</kbd>
            </div>
            <div class="palette-results">
              <p class="palette-group-label">{{ paletteQuery ? '搜索结果' : '快捷操作' }}</p>
              <button v-for="item in paletteResults" :key="item.key" type="button" class="palette-result" @click="runPaletteItem(item)">
                <span class="palette-result-icon" :class="item.tone"><component :is="item.icon" :size="18" /></span>
                <span class="palette-result-copy"><strong>{{ item.label }}</strong><small>{{ item.hint }}</small></span>
                <span class="palette-enter">↵</span>
              </button>
              <p v-if="!paletteResults.length" class="palette-empty">没有找到匹配内容，换个关键词试试。</p>
            </div>
            <footer class="palette-foot">
              <span><kbd>↑</kbd><kbd>↓</kbd> 浏览</span><span><kbd>Enter</kbd> 打开</span><span>兔南命令中心</span>
            </footer>
          </section>
        </div>
      </Transition>
    </Teleport>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  Activity, Bell, ChevronDown, ChevronRight, Database, FilePlus2, LayoutDashboard, LogOut, Menu, PlugZap, Plus,
  RotateCcw, Search, Sparkles, UploadCloud, Workflow, X, Zap,
} from 'lucide-vue-next'
import TunanLogo from './TunanLogo.vue'
import { state, bootstrap, logout, resetDemo, toast } from '../lib/store'
import { initials } from '../lib/format'

const route = useRoute()
const router = useRouter()
const mobileOpen = ref(false)
const userMenuOpen = ref(false)
const paletteOpen = ref(false)
const paletteQuery = ref('')
const paletteInput = ref(null)

const failedCount = computed(() => state.runs.filter((run) => run.status === 'failed').length)
const primaryNav = computed(() => [
  { label: '总览', to: '/app', icon: LayoutDashboard, exact: true },
  { label: '流水线', to: '/app/pipelines', icon: Workflow },
  { label: 'ETL-Agent', to: '/app/agent', icon: Sparkles, agent: true },
  { label: '运行观测', to: '/app/runs', icon: Activity, badge: failedCount.value || '' },
])
const resourceNav = computed(() => [
  { label: '连接器', to: '/app/connectors', icon: PlugZap, count: state.connectors.length },
  { label: '数据目录', to: '/app/catalog', icon: Database, count: state.datasets.length },
])
const currentTitle = computed(() => route.meta.title || '工作台')

function isActive(item) {
  if (item.exact) return route.path === item.to
  return route.path === item.to || route.path.startsWith(`${item.to}/`)
}

function go(path) {
  userMenuOpen.value = false
  paletteOpen.value = false
  mobileOpen.value = false
  router.push(path)
}

function handleLogout() {
  logout()
  userMenuOpen.value = false
  router.push('/')
  toast('已退出当前空间', 'info')
}

function handleReset() {
  resetDemo()
  userMenuOpen.value = false
  mobileOpen.value = false
}

const paletteActions = [
  { key: 'action-new', label: '新建一条流水线', hint: '打开空白编排工作室', icon: Plus, tone: 'blue', action: () => go('/app/studio/new') },
  { key: 'action-agent', label: '让 ETL-Agent 搭一条', hint: '用一句话生成可执行方案', icon: Sparkles, tone: 'orange', action: () => go('/app/agent') },
  { key: 'action-upload', label: '上传 CSV 或 JSON', hint: '接入本地文件并解析字段', icon: UploadCloud, tone: 'green', action: () => go('/app/connectors?upload=1') },
  { key: 'action-runs', label: '查看失败运行', hint: '打开运行观测并定位异常', icon: Activity, tone: 'red', action: () => go('/app/runs?status=failed') },
]
const paletteResults = computed(() => {
  const query = paletteQuery.value.trim().toLowerCase()
  if (!query) return paletteActions
  const navEntries = [...primaryNav.value, ...resourceNav.value].map((item, index) => ({
    key: `nav-${index}`, label: item.label, hint: `前往${item.label}`, icon: item.icon, tone: 'blue', action: () => go(item.to),
  }))
  const pipelineEntries = state.pipelines.map((item) => ({
    key: `pipeline-${item.id}`, label: item.name, hint: `${item.folder} · ${item.connector_name || '未选数据源'}`, icon: Workflow, tone: 'green', action: () => go(`/app/studio/${item.id}`),
  }))
  return [...paletteActions, ...navEntries, ...pipelineEntries]
    .filter((item) => `${item.label} ${item.hint}`.toLowerCase().includes(query))
    .slice(0, 8)
})

function openPalette() {
  paletteOpen.value = true
  paletteQuery.value = ''
  nextTick(() => paletteInput.value?.focus())
}

function runPaletteItem(item) {
  item.action()
}

function handleKeydown(event) {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
    event.preventDefault()
    paletteOpen.value ? (paletteOpen.value = false) : openPalette()
  }
  if (event.key === 'Escape' && paletteOpen.value) paletteOpen.value = false
}

watch(() => route.path, () => {
  mobileOpen.value = false
  userMenuOpen.value = false
})

onMounted(async () => {
  window.addEventListener('keydown', handleKeydown)
  if (!state.ready) await bootstrap()
})
onBeforeUnmount(() => window.removeEventListener('keydown', handleKeydown))
</script>
