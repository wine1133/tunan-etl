<template>
  <div class="connectors-view">
    <header class="page-head">
      <div class="page-head-copy">
        <p class="page-eyebrow">CONNECTOR FABRIC</p>
        <h1 class="page-title">所有数据源，一个入口。</h1>
        <p class="page-subtitle">数据库、SaaS、消息队列、对象存储和本地文件接进同一张网。连接状态、健康分与同步时间一眼可见。</p>
      </div>
      <div class="page-actions">
        <button class="btn btn-white" type="button" @click="openUpload"><UploadCloud :size="16" /> 上传 CSV / JSON</button>
        <button class="btn btn-cobalt" type="button" @click="openCreate"><Plus :size="16" /> 新建连接器</button>
      </div>
    </header>

    <section class="fabric-strip">
      <div class="fabric-lead">
        <div class="fabric-orbit" aria-hidden="true"><span><PlugZap :size="22" /></span><i></i><i></i><i></i></div>
        <div><span>CONNECTED FABRIC</span><h2>{{ connectedCount }} 个连接正在稳定供数</h2><p>已累计同步 {{ compactNumber(totalRecords) }} 行数据</p></div>
      </div>
      <div class="fabric-stat"><span>平均健康分</span><strong>{{ averageHealth }}</strong><small>满分 100</small></div>
      <div class="fabric-stat"><span>覆盖类型</span><strong>{{ categoriesCount }}</strong><small>类数据源</small></div>
      <div class="fabric-stat"><span>最近同步</span><strong class="fabric-time">{{ latestSync }}</strong><small>自动刷新</small></div>
    </section>

    <section class="connector-toolbar panel">
      <div class="input-with-icon connector-search"><Search :size="17" /><input v-model="search" class="input" type="search" placeholder="搜索连接器名称、类型或用途…" aria-label="搜索连接器" /></div>
      <div class="category-chips" role="group" aria-label="按类别筛选">
        <button type="button" class="filter-chip" :class="{ active: activeCategory === 'all' }" @click="activeCategory = 'all'">全部 <span>{{ state.connectors.length }}</span></button>
        <button v-for="category in categories" :key="category" type="button" class="filter-chip" :class="{ active: activeCategory === category }" @click="activeCategory = category">{{ category }} <span>{{ countByCategory(category) }}</span></button>
      </div>
    </section>

    <div class="connector-results-head"><span>共 <b>{{ filteredConnectors.length }}</b> 个连接器</span><span v-if="state.connectors.some((item) => item.status === 'degraded')" class="degraded-note"><AlertTriangle :size="13" /> 有 {{ state.connectors.filter((item) => item.status === 'degraded').length }} 个连接需要关注</span></div>

    <section v-if="filteredConnectors.length" class="connector-grid">
      <article v-for="item in filteredConnectors" :key="item.id" class="connector-card panel" :class="`status-${item.status}`" :style="{ '--accent': item.color }">
        <div class="connector-card-top">
          <ConnectorIcon :icon-key="item.icon_key" :color="item.color" :size="24" />
          <div class="connector-card-badges"><span class="connector-type">{{ item.type }}</span><StatusPill :status="item.status" /></div>
        </div>
        <div class="connector-card-title"><h2>{{ item.name }}</h2><p>{{ item.description }}</p></div>
        <div v-if="item.status === 'degraded'" class="connector-alert"><AlertTriangle :size="14" /><span>最近一次同步超时，建议先运行连接测试。</span></div>
        <div class="connector-health">
          <div class="health-label-row"><span>连接健康分</span><strong>{{ item.health_score }}<small>/100</small></strong></div>
          <i><em :style="{ width: `${item.health_score}%`, background: item.health_score < 85 ? '#FF5B2E' : item.color }"></em></i>
        </div>
        <div class="connector-metrics">
          <div><span>累计同步</span><strong>{{ compactNumber(item.records_synced || 0) }} <small>行</small></strong></div>
          <div><span>最近同步</span><strong class="metric-time">{{ timeAgo(item.last_sync_at) }}</strong></div>
          <div v-if="item.row_sample_count"><span>样例文件</span><strong>{{ item.row_sample_count }} <small>行可运行</small></strong></div>
          <div v-else><span>接入类别</span><strong>{{ item.category }}</strong></div>
        </div>
        <footer class="connector-card-foot">
          <button class="btn btn-ghost btn-sm" type="button" :disabled="testingId === item.id" @click="test(item)"><LoaderCircle v-if="testingId === item.id" :size="13" class="spin" /><RefreshCw v-else :size="13" /> {{ testingId === item.id ? '测试中…' : '测试连接' }}</button>
          <button class="btn btn-soft btn-sm" type="button" @click="useConnector(item)">建流水线 <ArrowUpRight :size="14" /></button>
        </footer>
      </article>
    </section>

    <section v-else class="empty-state panel">
      <span><PlugZap :size="24" /></span><strong>没有找到匹配的连接器</strong><p>换一个关键词，或者直接上传一份 CSV / JSON 文件接入新数据。</p>
      <button class="btn btn-cobalt btn-sm" type="button" @click="openUpload"><UploadCloud :size="14" /> 上传文件</button>
    </section>

    <Teleport to="body">
      <Transition name="modal">
        <div v-if="createOpen" class="modal-layer" role="dialog" aria-modal="true" aria-labelledby="create-connector-title">
          <button class="modal-backdrop" type="button" aria-label="关闭弹窗" @click="createOpen = false"></button>
          <form class="modal-card" @submit.prevent="submitCreate">
            <div class="modal-head"><div><h2 id="create-connector-title">新建连接器</h2><p>先登记连接信息；演示环境会创建连接并立即标记为可用。</p></div><button class="icon-btn" type="button" aria-label="关闭" @click="createOpen = false"><X :size="19" /></button></div>
            <div class="modal-body">
              <div class="field"><label class="field-label" for="connector-name">连接器名称</label><input id="connector-name" v-model="createForm.name" class="input" required maxlength="80" placeholder="例如：生产订单 PostgreSQL" /></div>
              <div class="modal-grid-2"><div class="field"><label class="field-label" for="connector-type">类型</label><select id="connector-type" v-model="createForm.type" class="select"><option>PostgreSQL</option><option>MySQL</option><option>REST API</option><option>Kafka</option><option>Feishu</option><option>OSS</option><option>SAP</option><option>Webhook</option></select></div><div class="field"><label class="field-label" for="connector-category">类别</label><select id="connector-category" v-model="createForm.category" class="select"><option>数据库</option><option>应用接口</option><option>协同办公</option><option>消息队列</option><option>对象存储</option><option>CRM</option><option>ERP</option></select></div></div>
              <div class="field"><label class="field-label" for="connector-desc">用途说明</label><textarea id="connector-desc" v-model="createForm.description" class="textarea" rows="3" maxlength="240" placeholder="这个连接器会为哪些流水线提供什么数据？"></textarea></div>
              <div class="form-note"><ShieldCheck :size="15" /><span>生产环境请把密钥放在环境变量或密钥管理服务里，不要写进流水线配置。</span></div>
            </div>
            <div class="modal-foot"><button class="btn btn-ghost" type="button" @click="createOpen = false">取消</button><button class="btn btn-cobalt" type="submit" :disabled="creating"><LoaderCircle v-if="creating" :size="15" class="spin" /><Plus v-else :size="15" /> {{ creating ? '正在创建…' : '创建连接器' }}</button></div>
          </form>
        </div>
      </Transition>

      <Transition name="modal">
        <div v-if="uploadOpen" class="modal-layer" role="dialog" aria-modal="true" aria-labelledby="upload-title">
          <button class="modal-backdrop" type="button" aria-label="关闭弹窗" @click="uploadOpen = false"></button>
          <form class="modal-card" @submit.prevent="submitUpload">
            <div class="modal-head"><div><h2 id="upload-title">上传文件并接入</h2><p>支持 UTF-8 / GB18030 的 CSV、JSON 与 NDJSON，单次最多 5MB 和 5000 行。</p></div><button class="icon-btn" type="button" aria-label="关闭" @click="uploadOpen = false"><X :size="19" /></button></div>
            <div class="modal-body">
              <label class="upload-drop" :class="{ dragging: dragOver, chosen: uploadFile }" @dragover.prevent="dragOver = true" @dragleave.prevent="dragOver = false" @drop.prevent="handleDrop">
                <input ref="fileInput" type="file" accept=".csv,.json,.ndjson,text/csv,application/json" class="sr-only" @change="handleFilePick" />
                <span class="upload-drop-icon"><CloudUpload :size="24" /></span>
                <template v-if="uploadFile"><strong>{{ uploadFile.name }}</strong><p>{{ (uploadFile.size / 1024).toFixed(1) }} KB · 点击可更换文件</p></template>
                <template v-else><strong>把文件拖到这里，或点击选择</strong><p>CSV 第一行会作为字段名；JSON 支持对象数组或 { rows: [...] }</p></template>
              </label>
              <div class="modal-grid-2"><div class="field"><label class="field-label" for="upload-name">连接器名称 <span class="field-hint">可选</span></label><input id="upload-name" v-model="uploadName" class="input" maxlength="80" placeholder="不填则使用文件名" /></div><div class="field"><label class="field-label" for="upload-category">类别</label><select id="upload-category" v-model="uploadCategory" class="select"><option>文件</option><option>财务</option><option>运营</option><option>订单</option><option>客户</option></select></div></div>
              <div class="form-note"><FileText :size="15" /><span>上传后可以直接 “建流水线”，在工作室里用过滤、去重、类型修正与质量门处理这批样例数据。</span></div>
            </div>
            <div class="modal-foot"><button class="btn btn-ghost" type="button" @click="uploadOpen = false">取消</button><button class="btn btn-cobalt" type="submit" :disabled="uploading || !uploadFile"><LoaderCircle v-if="uploading" :size="15" class="spin" /><UploadCloud v-else :size="15" /> {{ uploading ? '正在解析…' : '上传并接入' }}</button></div>
          </form>
        </div>
      </Transition>
    </Teleport>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  AlertTriangle, ArrowUpRight, CloudUpload, FileText, LoaderCircle, PlugZap, Plus, RefreshCw, Search, ShieldCheck, UploadCloud, X,
} from 'lucide-vue-next'
import ConnectorIcon from '../components/ConnectorIcon.vue'
import StatusPill from '../components/StatusPill.vue'
import { state, createConnector, testConnector, uploadConnector, toast } from '../lib/store'
import { compactNumber, timeAgo } from '../lib/format'

const route = useRoute()
const router = useRouter()
const search = ref('')
const activeCategory = ref('all')
const testingId = ref(null)
const createOpen = ref(false)
const creating = ref(false)
const uploadOpen = ref(false)
const uploading = ref(false)
const uploadFile = ref(null)
const uploadName = ref('')
const uploadCategory = ref('文件')
const dragOver = ref(false)
const fileInput = ref(null)
const createForm = reactive({ name: '', type: 'PostgreSQL', category: '数据库', description: '' })

const categories = computed(() => [...new Set(state.connectors.map((item) => item.category).filter(Boolean))])
const categoriesCount = computed(() => categories.value.length)
const connectedCount = computed(() => state.connectors.filter((item) => item.status === 'connected').length)
const totalRecords = computed(() => state.connectors.reduce((sum, item) => sum + Number(item.records_synced || 0), 0))
const averageHealth = computed(() => state.connectors.length ? Math.round(state.connectors.reduce((sum, item) => sum + Number(item.health_score || 0), 0) / state.connectors.length) : 100)
const latestSync = computed(() => {
  const latest = state.connectors.map((item) => new Date(item.last_sync_at || 0).getTime()).filter(Boolean).sort((a, b) => b - a)[0]
  return latest ? timeAgo(new Date(latest).toISOString()) : '—'
})
const filteredConnectors = computed(() => {
  const keyword = search.value.trim().toLowerCase()
  return state.connectors.filter((item) => {
    if (activeCategory.value !== 'all' && item.category !== activeCategory.value) return false
    if (!keyword) return true
    return `${item.name} ${item.type} ${item.category} ${item.description}`.toLowerCase().includes(keyword)
  })
})
const countByCategory = (category) => state.connectors.filter((item) => item.category === category).length

function openCreate() { createForm.name = ''; createForm.type = 'PostgreSQL'; createForm.category = '数据库'; createForm.description = ''; createOpen.value = true }
function openUpload() { uploadFile.value = null; uploadName.value = ''; uploadCategory.value = '文件'; uploadOpen.value = true }
function useConnector(item) { router.push({ path: '/app/studio/new', query: { connector: item.id } }) }

async function test(item) {
  if (testingId.value) return
  testingId.value = item.id
  try {
    const updated = await testConnector(item.id)
    toast(`“${item.name}”连接测试通过，健康分 ${updated.health_score}`, 'success')
  } catch (error) { toast(error.message || '连接测试失败', 'error') }
  finally { testingId.value = null }
}

async function submitCreate() {
  if (!createForm.name.trim()) return
  creating.value = true
  try {
    const colors = { PostgreSQL: '#2F6FED', MySQL: '#2038F5', Kafka: '#6B4EFF', OSS: '#FF8A1F', SAP: '#5E6A80', Feishu: '#13A36B' }
    const icons = { PostgreSQL: 'database', MySQL: 'database', Kafka: 'stream', Feishu: 'sheet', OSS: 'cloud', SAP: 'cpu', 'REST API': 'api', Webhook: 'webhook' }
    await createConnector({ ...createForm, status: 'connected', icon_key: icons[createForm.type] || 'database', color: colors[createForm.type] || '#2038F5' })
    createOpen.value = false
    toast(`连接器“${createForm.name}”已创建`, 'success')
  } catch (error) { toast(error.message || '创建失败', 'error') }
  finally { creating.value = false }
}

function pickUploadFile(file) {
  if (!file) return
  if (file.size > 5 * 1024 * 1024) { toast('文件不能超过 5MB', 'warning'); return }
  uploadFile.value = file
}
function handleFilePick(event) { pickUploadFile(event.target.files?.[0]); event.target.value = '' }
function handleDrop(event) { dragOver.value = false; pickUploadFile(event.dataTransfer?.files?.[0]) }
async function submitUpload() {
  if (!uploadFile.value || uploading.value) return
  uploading.value = true
  try {
    const connector = await uploadConnector(uploadFile.value, uploadName.value, uploadCategory.value)
    uploadOpen.value = false
    toast(`已接入 ${connector.records_synced} 行数据，可开始搭建流水线`, 'success')
  } catch (error) { toast(error.message || '文件解析失败', 'error') }
  finally { uploading.value = false }
}

watch(() => route.query.upload, (value) => { if (value === '1') openUpload() })
onMounted(() => { if (route.query.upload === '1') openUpload() })
</script>

<style scoped>
.fabric-strip { display: grid; grid-template-columns: 1.6fr repeat(3, .65fr); border-radius: 22px; overflow: hidden; margin-bottom: 17px; background: var(--ink); color: #fff; box-shadow: 0 16px 36px rgba(13, 19, 33, .15); }
.fabric-lead { position: relative; display: flex; align-items: center; gap: 20px; padding: 24px 28px; overflow: hidden; }
.fabric-lead::after { content: ""; position: absolute; right: -80px; top: -120px; width: 280px; height: 280px; border-radius: 50%; border: 1px solid rgba(255, 255, 255, .1); box-shadow: 0 0 0 38px rgba(255, 255, 255, .025), 0 0 0 76px rgba(255, 255, 255, .018); }
.fabric-orbit { position: relative; width: 70px; height: 70px; flex: 0 0 auto; display: flex; align-items: center; justify-content: center; border-radius: 50%; border: 1px dashed rgba(255, 255, 255, .22); }
.fabric-orbit > span { width: 42px; height: 42px; display: inline-flex; align-items: center; justify-content: center; border-radius: 13px; background: var(--cobalt); color: #fff; box-shadow: 0 8px 20px rgba(32, 56, 245, .4); }
.fabric-orbit i { position: absolute; width: 7px; height: 7px; border-radius: 50%; background: var(--signal); }
.fabric-orbit i:nth-child(2) { left: 4px; top: 15px; } .fabric-orbit i:nth-child(3) { right: 4px; bottom: 14px; background: #4FDDA5; } .fabric-orbit i:nth-child(4) { right: 14px; top: 4px; background: #8FA5FF; }
.fabric-lead > div:last-child { position: relative; z-index: 1; }
.fabric-lead span { font-family: var(--font-display); font-size: 8px; font-weight: 650; letter-spacing: .13em; color: #8190AE; }
.fabric-lead h2 { margin: 6px 0 4px; font-size: 21px; letter-spacing: -.03em; }
.fabric-lead p { margin: 0; color: #8D9AB4; font-size: 11px; }
.fabric-stat { position: relative; z-index: 1; padding: 22px 19px; border-left: 1px solid rgba(255, 255, 255, .09); display: flex; flex-direction: column; justify-content: center; }
.fabric-stat span { color: #8997B2; font-size: 9px; }
.fabric-stat strong { margin-top: 7px; font-family: var(--font-display); font-size: 26px; line-height: 1; letter-spacing: -.04em; }
.fabric-stat .fabric-time { font-family: var(--font-sans); font-size: 15px; letter-spacing: -.02em; }
.fabric-stat small { margin-top: 7px; color: #667591; font-size: 8px; }
.connector-toolbar { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; padding: 13px; border-radius: 16px; margin-bottom: 13px; }
.connector-search { flex: 1 1 250px; min-width: 230px; }
.connector-search .input { min-height: 38px; background: #F8FAFD; border-color: transparent; }
.connector-search .input:focus { background: #fff; border-color: var(--cobalt); }
.category-chips { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.connector-results-head { display: flex; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin: 0 2px 11px; color: #7B879E; font-size: 11px; }
.connector-results-head b { color: var(--ink); font-family: var(--font-display); }
.degraded-note { display: inline-flex; align-items: center; gap: 5px; color: var(--warning); }
.connector-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
.connector-card { position: relative; padding: 20px 20px 16px; display: flex; flex-direction: column; border-radius: 19px; overflow: hidden; }
.connector-card::before { content: ""; position: absolute; left: 0; right: 0; top: 0; height: 3px; background: var(--accent); opacity: .85; }
.connector-card.status-degraded { border-color: #F1D3B0; }
.connector-card.status-degraded::before { background: #E89A38; }
.connector-card-top { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.connector-card-top :deep(.connector-icon) { width: 47px; height: 47px; border-radius: 13px; }
.connector-card-badges { display: flex; align-items: center; gap: 6px; }
.connector-type { padding: 3px 7px; border-radius: 6px; background: #F1F4F9; color: #6B7790; font-family: var(--font-display); font-size: 9px; font-weight: 600; }
.connector-card-title { margin-top: 17px; }
.connector-card-title h2 { margin: 0; font-size: 16px; letter-spacing: -.025em; }
.connector-card-title p { min-height: 44px; margin: 7px 0 0; color: #6A768D; font-size: 11px; line-height: 1.65; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.connector-alert { display: flex; align-items: flex-start; gap: 6px; margin-top: 11px; padding: 8px 9px; border-radius: 8px; background: var(--warning-soft); color: #945015; font-size: 9px; line-height: 1.45; }
.connector-alert svg { flex: 0 0 auto; margin-top: 1px; }
.connector-health { margin-top: 17px; }
.health-label-row { display: flex; justify-content: space-between; align-items: baseline; color: #7D899F; font-size: 9px; }
.health-label-row strong { font-family: var(--font-display); font-size: 12px; color: var(--ink); }
.health-label-row small { color: #909BAF; font-size: 8px; font-weight: 400; }
.connector-health > i { display: block; height: 5px; margin-top: 6px; border-radius: 99px; background: #E7EBF2; overflow: hidden; }
.connector-health em { display: block; height: 100%; border-radius: inherit; }
.connector-metrics { display: grid; grid-template-columns: 1fr 1fr; gap: 13px; margin-top: 15px; padding: 12px 0; border-top: 1px solid var(--line-soft); border-bottom: 1px solid var(--line-soft); }
.connector-metrics span { display: block; color: #8B96AB; font-size: 8px; }
.connector-metrics strong { display: block; margin-top: 3px; font-family: var(--font-display); font-size: 11px; line-height: 1.35; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.connector-metrics strong small { color: #8D98AD; font-family: var(--font-sans); font-size: 8px; font-weight: 400; }
.connector-metrics .metric-time { font-family: var(--font-sans); font-size: 10px; }
.connector-card-foot { display: flex; gap: 7px; margin-top: 14px; }
.connector-card-foot .btn { flex: 1; padding: 0 9px; }
.form-note { display: flex; align-items: flex-start; gap: 8px; padding: 10px 11px; border-radius: 10px; background: #F3F6FC; color: #6A768D; }
.form-note svg { flex: 0 0 auto; margin-top: 2px; color: var(--cobalt); }
.form-note span { font-size: 10px; line-height: 1.6; }
.upload-drop { position: relative; min-height: 168px; padding: 22px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 7px; text-align: center; border: 1.5px dashed #BFCADF; border-radius: 15px; background: #F8FAFD; cursor: pointer; transition: all .18s ease; }
.upload-drop:hover, .upload-drop.dragging { border-color: var(--cobalt); background: var(--cobalt-soft); }
.upload-drop.chosen { border-style: solid; border-color: #A7DFC5; background: #F2FBF7; }
.upload-drop-icon { width: 48px; height: 48px; display: inline-flex; align-items: center; justify-content: center; border-radius: 14px; background: var(--cobalt-soft); color: var(--cobalt); }
.upload-drop strong { font-size: 12px; color: var(--ink); }
.upload-drop p { max-width: 350px; margin: 0; color: #8792A8; font-size: 10px; line-height: 1.55; }
@media (max-width: 1180px) { .connector-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 900px) { .fabric-strip { grid-template-columns: 1fr 1fr 1fr; } .fabric-lead { grid-column: 1 / -1; } .fabric-stat { border-top: 1px solid rgba(255, 255, 255, .09); } .fabric-stat:nth-child(2) { border-left: 0; } }
@media (max-width: 680px) { .connector-grid { grid-template-columns: 1fr; } .fabric-strip { grid-template-columns: 1fr; } .fabric-lead { grid-column: auto; padding: 21px; } .fabric-stat { border-left: 0; border-top: 1px solid rgba(255, 255, 255, .09); padding: 15px 21px; } .fabric-lead h2 { font-size: 18px; } .fabric-orbit { width: 54px; height: 54px; } }
</style>
