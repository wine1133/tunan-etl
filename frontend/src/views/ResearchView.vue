<script setup>
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue'
import {
  ArrowLeft, ArrowRight, BookOpenCheck, Braces, Check, CheckCircle2,
  Clock3, Download, FileText, LoaderCircle, Microscope, Network,
  Play, Plus, RefreshCw, Search, ShieldCheck, Sparkles, X,
} from 'lucide-vue-next'
import MarkdownBlock from '../components/MarkdownBlock.vue'
import { api } from '../lib/api'
import { downloadText, formatDate } from '../lib/format'
import { isAdmin } from '../lib/auth'

const tasks = ref([])
const documents = ref([])
const selectedId = ref(null)
const detail = ref(null)
const view = ref('composer')
const loading = ref(true)
const detailLoading = ref(false)
const submitting = ref(false)
const error = ref('')
let pollTimer = null

const form = reactive({
  title: '',
  question: '',
  report_format: 'deep',
  document_ids: [],
})

const formats = [
  { value: 'deep', title: '专题研究报告', desc: '执行摘要、关键发现、证据分析、行动建议', mark: 'DEEP' },
  { value: 'comparison', title: '对比评估', desc: '同口径矩阵、优缺点、适用条件与结论', mark: 'COMPARE' },
  { value: 'decision', title: '决策简报', desc: '建议结论、关键风险、核验清单与边界', mark: 'DECIDE' },
]

const runningStatuses = ['排队中', '运行中']
const isRunning = computed(() => runningStatuses.includes(detail.value?.status))
const reportArtifact = computed(() => detail.value?.artifacts?.find((item) => item.kind === 'report'))
const evidenceArtifact = computed(() => detail.value?.artifacts?.find((item) => item.kind === 'evidence'))
const completedDocs = computed(() => documents.value.filter((doc) => doc.process_stage === '已完成'))

onMounted(async () => {
  await Promise.all([loadTasks(), loadDocuments()])
  if (tasks.value.length) await openTask(tasks.value[0].id)
  loading.value = false
})

onUnmounted(stopPolling)

async function loadTasks() {
  try {
    tasks.value = await api(`/api/research/tasks${isAdmin.value ? '?scope=all' : ''}`)
  } catch (err) { error.value = err.message }
}

async function loadDocuments() {
  try { documents.value = await api('/api/documents') } catch (err) { error.value = err.message }
}

async function openTask(id) {
  if (pollTimer) stopPolling()
  view.value = 'detail'
  selectedId.value = id
  detailLoading.value = true
  try {
    detail.value = await api(`/api/research/tasks/${id}`)
    if (runningStatuses.includes(detail.value.status)) startPolling(id)
  } catch (err) {
    error.value = err.message
    view.value = 'composer'
  } finally {
    detailLoading.value = false
  }
}

function startNew() {
  stopPolling()
  selectedId.value = null
  detail.value = null
  view.value = 'composer'
  error.value = ''
}

function startPolling(id) {
  stopPolling()
  pollTimer = setInterval(async () => {
    try {
      const next = await api(`/api/research/tasks/${id}`)
      if (selectedId.value === id) detail.value = next
      if (!runningStatuses.includes(next.status)) {
        stopPolling()
        loadTasks()
      }
    } catch {
      stopPolling()
    }
  }, 1600)
}

function stopPolling() {
  if (pollTimer) clearInterval(pollTimer)
  pollTimer = null
}

async function submitTask() {
  if (submitting.value) return
  error.value = ''
  if (form.title.trim().length < 2 || form.question.trim().length < 6) {
    error.value = '请填写研究标题和至少 6 个字的研究问题'
    return
  }
  submitting.value = true
  try {
    const created = await api('/api/research/tasks', {
      method: 'POST',
      body: {
        title: form.title.trim(),
        question: form.question.trim(),
        report_format: form.report_format,
        document_ids: form.document_ids.map(Number),
      },
    })
    await loadTasks()
    detail.value = {
      id: created.id,
      title: form.title.trim(),
      question: form.question.trim(),
      report_format: form.report_format,
      status: '排队中',
      progress: 0,
      skill_name: '正在选择 Skill',
      events: [],
      evidence: [],
      artifacts: [],
      report_md: '',
    }
    selectedId.value = created.id
    view.value = 'detail'
    startPolling(created.id)
    form.title = ''
    form.question = ''
    form.document_ids = []
  } catch (err) {
    error.value = err.message || '任务创建失败'
  } finally {
    submitting.value = false
  }
}

function toggleDocument(id) {
  const idx = form.document_ids.indexOf(id)
  if (idx >= 0) form.document_ids.splice(idx, 1)
  else form.document_ids.push(id)
}

function downloadArtifact(artifact, kind) {
  if (artifact) downloadText(artifact.name, artifact.content, kind === 'report' ? 'text/markdown;charset=utf-8' : 'application/json;charset=utf-8')
}

function statusClass(status) {
  if (status === '已完成') return 'tag-success'
  if (status === '失败' || status === '已中断') return 'tag-danger'
  return 'tag-warning'
}

function eventIcon(type) {
  if (type === 'completed' || type === 'validated') return CheckCircle2
  if (type === 'graph') return Network
  if (type === 'evidence' || type === 'tool') return BookOpenCheck
  return Clock3
}
</script>

<template>
  <div class="research-page">
    <div class="page-heading">
      <div><h1>专题研究</h1><p>由后台 Agent 持续执行：冻结资料范围与 Skill，自动取证、图谱补查、校验引用并交付报告。</p></div>
      <button type="button" class="btn btn-primary" @click="startNew"><Plus :size="16" /> 新建研究</button>
    </div>

    <div v-if="error" class="research-error"><X :size="15" /> {{ error }}<button type="button" @click="error = ''">关闭</button></div>

    <div class="research-layout">
      <aside class="task-rail panel">
        <div class="rail-head"><div><span class="eyebrow">RESEARCH RUNS</span><h2>研究记录 <span class="mono">{{ tasks.length }}</span></h2></div><button type="button" class="icon-button" aria-label="刷新" @click="loadTasks"><RefreshCw :size="14" /></button></div>
        <div v-if="loading" class="rail-loading"><LoaderCircle :size="18" class="spin" /> 正在读取研究任务…</div>
        <div v-else-if="!tasks.length" class="rail-empty"><Microscope :size="25" /><strong>还没有研究任务</strong><p>点击右上角“新建研究”，提交一个需要跨文档取证的问题。</p></div>
        <div v-else class="task-list">
          <button v-for="task in tasks" :key="task.id" type="button" class="task-item" :class="{ active: selectedId === task.id && view === 'detail' }" @click="openTask(task.id)">
            <div class="task-item-top"><span class="tag" :class="statusClass(task.status)">{{ task.status }}</span><span class="mono">{{ task.progress }}%</span></div>
            <strong>{{ task.title }}</strong>
            <p>{{ task.question }}</p>
            <div class="task-item-foot"><span>{{ task.skill_name || '待选择 Skill' }}</span><span>{{ formatDate(task.created_at, false) }}</span></div>
          </button>
        </div>
      </aside>

      <section class="research-main">
        <template v-if="detailLoading">
          <div class="research-loading panel"><div class="loading-line"></div><p><LoaderCircle :size="17" class="spin" /> 正在打开研究档案…</p></div>
        </template>

        <template v-else-if="view === 'composer'">
          <div class="composer-panel panel-cut">
            <div class="composer-head">
              <div><span class="eyebrow">NEW RESEARCH</span><h2>给 Agent 一个值得研究的问题</h2><p>它会在你选定的资料里持续取证，不会访问任意网络、命令或 SQL。</p></div>
              <div class="composer-id"><Microscope :size="27" :stroke-width="1.4" /><span>Deep Agents<br />Harness</span></div>
            </div>

            <form class="research-form" @submit.prevent="submitTask">
              <div class="field"><label for="research-title">研究标题</label><input id="research-title" v-model="form.title" class="input" type="text" maxlength="80" placeholder="例如：离心泵与螺杆空压机预防性维护对比" /></div>
              <div class="field"><label for="research-question">研究问题与交付目标</label><textarea id="research-question" v-model="form.question" class="textarea" rows="4" maxlength="2000" placeholder="说明要比较什么、关心哪些参数/风险/动作，以及希望得到什么决策建议。"></textarea></div>

              <div class="field"><span class="field-label">报告格式</span><div class="format-grid">
                <button v-for="item in formats" :key="item.value" type="button" class="format-option" :class="{ active: form.report_format === item.value }" @click="form.report_format = item.value"><span class="mono">{{ item.mark }}</span><strong>{{ item.title }}</strong><small>{{ item.desc }}</small></button>
              </div></div>

              <div class="field">
                <div class="doc-select-head"><span class="field-label">资料范围（不选则使用全部已完成资料）</span><span class="mono">{{ form.document_ids.length }} 已选</span></div>
                <div class="doc-checklist">
                  <button v-for="doc in completedDocs" :key="doc.id" type="button" class="doc-check" :class="{ checked: form.document_ids.includes(doc.id) }" @click="toggleDocument(doc.id)"><i><Check v-if="form.document_ids.includes(doc.id)" :size="11" /></i><div><strong>{{ doc.name }}</strong><span>{{ doc.kb_name }} · {{ doc.pages }} 页 · {{ doc.chunk_count }} 片段</span></div></button>
                </div>
              </div>

              <div class="form-foot"><span><ShieldCheck :size="14" /> 自动校验 `[E编号]` 引用，报告与证据 JSON 一并保存</span><button type="submit" class="btn btn-primary btn-lg" :disabled="submitting"><LoaderCircle v-if="submitting" :size="18" class="spin" /><Sparkles v-else :size="17" /> {{ submitting ? '正在创建任务…' : '启动研究 Agent' }}</button></div>
            </form>
          </div>
        </template>

        <template v-else-if="detail">
          <div class="dossier-head panel">
            <div class="dossier-title">
              <button type="button" class="back-button" @click="view = 'composer'"><ArrowLeft :size="15" /> 新建</button>
              <div><span class="eyebrow">RESEARCH DOSSIER / #{{ detail.id }}</span><h2>{{ detail.title }}</h2><p>{{ detail.question }}</p></div>
            </div>
            <div class="dossier-status">
              <span class="tag" :class="statusClass(detail.status)">{{ detail.status }}</span>
              <span class="skill-chip"><Sparkles :size="13" /> {{ detail.skill_name || '待选择 Skill' }}</span>
              <span class="mono dossier-date">{{ formatDate(detail.created_at) }}</span>
            </div>
            <div class="dossier-progress"><div><span><LoaderCircle v-if="isRunning" :size="14" class="spin" /> {{ isRunning ? 'Agent 正在持续执行' : detail.status }}</span><strong class="mono">{{ detail.progress }}%</strong></div><div class="progress-track"><i :style="{ width: `${detail.progress}%` }"></i></div></div>
          </div>

          <div class="dossier-grid">
            <section class="report-panel panel">
              <div class="report-head"><div><span class="eyebrow">DELIVERABLE REPORT</span><h3>研究报告</h3></div><div class="report-actions"><button v-if="reportArtifact" type="button" class="btn btn-outline btn-sm" @click="downloadArtifact(reportArtifact, 'report')"><Download :size="14" /> Markdown</button><button v-if="evidenceArtifact" type="button" class="btn btn-outline btn-sm" @click="downloadArtifact(evidenceArtifact, 'evidence')"><Braces :size="14" /> evidence.json</button></div></div>
              <div v-if="detail.report_md" class="report-content"><MarkdownBlock :content="detail.report_md" /></div>
              <div v-else class="report-waiting">
                <div class="waiting-orbit"><LoaderCircle v-if="isRunning" :size="25" class="spin" /><FileText v-else :size="25" /></div>
                <strong>{{ isRunning ? '报告仍在生成' : '暂未生成报告' }}</strong>
                <p>{{ isRunning ? 'Agent 正在检索证据、展开图谱并核验引用。你可以离开页面，任务会在后台继续。' : '请查看右侧执行事件，或重新发起一个研究任务。' }}</p>
                <div v-if="isRunning" class="waiting-steps"><span class="done">范围已冻结</span><span :class="{ done: detail.progress >= 48 }">证据检索</span><span :class="{ done: detail.progress >= 78 }">图谱补查</span><span :class="{ done: detail.progress >= 100 }">报告交付</span></div>
              </div>
            </section>

            <aside class="trace-panel">
              <div class="trace-card panel">
                <div class="trace-head"><div><span class="eyebrow">EXECUTION TRACE</span><h3>执行事件</h3></div><span class="mono">{{ detail.events.length }}</span></div>
                <div class="event-list">
                  <div v-for="event in detail.events" :key="event.id" class="event-row" :class="event.event_type">
                    <span class="event-icon"><component :is="eventIcon(event.event_type)" :size="14" /></span>
                    <div><strong>{{ event.title }}</strong><p>{{ event.detail }}</p><small class="mono">{{ formatDate(event.created_at) }}</small></div>
                  </div>
                  <div v-if="!detail.events.length" class="event-empty">等待 Agent 写入执行事件…</div>
                </div>
              </div>

              <div class="trace-card panel">
                <div class="trace-head"><div><span class="eyebrow">EVIDENCE LEDGER</span><h3>证据台账</h3></div><span class="mono">{{ detail.evidence.length }} E</span></div>
                <div v-if="detail.evidence.length" class="evidence-list">
                  <article v-for="item in detail.evidence" :key="item.id" class="evidence-item"><div class="evidence-top"><span class="mono">{{ item.code }}</span><small>P{{ item.page_no }} · {{ item.title }}</small></div><p>{{ item.quote }}</p></article>
                </div>
                <div v-else class="event-empty">证据召回后会在这里生成稳定的 E 编号。</div>
              </div>
            </aside>
          </div>
        </template>
      </section>
    </div>
  </div>
</template>

<style scoped>
.research-page { max-width: 1480px; margin: 0 auto; }
.research-error { display: flex; align-items: center; gap: 8px; margin-bottom: 13px; padding: 10px 12px; border: 1px solid #e8b3aa; background: #fae8e4; color: #a63120; font-size: 12px; }
.research-error button { margin-left: auto; background: transparent; cursor: pointer; font-size: 11px; }
.research-layout { display: grid; grid-template-columns: 270px minmax(0, 1fr); gap: 18px; align-items: start; }
.task-rail { position: sticky; top: 88px; max-height: calc(100vh - 112px); display: flex; flex-direction: column; overflow: hidden; background: #fff; }
.rail-head { display: flex; align-items: flex-start; justify-content: space-between; padding: 15px 15px 12px; border-bottom: 1px solid var(--line); }
.rail-head h2 { margin: 4px 0 0; font-size: 18px; }
.rail-head h2 span { color: var(--muted); font-size: 12px; font-weight: 500; }
.rail-loading, .rail-empty { min-height: 240px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 8px; padding: 24px; color: var(--muted); text-align: center; font-size: 11.5px; }
.rail-empty strong { color: var(--ink); font-size: 12.5px; }
.rail-empty p { margin: 0; line-height: 1.55; }
.task-list { flex: 1; overflow-y: auto; padding: 8px; }
.task-item { width: 100%; display: block; margin-bottom: 5px; padding: 10px; border: 1px solid transparent; background: transparent; text-align: left; cursor: pointer; transition: background 130ms ease, border-color 130ms ease; }
.task-item:hover { background: var(--mist); }
.task-item.active { border-color: #afc8ca; background: #edf5f4; box-shadow: inset 3px 0 var(--signal); }
.task-item-top, .task-item-foot { display: flex; align-items: center; justify-content: space-between; gap: 7px; }
.task-item-top .mono { color: var(--muted); font-size: 9.5px; }
.task-item > strong { display: -webkit-box; margin-top: 7px; overflow: hidden; -webkit-line-clamp: 2; -webkit-box-orient: vertical; font-size: 11.5px; line-height: 1.4; }
.task-item > p { display: -webkit-box; margin: 5px 0 8px; overflow: hidden; -webkit-line-clamp: 2; -webkit-box-orient: vertical; color: var(--muted); font-size: 9.5px; line-height: 1.45; }
.task-item-foot { padding-top: 7px; border-top: 1px solid var(--line-soft); color: var(--muted-2); font-size: 8.5px; }
.research-main { min-width: 0; }
.research-loading { min-height: 500px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 12px; background: #fff; }
.research-loading .loading-line { width: 200px; }
.research-loading p { margin: 0; display: flex; align-items: center; gap: 7px; color: var(--muted); font-size: 12px; }
.composer-panel { padding: 28px 30px; border: 1px solid var(--line); background: #edf3f2; box-shadow: var(--shadow-md); }
.composer-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 20px; padding-bottom: 21px; border-bottom: 1px solid var(--line); }
.composer-head h2 { margin: 8px 0 6px; font-family: var(--font-display); font-size: clamp(29px, 3.2vw, 42px); letter-spacing: -.04em; }
.composer-head p { margin: 0; color: var(--muted); font-size: 12.5px; }
.composer-id { display: flex; align-items: center; gap: 9px; color: var(--teal-deep); font-family: var(--font-display); font-size: 10px; line-height: 1.45; letter-spacing: .04em; }
.research-form { display: grid; gap: 18px; margin-top: 22px; }
.format-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
.format-option { display: flex; flex-direction: column; align-items: flex-start; min-height: 116px; padding: 12px; border: 1px solid var(--line); background: rgba(255, 255, 255, .66); text-align: left; cursor: pointer; transition: border-color 140ms ease, background 140ms ease; }
.format-option:hover { background: #fff; }
.format-option.active { border-color: var(--teal); background: #fff; box-shadow: inset 0 -3px var(--teal); }
.format-option > span { font-size: 8.5px; letter-spacing: .09em; color: var(--signal-dark); }
.format-option strong { margin-top: 8px; font-size: 12px; }
.format-option small { margin-top: 5px; color: var(--muted); font-size: 9.5px; line-height: 1.45; }
.doc-select-head { display: flex; justify-content: space-between; align-items: center; }
.doc-select-head .mono { color: var(--teal-deep); font-size: 10px; }
.doc-checklist { display: grid; grid-template-columns: 1fr 1fr; gap: 1px; border: 1px solid var(--line); background: var(--line); }
.doc-check { display: flex; align-items: center; gap: 9px; padding: 9px 10px; border: 0; background: #fff; text-align: left; cursor: pointer; }
.doc-check:hover { background: var(--mist); }
.doc-check i { width: 17px; height: 17px; flex: 0 0 auto; display: grid; place-items: center; border: 1px solid var(--line); background: #fff; font-style: normal; }
.doc-check.checked i { border-color: var(--teal); background: var(--teal); color: #fff; }
.doc-check strong, .doc-check span { display: block; }
.doc-check strong { font-size: 10.5px; line-height: 1.35; }
.doc-check span { margin-top: 2px; color: var(--muted); font-size: 8.5px; }
.form-foot { display: flex; align-items: center; justify-content: space-between; gap: 18px; padding-top: 7px; }
.form-foot > span { display: flex; align-items: center; gap: 6px; color: var(--muted); font-size: 10px; }
.dossier-head { padding: 18px 19px 14px; background: #fff; }
.dossier-title { display: flex; align-items: flex-start; gap: 14px; }
.back-button { flex: 0 0 auto; display: inline-flex; align-items: center; gap: 4px; margin-top: 2px; padding: 5px 7px; border: 1px solid var(--line); background: var(--paper); font-size: 10px; cursor: pointer; }
.dossier-title h2 { margin: 5px 0 4px; font-family: var(--font-display); font-size: clamp(23px, 2.6vw, 34px); line-height: 1.2; letter-spacing: -.035em; }
.dossier-title p { max-width: 780px; margin: 0; color: var(--muted); font-size: 11.5px; line-height: 1.55; }
.dossier-status { display: flex; flex-wrap: wrap; align-items: center; gap: 7px; margin-top: 12px; }
.skill-chip { display: inline-flex; align-items: center; gap: 4px; padding: 3px 7px; border: 1px solid #cbcddd; background: #f3f0fb; color: #66538d; font-size: 10px; }
.dossier-date { margin-left: auto; color: var(--muted); font-size: 9.5px; }
.dossier-progress { margin-top: 13px; }
.dossier-progress > div:first-child { display: flex; justify-content: space-between; align-items: center; margin-bottom: 5px; }
.dossier-progress span { display: inline-flex; align-items: center; gap: 6px; color: var(--ink-3); font-size: 10.5px; }
.dossier-progress strong { color: var(--teal-deep); font-size: 11px; }
.progress-track { height: 5px; background: var(--mist-2); }
.progress-track i { display: block; height: 100%; background: var(--signal); transition: width 400ms ease; }
.dossier-grid { display: grid; grid-template-columns: minmax(0, 1fr) 330px; gap: 18px; align-items: start; margin-top: 18px; }
.report-panel { min-width: 0; min-height: 560px; background: #fff; }
.report-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; padding: 15px 18px; border-bottom: 1px solid var(--line); }
.report-head h3 { margin: 4px 0 0; font-size: 18px; }
.report-actions { display: flex; flex-wrap: wrap; gap: 6px; }
.report-content { padding: 22px clamp(18px, 4vw, 42px) 36px; }
.report-waiting { min-height: 430px; display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 32px; text-align: center; }
.waiting-orbit { width: 58px; height: 58px; display: grid; place-items: center; margin-bottom: 15px; border: 1px dashed #9cb7b9; background: var(--mist); color: var(--teal-deep); }
.report-waiting strong { font-size: 13px; }
.report-waiting p { max-width: 460px; margin: 7px 0 19px; color: var(--muted); font-size: 11.5px; line-height: 1.65; }
.waiting-steps { display: flex; flex-wrap: wrap; justify-content: center; gap: 6px; }
.waiting-steps span { padding: 4px 7px; border: 1px solid var(--line); background: var(--paper); color: var(--muted); font-size: 9px; }
.waiting-steps span.done { border-color: #add2c5; background: #e7f3ef; color: #14634f; }
.trace-panel { display: grid; gap: 12px; }
.trace-card { min-width: 0; background: #fff; }
.trace-head { display: flex; align-items: flex-start; justify-content: space-between; padding: 12px 13px 9px; border-bottom: 1px solid var(--line); }
.trace-head h3 { margin: 3px 0 0; font-size: 15px; }
.trace-head > .mono { color: var(--muted); font-size: 10px; }
.event-list { max-height: 360px; overflow: auto; padding: 9px 12px; }
.event-row { display: grid; grid-template-columns: 24px 1fr; gap: 7px; padding: 8px 0; border-bottom: 1px solid var(--line-soft); }
.event-row:last-child { border-bottom: 0; }
.event-icon { width: 23px; height: 23px; display: grid; place-items: center; border: 1px solid var(--line); background: var(--paper); color: var(--teal-deep); }
.event-row.completed .event-icon, .event-row.validated .event-icon { border-color: #add2c5; background: #e7f3ef; color: #14634f; }
.event-row.error .event-icon { border-color: #e8b3aa; background: #fae8e4; color: var(--danger); }
.event-row strong { display: block; font-size: 10.5px; }
.event-row p { margin: 3px 0; color: var(--muted); font-size: 9px; line-height: 1.45; }
.event-row small { color: var(--muted-2); font-size: 8px; }
.event-empty { padding: 24px 14px; color: var(--muted); font-size: 10.5px; text-align: center; }
.evidence-list { max-height: 400px; overflow: auto; padding: 8px 10px; }
.evidence-item { margin-bottom: 7px; padding: 8px 9px; border: 1px solid var(--line-soft); background: var(--paper); }
.evidence-top { display: flex; align-items: center; gap: 7px; }
.evidence-top .mono { padding: 2px 5px; background: var(--signal-soft); color: var(--signal-dark); border: 1px solid #e7b7a7; font-size: 8.5px; }
.evidence-top small { color: var(--muted); font-size: 8.5px; }
.evidence-item p { max-height: 75px; overflow: auto; margin: 6px 0 0; color: var(--ink-3); font-size: 9.5px; line-height: 1.5; }
@media (max-width: 1180px) {
  .research-layout { grid-template-columns: 1fr; }
  .task-rail { position: static; max-height: none; }
  .task-list { display: flex; gap: 7px; overflow-x: auto; padding: 8px; }
  .task-item { min-width: 235px; margin-bottom: 0; }
}
@media (max-width: 900px) {
  .dossier-grid { grid-template-columns: 1fr; }
  .trace-panel { grid-template-columns: 1fr 1fr; }
  .event-list, .evidence-list { max-height: 300px; }
}
@media (max-width: 720px) {
  .composer-panel { padding: 20px 17px; }
  .composer-head { flex-direction: column; }
  .format-grid, .doc-checklist { grid-template-columns: 1fr; }
  .form-foot { align-items: flex-start; flex-direction: column; }
  .dossier-title { flex-direction: column; }
  .trace-panel { grid-template-columns: 1fr; }
  .report-head { flex-direction: column; }
}
</style>
