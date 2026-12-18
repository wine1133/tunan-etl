<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  BookOpenText, Check, ChevronRight, Clock3, Database, FileText,
  Layers3, LoaderCircle, Play, Plus, RefreshCw, Search, Trash2,
  UploadCloud, X,
} from 'lucide-vue-next'
import { api } from '../lib/api'
import { formatDate } from '../lib/format'
import { isAdmin } from '../lib/auth'

const kbs = ref([])
const docs = ref([])
const selectedKb = ref(null)
const selectedDocId = ref(null)
const detail = ref(null)
const loading = ref(true)
const detailLoading = ref(false)
const uploading = ref(false)
const processing = ref(false)
const error = ref('')
const toast = ref('')
const file = ref(null)
const uploadName = ref('')
const fileInput = ref(null)
const filterText = ref('')
const activeTab = ref('elements')

const stages = ['待解析', '待描述', '待切分', '待向量化', '待抽取', '已完成']
const currentStageIndex = computed(() => stages.indexOf(detail.value?.process_stage || ''))
const filteredDocs = computed(() => {
  const q = filterText.value.trim().toLowerCase()
  if (!q) return docs.value
  return docs.value.filter((doc) => doc.name.toLowerCase().includes(q) || doc.kb_name.toLowerCase().includes(q))
})
const selectedKbInfo = computed(() => kbs.value.find((kb) => kb.id === selectedKb.value))

onMounted(loadInitial)

async function loadInitial() {
  loading.value = true
  try {
    await Promise.all([loadKbs(), loadDocs()])
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

async function loadKbs() {
  kbs.value = await api('/api/knowledge-bases')
  if (!selectedKb.value && kbs.value.length) selectedKb.value = kbs.value[0].id
}

async function loadDocs() {
  const query = selectedKb.value ? `?kb_id=${selectedKb.value}` : ''
  docs.value = await api(`/api/documents${query}`)
}

async function changeKb() {
  selectedDocId.value = null
  detail.value = null
  loading.value = true
  try { await loadDocs() } finally { loading.value = false }
}

function onFileChange(event) {
  const next = event.target.files?.[0]
  if (next) setFile(next)
}

function onDrop(event) {
  const next = event.dataTransfer?.files?.[0]
  if (next) setFile(next)
}

function setFile(next) {
  file.value = next
  uploadName.value = uploadName.value || next.name.replace(/\.[^.]+$/, '')
  error.value = ''
}

function clearFile() {
  file.value = null
  uploadName.value = ''
  if (fileInput.value) fileInput.value.value = ''
}

async function upload() {
  if (!file.value || !selectedKb.value || uploading.value) return
  uploading.value = true
  error.value = ''
  try {
    const form = new FormData()
    form.append('file', file.value)
    form.append('kb_id', String(selectedKb.value))
    form.append('name', uploadName.value.trim())
    const doc = await api('/api/documents/upload', { method: 'POST', body: form })
    toast.value = `《${doc.name}》已解析并完成图谱抽取`
    clearFile()
    await Promise.all([loadDocs(), loadKbs()])
    await openDocument(doc.id)
  } catch (err) {
    error.value = err.message || '上传失败'
  } finally {
    uploading.value = false
  }
}

async function openDocument(id) {
  selectedDocId.value = id
  detailLoading.value = true
  activeTab.value = 'elements'
  try {
    detail.value = await api(`/api/documents/${id}`)
  } catch (err) {
    error.value = err.message
  } finally {
    detailLoading.value = false
  }
}

async function processCurrent() {
  if (!detail.value || processing.value) return
  processing.value = true
  error.value = ''
  try {
    detail.value = await api(`/api/documents/${detail.value.id}/process`, { method: 'POST' })
    toast.value = '文档已重新完成五个处理阶段'
    await Promise.all([loadDocs(), loadKbs()])
  } catch (err) {
    error.value = err.message || '处理失败'
  } finally {
    processing.value = false
  }
}

async function removeDocument(doc) {
  if (!window.confirm(`确定删除《${doc.name}》？其页面元素、片段和关联提及也会删除。`)) return
  try {
    await api(`/api/documents/${doc.id}`, { method: 'DELETE' })
    if (selectedDocId.value === doc.id) { selectedDocId.value = null; detail.value = null }
    await Promise.all([loadDocs(), loadKbs()])
    toast.value = '文档已删除'
  } catch (err) {
    error.value = err.message
  }
}

function stageClass(stage) {
  if (stage === '已完成') return 'tag-success'
  if (stage === '处理失败') return 'tag-danger'
  return 'tag-warning'
}
</script>

<template>
  <div class="knowledge-page">
    <div class="page-heading">
      <div><h1>资料与入库</h1><p>上传手册后自动完成「解析 → 描述 → 切分 → 向量化 → 抽取」，每个阶段都有任务记录。</p></div>
      <button type="button" class="btn btn-outline" :disabled="loading" @click="loadInitial"><RefreshCw :size="16" :class="{ spin: loading }" /> 刷新</button>
    </div>

    <div v-if="error" class="notice error"><X :size="15" /> {{ error }}</div>
    <div v-if="toast" class="notice success"><Check :size="15" /> {{ toast }}<button type="button" @click="toast = ''"><X :size="14" /></button></div>

    <section class="ingest-panel panel-cut">
      <div class="ingest-copy">
        <span class="eyebrow">ONE-CLICK INGESTION</span>
        <h2>把下一份设备资料放进来</h2>
        <p>支持 PDF、DOCX、Markdown、TXT、CSV、JSON。上传后立即解析并自动抽取实体与关系。</p>
        <div class="kb-summary">
          <div><strong class="mono">{{ kbs.length }}</strong><span>知识库</span></div>
          <div><strong class="mono">{{ selectedKbInfo?.document_count || 0 }}</strong><span>当前资料</span></div>
          <div><strong class="mono">{{ selectedKbInfo?.chunk_count || 0 }}</strong><span>知识片段</span></div>
        </div>
      </div>

      <div class="ingest-form">
        <div class="ingest-row">
          <div class="field"><label for="kb-select">入库到知识库</label><select id="kb-select" v-model.number="selectedKb" class="select" @change="changeKb"><option v-for="kb in kbs" :key="kb.id" :value="kb.id">{{ kb.name }} · {{ kb.document_count }} 本</option></select></div>
          <div class="field"><label for="doc-name">文档显示名称</label><input id="doc-name" v-model="uploadName" class="input" type="text" maxlength="80" placeholder="不填则使用文件名" /></div>
        </div>
        <div class="upload-row">
          <div class="mini-dropzone" :class="{ selected: file }" @dragover.prevent @drop.prevent="onDrop" @click="fileInput?.click()">
            <UploadCloud :size="21" />
            <div><strong>{{ file ? file.name : '点击选择或拖入文件' }}</strong><span>{{ file ? `${(file.size / 1024).toFixed(1)} KB` : '单个文件不超过 20 MB' }}</span></div>
            <button v-if="file" type="button" class="clear-file" aria-label="移除文件" @click.stop="clearFile"><X :size="14" /></button>
            <input ref="fileInput" class="sr-only" type="file" accept=".txt,.md,.pdf,.docx,.csv,.json" @change="onFileChange" />
          </div>
          <button type="button" class="btn btn-primary ingest-btn" :disabled="!file || uploading" @click="upload">
            <LoaderCircle v-if="uploading" :size="17" class="spin" /><Play v-else :size="16" />
            {{ uploading ? '解析与抽取中…' : '上传并一键处理' }}
          </button>
        </div>
      </div>
    </section>

    <div class="knowledge-layout">
      <section class="docs-panel panel">
        <div class="docs-head">
          <div><span class="eyebrow">DOCUMENT REGISTRY</span><h2>文档台账 <span class="mono">{{ docs.length }}</span></h2></div>
          <div class="docs-search"><Search :size="15" /><input v-model="filterText" type="search" placeholder="筛选文档名或知识库" /></div>
        </div>

        <div v-if="loading" class="docs-loading"><div class="loading-line"></div><p>正在读取资料台账…</p></div>
        <div v-else-if="!filteredDocs.length" class="empty-state"><strong>当前知识库还没有资料</strong>上传一份手册，系统会自动切分并生成图谱。</div>
        <div v-else class="table-wrap">
          <table class="data-table docs-table">
            <thead><tr><th>文档</th><th>所属知识库</th><th>处理阶段</th><th>结构</th><th>更新</th><th></th></tr></thead>
            <tbody>
              <tr v-for="doc in filteredDocs" :key="doc.id" :class="{ selected: selectedDocId === doc.id }" @click="openDocument(doc.id)">
                <td><div class="doc-cell"><span class="doc-icon"><FileText :size="17" /></span><div><strong>{{ doc.name }}</strong><small>{{ doc.file_type }} · {{ doc.pages }} 页 · {{ doc.size ? `${(doc.size / 1024).toFixed(1)} KB` : '' }}</small></div></div></td>
                <td><span class="kb-cell">{{ doc.kb_name }}</span></td>
                <td><div class="stage-cell"><span class="tag" :class="stageClass(doc.process_stage)">{{ doc.process_stage }}</span><div class="mini-progress"><i :style="{ width: `${doc.progress}%` }"></i></div></div></td>
                <td><span class="mono structure-count">{{ doc.element_count }} 元素 / {{ doc.chunk_count }} 片段</span></td>
                <td><span class="date-cell">{{ formatDate(doc.updated_at) }}</span></td>
                <td class="row-actions"><button v-if="isAdmin" type="button" class="row-delete" aria-label="删除文档" @click.stop="removeDocument(doc)"><Trash2 :size="15" /></button><ChevronRight :size="15" /></td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <aside class="detail-panel panel">
        <template v-if="detailLoading"><div class="detail-loading"><LoaderCircle :size="20" class="spin" /><span>读取页面元素…</span></div></template>
        <template v-else-if="detail">
          <div class="detail-head">
            <div><span class="eyebrow">DOCUMENT DETAIL</span><h3>{{ detail.name }}</h3><p>{{ detail.kb_name }} · {{ detail.file_type }} · 第 {{ detail.pages }} 页</p></div>
            <button type="button" class="icon-button" aria-label="关闭详情" @click="detail = null; selectedDocId = null"><X :size="16" /></button>
          </div>

          <div class="pipeline-card">
            <div class="pipeline-title"><span>五阶段处理链</span><span class="mono">{{ detail.progress }}%</span></div>
            <div class="pipeline-steps">
              <div v-for="(stage, index) in stages.slice(0, 5)" :key="stage" class="pipeline-step" :class="{ done: currentStageIndex > index || detail.process_stage === '已完成', active: currentStageIndex === index }">
                <i><Check v-if="currentStageIndex > index || detail.process_stage === '已完成'" :size="10" /></i>
                <span>{{ stage }}</span>
              </div>
            </div>
            <div class="pipeline-bar"><i :style="{ width: `${detail.progress}%` }"></i></div>
            <div class="pipeline-foot"><span>{{ detail.summary || '暂无摘要' }}</span><button type="button" class="btn btn-dark btn-sm" :disabled="processing" @click="processCurrent"><LoaderCircle v-if="processing" :size="13" class="spin" /><RefreshCw v-else :size="13" /> {{ processing ? '处理中' : '重新一键处理' }}</button></div>
          </div>

          <div class="detail-tabs">
            <button type="button" :class="{ active: activeTab === 'elements' }" @click="activeTab = 'elements'">页面元素 <span class="mono">{{ detail.elements.length }}</span></button>
            <button type="button" :class="{ active: activeTab === 'chunks' }" @click="activeTab = 'chunks'">知识片段 <span class="mono">{{ detail.chunks.length }}</span></button>
            <button type="button" :class="{ active: activeTab === 'tasks' }" @click="activeTab = 'tasks'">任务记录 <span class="mono">{{ detail.tasks.length }}</span></button>
          </div>

          <div class="detail-body">
            <template v-if="activeTab === 'elements'">
              <article v-for="element in detail.elements" :key="element.id" class="element-card">
                <div class="element-top"><span class="tag">{{ element.element_type === 'table' ? '表格' : '文本' }}</span><span class="mono">P{{ element.page_no }}</span></div>
                <strong>{{ element.title }}</strong>
                <p>{{ element.content }}</p>
              </article>
            </template>
            <template v-else-if="activeTab === 'chunks'">
              <article v-for="chunk in detail.chunks" :key="chunk.id" class="chunk-card">
                <div class="element-top"><span class="mono">CHUNK #{{ chunk.id }}</span><span class="mono">{{ chunk.token_count }} tokens</span></div>
                <p>{{ chunk.content }}</p>
              </article>
            </template>
            <template v-else>
              <div v-for="task in detail.tasks" :key="task.id" class="task-row"><span class="tag" :class="task.status === '成功' ? 'tag-success' : 'tag-danger'">{{ task.status }}</span><div><strong>{{ task.stage }}</strong><span>{{ task.message }}</span></div><small class="mono">{{ formatDate(task.created_at) }}</small></div>
            </template>
          </div>
        </template>
        <div v-else class="detail-empty"><BookOpenText :size="28" :stroke-width="1.5" /><strong>选择文档查看处理详情</strong><p>右侧会展示五阶段任务、页面元素和知识片段。</p></div>
      </aside>
    </div>
  </div>
</template>

<style scoped>
.knowledge-page { max-width: 1480px; margin: 0 auto; }
.notice { display: flex; align-items: center; gap: 8px; margin-bottom: 13px; padding: 10px 12px; font-size: 12px; border: 1px solid; }
.notice.error { border-color: #e7b3a9; background: #fae8e4; color: #a63120; }
.notice.success { border-color: #add4c5; background: #e7f4ef; color: #12614e; }
.notice button { margin-left: auto; display: grid; place-items: center; background: transparent; cursor: pointer; }
.ingest-panel { display: grid; grid-template-columns: .72fr 1.28fr; gap: 32px; padding: 24px 26px; margin-bottom: 18px; border: 1px solid #a8c0c2; background: #eaf2f1; box-shadow: var(--shadow-sm); }
.ingest-copy h2 { margin: 9px 0 8px; font-family: var(--font-display); font-size: 28px; letter-spacing: -.04em; }
.ingest-copy p { max-width: 430px; margin: 0; color: var(--muted); font-size: 12.5px; }
.kb-summary { display: flex; gap: 21px; margin-top: 19px; padding-top: 13px; border-top: 1px solid var(--line); }
.kb-summary strong, .kb-summary span { display: block; }
.kb-summary strong { font-size: 20px; line-height: 1.1; }
.kb-summary span { margin-top: 3px; color: var(--muted); font-size: 9.5px; }
.ingest-form { align-self: center; }
.ingest-row { display: grid; grid-template-columns: .85fr 1.15fr; gap: 10px; }
.upload-row { display: grid; grid-template-columns: 1fr auto; gap: 10px; margin-top: 10px; }
.mini-dropzone { position: relative; min-height: 52px; display: flex; align-items: center; gap: 10px; padding: 8px 12px; border: 1px dashed #8fabad; background: rgba(255, 255, 255, .72); color: var(--teal-deep); cursor: pointer; }
.mini-dropzone.selected { border-style: solid; background: #fff; }
.mini-dropzone > div { min-width: 0; }
.mini-dropzone strong, .mini-dropzone span { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.mini-dropzone strong { max-width: 340px; font-size: 12px; }
.mini-dropzone span { margin-top: 2px; color: var(--muted); font-size: 10px; }
.clear-file { position: absolute; top: 7px; right: 7px; width: 25px; height: 25px; display: grid; place-items: center; border: 1px solid var(--line); background: #fff; cursor: pointer; }
.ingest-btn { min-width: 168px; }
.knowledge-layout { display: grid; grid-template-columns: minmax(0, 1fr) 390px; gap: 18px; align-items: start; }
.docs-panel { min-width: 0; overflow: hidden; background: #fff; }
.docs-head { display: flex; align-items: flex-end; justify-content: space-between; gap: 15px; padding: 17px 18px 14px; border-bottom: 1px solid var(--line); }
.docs-head h2 { margin: 4px 0 0; font-size: 20px; letter-spacing: -.025em; }
.docs-head h2 span { margin-left: 4px; color: var(--muted); font-size: 13px; font-weight: 500; }
.docs-search { display: flex; align-items: center; gap: 7px; padding: 0 9px; border: 1px solid var(--line); background: var(--paper); color: var(--muted); }
.docs-search input { width: 165px; height: 33px; border: 0; outline: 0; background: transparent; font-size: 11px; }
.docs-loading { padding: 90px 25px; text-align: center; }
.docs-loading .loading-line { max-width: 190px; margin: 0 auto 13px; }
.docs-loading p { color: var(--muted); font-size: 12px; }
.table-wrap { overflow-x: auto; }
.docs-table { min-width: 760px; }
.docs-table tbody tr { cursor: pointer; }
.docs-table tbody tr.selected { background: #edf6f4; box-shadow: inset 3px 0 var(--signal); }
.doc-cell { display: flex; align-items: center; gap: 10px; min-width: 220px; }
.doc-icon { width: 32px; height: 36px; display: grid; place-items: center; border: 1px solid var(--line); background: var(--mist); color: var(--teal-deep); }
.doc-cell strong, .doc-cell small { display: block; }
.doc-cell strong { max-width: 260px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 12.5px; }
.doc-cell small { margin-top: 3px; color: var(--muted); font-size: 9.5px; }
.kb-cell { color: var(--muted); font-size: 11px; }
.stage-cell { min-width: 104px; }
.mini-progress { width: 92px; height: 3px; margin-top: 6px; background: var(--mist-2); }
.mini-progress i { display: block; height: 100%; background: var(--teal); }
.structure-count { color: var(--ink-3); font-size: 10px; white-space: nowrap; }
.date-cell { color: var(--muted); font-size: 10px; white-space: nowrap; }
.row-actions { white-space: nowrap; }
.row-actions > svg { color: var(--muted); }
.row-delete { width: 28px; height: 28px; display: inline-grid; place-items: center; margin-right: 4px; background: transparent; color: var(--muted) !important; cursor: pointer; }
.row-delete:hover { color: var(--danger) !important; background: #fae5e1; }
.detail-panel { position: sticky; top: 88px; min-height: 520px; max-height: calc(100vh - 112px); display: flex; flex-direction: column; overflow: hidden; background: #fff; }
.detail-loading, .detail-empty { min-height: 430px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 10px; color: var(--muted); text-align: center; }
.detail-loading span, .detail-empty p { margin: 0; font-size: 11.5px; }
.detail-empty strong { color: var(--ink); font-size: 13px; }
.detail-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; padding: 16px 17px 13px; border-bottom: 1px solid var(--line); }
.detail-head h3 { margin: 5px 0 3px; font-size: 18px; line-height: 1.3; letter-spacing: -.025em; }
.detail-head p { margin: 0; color: var(--muted); font-size: 10.5px; }
.pipeline-card { margin: 13px 15px 0; padding: 12px; border: 1px solid var(--line-soft); background: var(--paper); }
.pipeline-title { display: flex; justify-content: space-between; font-size: 10.5px; font-weight: 650; }
.pipeline-title .mono { color: var(--teal-deep); }
.pipeline-steps { display: flex; justify-content: space-between; gap: 4px; margin-top: 12px; }
.pipeline-step { flex: 1; display: flex; flex-direction: column; align-items: center; gap: 5px; color: var(--muted-2); font-size: 8px; text-align: center; }
.pipeline-step i { width: 17px; height: 17px; display: grid; place-items: center; border: 1px solid var(--line); border-radius: 50%; background: #fff; }
.pipeline-step.done { color: var(--teal-deep); }
.pipeline-step.done i { border-color: var(--teal); background: var(--teal); color: #fff; }
.pipeline-step.active { color: var(--signal-dark); font-weight: 650; }
.pipeline-step.active i { border-color: var(--signal); }
.pipeline-bar { height: 3px; margin-top: 10px; background: var(--mist-2); }
.pipeline-bar i { display: block; height: 100%; background: var(--signal); transition: width 300ms ease; }
.pipeline-foot { display: flex; align-items: flex-end; justify-content: space-between; gap: 8px; margin-top: 9px; }
.pipeline-foot span { flex: 1; color: var(--muted); font-size: 9.5px; line-height: 1.45; }
.pipeline-foot .btn { flex: 0 0 auto; }
.detail-tabs { display: flex; gap: 0; margin-top: 12px; padding: 0 15px; border-bottom: 1px solid var(--line); }
.detail-tabs button { flex: 1; padding: 9px 3px 8px; border-bottom: 2px solid transparent; background: transparent; color: var(--muted); font-size: 10.5px; cursor: pointer; }
.detail-tabs button.active { border-bottom-color: var(--signal); color: var(--ink); font-weight: 680; }
.detail-tabs button span { margin-left: 2px; font-size: 9px; }
.detail-body { flex: 1; min-height: 0; overflow-y: auto; padding: 11px 15px 16px; background: var(--paper); }
.element-card, .chunk-card { margin-bottom: 8px; padding: 10px; border: 1px solid var(--line-soft); background: #fff; }
.element-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 7px; }
.element-top > .mono { color: var(--muted); font-size: 9px; }
.element-card strong { display: block; font-size: 11.5px; }
.element-card p, .chunk-card p { max-height: 96px; overflow: auto; margin: 5px 0 0; color: var(--ink-3); font-size: 10.5px; line-height: 1.55; }
.chunk-card p { margin-top: 0; }
.task-row { display: grid; grid-template-columns: auto 1fr auto; gap: 8px; align-items: start; padding: 9px 0; border-bottom: 1px solid var(--line-soft); }
.task-row strong, .task-row span { display: block; }
.task-row strong { font-size: 10.5px; }
.task-row div span { margin-top: 2px; color: var(--muted); font-size: 9.5px; }
.task-row small { color: var(--muted-2); font-size: 8.5px; white-space: nowrap; }
@media (max-width: 1200px) {
  .knowledge-layout { grid-template-columns: 1fr; }
  .detail-panel { position: static; max-height: none; }
  .detail-body { max-height: 430px; }
}
@media (max-width: 880px) {
  .ingest-panel { grid-template-columns: 1fr; gap: 20px; }
  .docs-head { align-items: flex-start; flex-direction: column; }
  .docs-search { width: 100%; }
  .docs-search input { width: 100%; }
}
@media (max-width: 560px) {
  .ingest-panel { padding: 18px; }
  .ingest-row, .upload-row { grid-template-columns: 1fr; }
  .ingest-btn { min-height: 44px; }
}
</style>
