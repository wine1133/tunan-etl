<script setup>
import { computed, onMounted, ref } from 'vue'
import {
  ArrowDown, ArrowRight, ArrowUpRight, BookOpenText, Braces, Check,
  ChevronRight, CircleDot, Gauge, Image, Layers3, LoaderCircle, Microscope,
  MessageSquareText, Network, ScanSearch, Sparkles, X,
} from 'lucide-vue-next'
import SiteHeader from '../components/SiteHeader.vue'
import BrandMark from '../components/BrandMark.vue'
import EvidenceGraph from '../components/EvidenceGraph.vue'
import MarkdownBlock from '../components/MarkdownBlock.vue'
import { api, STATIC_MODE } from '../lib/api'
import { formatNumber } from '../lib/format'
import { isLoggedIn } from '../lib/auth'

const overview = ref(null)
const selectedNode = ref(null)
const question = ref('离心泵轴承温度超过多少需要停机？')
const asking = ref(false)
const demoError = ref('')
const demoResult = ref(null)
const evidenceStage = ref(1)

const stats = computed(() => overview.value?.stats || { documents: 0, chunks: 0, entities: 0, relations: 0 })
const graph = computed(() => overview.value?.graph || { nodes: [], links: [], stats: {} })
const highlightNames = ['轴承温度', '离心泵', '停机']
const boardQuery = computed(() => (demoResult.value ? question.value : '轴承温度超过多少要停机？'))

const selectedEvidence = computed(() => {
  if (!selectedNode.value) return ''
  const link = graph.value.links.find((item) => item.source === selectedNode.value.id || item.target === selectedNode.value.id)
  return link?.evidence || selectedNode.value.description || '从图谱中选择任一实体，查看它的关系与证据。'
})

const evidenceSteps = [
  { n: 1, label: '原句', hint: '答案回到可核验的原文', title: '先给结论，再把原句放在旁边', body: '系统不会只给一段“看起来像答案”的文字。每一条关键结论后面都会附上 E 编号，点击即可回到原句、文档与页码。' },
  { n: 2, label: '页面与版本', hint: '定位到文档、页码、元素', title: '来源不是“某个知识库”，而是具体的一页', body: '解析阶段把资料拆成文本、表格和图片元素，再切成知识片段。引用会保留文档名、页码、元素标题和原始片段，避免版本混淆。' },
  { n: 3, label: '图谱关系', hint: '沿实体关系补查线索', title: '答案之外，还能继续问“它和谁有关”', body: '关系来自手册原句并带证据。图谱只负责提供检索线索，任何关系判断仍要回到原文核验，防止把推断包装成事实。' },
  { n: 4, label: '研究交付', hint: '报告与证据 JSON 一并保存', title: '从一次问答，升级为一份可审计的研究', body: '专题研究由后台 Agent 持续执行，保存计划、事件、证据编号与报告草稿。交付前校验引用，报告与证据 JSON 可以一起下载。' },
]


const capabilities = [
  { key: 'ingest', icon: Layers3, title: '资料入库', text: '上传 PDF、DOCX、Markdown 或 TXT，自动拆成页面元素与知识片段。', meta: '解析 → 描述 → 切分 → 向量化 → 抽取', class: 'cap-dark' },
  { key: 'graph', icon: Network, title: '知识图谱', text: '实体与关系均保留来源句子，NetworkX 执行邻居、最短路和主题社区查询。', meta: '实体 · 关系 · 证据 · 快照' },
  { key: 'ask', icon: MessageSquareText, title: '多轮流式问答', text: '关键词、哈希向量与图关系共同召回证据，流式返回结论与引用。', meta: 'SSE 流式输出' },
  { key: 'image', icon: Image, title: '以图搜图', text: '上传现场照片并补充图片线索，快速定位手册中的结构、故障与处置段落。', meta: '图片线索 + 混合检索' },
  { key: 'research', icon: Microscope, title: '专题研究 Agent', text: '冻结资料范围与 Skill，自动规划、取证、图谱补查、校验引用并产出 Markdown 报告与证据 JSON。', meta: 'Deep Agents Harness', class: 'cap-wide cap-warm' },
  { key: 'observe', icon: Gauge, title: '运行观测', text: '查看每次问答与研究调用了哪些工具、耗时多少、命中了哪些证据。', meta: 'Run · Step · Tool Log' },
]

onMounted(async () => {
  try {
    overview.value = await api('/api/overview')
    selectedNode.value = graph.value.nodes.find((node) => node.name.includes('轴承温度')) || [...graph.value.nodes].sort((a, b) => b.degree - a.degree)[0] || null
  } catch (error) {
    demoError.value = '数据服务暂时不可用，请稍后刷新。'
  }
})

function handleGraphSelect(node) { selectedNode.value = node }
function closeAnswer() { demoResult.value = null }
function scrollToId(id) { document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' }) }

async function askDemo() {
  const value = question.value.trim()
  if (value.length < 2 || asking.value) return
  asking.value = true
  demoError.value = ''
  demoResult.value = null
  try {
    demoResult.value = await api('/api/demo/ask', { method: 'POST', body: { question: value } })
  } catch (error) {
    demoError.value = error.message || '试问失败，请稍后再试'
  } finally {
    asking.value = false
  }
}
</script>
<template>
  <div class="landing">
    <SiteHeader />
    <main>
      <section class="hero">
        <div class="hero-grid container">
          <div class="hero-copy">
            <div class="eyebrow intro-item">设备手册 · 关系检索 · 证据研究</div>
            <h1 class="intro-item hero-title">让每一台设备，<br />都有一条<span class="title-frame">可追问的证据链。</span></h1>
            <p class="hero-lead intro-item">把手册、表格与图片拆成可检索的知识片段，沿实体关系补全线索，再把答案、原文引用和专题报告一起交给你。</p>
            <div class="hero-ctas intro-item">
              <RouterLink :to="isLoggedIn ? '/front/home' : '/login'" class="btn btn-primary btn-lg">{{ isLoggedIn ? '进入研究台' : '登录进入研究台' }}<ArrowUpRight :size="18" /></RouterLink>
              <button type="button" class="btn btn-outline btn-lg" @click="scrollToId('evidence-chain')">查看证据链如何工作<ArrowDown :size="17" /></button>
            </div>
            <form class="hero-demo intro-item" @submit.prevent="askDemo">
              <div class="demo-input-wrap"><ScanSearch :size="18" /><input v-model="question" type="text" maxlength="120" aria-label="输入设备问题" placeholder="直接问一个设备手册里的问题…" /></div>
              <button type="submit" class="demo-submit" :disabled="asking"><LoaderCircle v-if="asking" :size="17" class="spin" /><Sparkles v-else :size="16" />{{ asking ? '核查证据中' : '现场试问' }}</button>
              <p class="demo-note">{{ STATIC_MODE ? 'GitHub Pages 静态演示：在浏览器内检索内置资料，不保存对话。' : '游客可体验真实检索，不保存对话记录。' }}</p>
            </form>
            <div class="hero-proof intro-item">
              <div><strong class="mono">{{ formatNumber(stats.documents) }}</strong><span>本设备资料</span></div>
              <div><strong class="mono">{{ formatNumber(stats.chunks) }}</strong><span>知识片段</span></div>
              <div><strong class="mono">{{ formatNumber(stats.entities) }}</strong><span>图谱实体</span></div>
              <div><strong class="mono">{{ formatNumber(stats.relations) }}</strong><span>关系线索</span></div>
            </div>
          </div>
          <div class="hero-visual intro-board">
            <div class="board-shell panel-cut">
              <div class="board-meta"><span class="board-index">LIVE MAP / 01</span><span class="board-status"><i></i> {{ overview?.llm?.enabled ? 'DeepSeek 已连接' : (overview?.llm?.mode || '本地证据增强') }}</span></div>
              <div class="board-question"><span class="question-label">当前问题</span><strong>{{ boardQuery }}</strong><span class="question-match"><CircleDot :size="13" /> 已匹配 3 个实体</span></div>
              <div class="board-graph"><EvidenceGraph :nodes="graph.nodes" :links="graph.links" :highlight-names="highlightNames" @select="handleGraphSelect" /></div>
              <div v-if="selectedNode" class="selected-entity-card">
                <div class="entity-topline"><span>{{ selectedNode.category }}</span><span class="mono">{{ selectedNode.degree }} 条关系</span></div>
                <strong>{{ selectedNode.name }}</strong><p>{{ selectedNode.description }}</p>
                <div class="entity-evidence"><span>证据摘录</span>{{ selectedEvidence }}</div>
              </div>
              <div v-if="demoResult || demoError || asking" class="answer-sheet">
                <div class="answer-head"><div><span class="answer-kicker">EVIDENCE-GROUNDED ANSWER</span><strong>{{ question }}</strong></div><button type="button" class="answer-close" aria-label="关闭答案" @click="closeAnswer"><X :size="17" /></button></div>
                <div v-if="asking" class="answer-loading"><div class="loading-line"></div><p>正在召回片段、展开图谱关系并核验引用…</p></div>
                <div v-else-if="demoError" class="answer-error">{{ demoError }}</div>
                <template v-else-if="demoResult">
                  <MarkdownBlock :content="demoResult.answer" class="answer-markdown" />
                  <div class="answer-refs">
                    <button v-for="ref in demoResult.references" :key="ref.code" type="button" class="ref-chip" :title="ref.content"><span>[{{ ref.code }}]</span>{{ ref.document_name }} · P{{ ref.page_no }}</button>
                    <span class="answer-source">{{ demoResult.source === 'deepseek' ? '在线模型生成' : '本地证据增强' }}</span>
                  </div>
                </template>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section class="flow-rail">
        <div class="container flow-grid">
          <div class="flow-intro"><span class="eyebrow">从资料到答案的三段路</span><p>不是把 PDF 丢进聊天框，而是把“来源”做成系统的一部分。</p></div>
          <div class="flow-step"><span class="flow-no mono">01</span><div><strong>入库</strong><span>手册拆成文本、表格与图片元素</span></div></div>
          <div class="flow-step"><span class="flow-no mono">02</span><div><strong>连接</strong><span>实体与关系回到原句并生成图谱</span></div></div>
          <div class="flow-step"><span class="flow-no mono">03</span><div><strong>追问</strong><span>问答、搜图与专题研究共享同一证据底座</span></div></div>
        </div>
      </section>

      <section id="evidence-chain" class="evidence-section">
        <div class="container evidence-layout">
          <div class="evidence-copy">
            <span class="eyebrow">答案背后的四层证据</span>
            <h2>不止回答“是什么”，<br />还告诉你“凭什么”。</h2>
            <p class="section-lead">每条结论都沿着原句、页面、图谱关系和研究交付四层证据展开。你可以从任意一层继续追问，直到找到能拍板的依据。</p>
            <div class="stage-tabs" role="tablist" aria-label="证据层级">
              <button v-for="step in evidenceSteps" :key="step.n" type="button" class="stage-tab" :class="{ active: evidenceStage === step.n }" role="tab" :aria-selected="evidenceStage === step.n" @click="evidenceStage = step.n">
                <span class="stage-no mono">{{ String(step.n).padStart(2, '0') }}</span>
                <span class="stage-text"><strong>{{ step.label }}</strong><small>{{ step.hint }}</small></span>
                <ChevronRight :size="16" />
              </button>
            </div>
          </div>
          <div class="evidence-stage panel-cut">
            <div class="stage-head"><span class="mono">LAYER {{ String(evidenceStage).padStart(2, '0') }} / 04</span><span>{{ evidenceSteps[evidenceStage - 1].label }}</span></div>
            <div v-if="evidenceStage === 1" class="stage-content quote-scene">
              <span class="scene-label">原文片段 · E2</span>
              <blockquote>轴承温度不超过 <mark>75℃</mark>。超过 75℃时停机检查轴承润滑与对中。</blockquote>
              <div class="quote-source"><BookOpenText :size="17" /><div><strong>离心泵检修与故障诊断手册</strong><span>第 2 页 · 运行参数阈值 · 表格元素</span></div></div>
              <p class="scene-note">判定阈值不仅被“找到”，还被保留在原始表格语境中。</p>
            </div>
            <div v-else-if="evidenceStage === 2" class="stage-content doc-scene">
              <div class="doc-sheet">
                <div class="doc-sheet-meta"><span>设备运维知识库</span><span class="mono">PAGE 02</span></div>
                <h4>离心泵运行参数阈值</h4>
                <div class="doc-table">
                  <div class="doc-row doc-row-head"><span>点检项目</span><span>正常范围</span><span>异常处置</span></div>
                  <div class="doc-row"><span>轴承温度</span><span class="highlight-cell">不超过 75℃</span><span>超过时停机检查</span></div>
                  <div class="doc-row"><span>振动速度</span><span>不超过 4.5 mm/s</span><span>检查联轴器与轴承</span></div>
                  <div class="doc-row"><span>出口压力</span><span>90%—110%</span><span>检查入口与气蚀</span></div>
                </div>
              </div>
              <div class="doc-stamp">可定位到页码与元素</div>
            </div>
            <div v-else-if="evidenceStage === 3" class="stage-content graph-scene">
              <div class="scene-label">图谱路径 · 2 跳</div>
              <div class="path-line">
                <div class="path-node node-signal"><span>设备</span><strong>离心泵</strong></div>
                <div class="path-edge"><span>包括</span><i></i></div>
                <div class="path-node"><span>参数</span><strong>轴承温度</strong></div>
                <div class="path-edge"><span>判定阈值</span><i></i></div>
                <div class="path-node node-teal"><span>动作</span><strong>停机</strong></div>
              </div>
              <div class="path-evidence"><Check :size="17" /><p>关系只作为补查线索。点击任一条线，仍会回到组成该关系的原句。</p></div>
            </div>
            <div v-else class="stage-content report-scene">
              <div class="report-paper">
                <span class="report-kicker">RESEARCH DELIVERABLE</span>
                <h4>离心泵与螺杆空压机预防性维护对比</h4>
                <div class="report-grid">
                  <div><span>关键发现</span><p>两类设备共同的风险根因集中在润滑、冷却与密封状态。</p></div>
                  <div><span>可回查引用</span><p><b>[E1]</b> 离心泵轴承温度阈值<br /><b>[E2]</b> 空压机排气温度阈值</p></div>
                </div>
                <div class="report-files"><span><Braces :size="14" /> research-report.md</span><span><Braces :size="14" /> evidence.json</span></div>
              </div>
            </div>
            <div class="stage-footer"><div><strong>{{ evidenceSteps[evidenceStage - 1].title }}</strong><p>{{ evidenceSteps[evidenceStage - 1].body }}</p></div><div class="layer-dots" aria-hidden="true"><i v-for="n in 4" :key="n" :class="{ active: n === evidenceStage }"></i></div></div>
          </div>
        </div>
      </section>

      <section id="capabilities" class="capabilities-section">
        <div class="container">
          <div class="section-heading-row">
            <div><span class="eyebrow">不是单一聊天框，是一套研究工作面</span><h2>从资料进来，到证据出去。</h2></div>
            <p>每个模块都围绕同一件事：让设备知识可检索、可追溯、可继续研究。</p>
          </div>
          <div class="capability-grid">
            <article v-for="item in capabilities" :key="item.key" class="capability" :class="item.class">
              <div class="capability-top"><span class="capability-icon"><component :is="item.icon" :size="21" :stroke-width="1.7" /></span><span class="capability-mark mono">{{ item.key.toUpperCase() }}</span></div>
              <div><h3>{{ item.title }}</h3><p>{{ item.text }}</p></div>
              <div class="capability-foot"><span>{{ item.meta }}</span><RouterLink :to="isLoggedIn ? '/front/home' : '/login'" aria-label="进入功能"><ArrowUpRight :size="17" /></RouterLink></div>
            </article>
          </div>
        </div>
      </section>

      <section id="harness" class="harness-section">
        <div class="harness-grid container">
          <div class="harness-copy">
            <span class="eyebrow light">Deep Agents Harness</span>
            <h2>研究不是一次长回答，<br />而是一段可审计的执行。</h2>
            <p>专题研究由后台 Agent 持续执行。资料范围、Skill、计划、工具调用、证据编号和报告版本都会被保存；即使关闭页面，任务仍会继续。</p>
            <div class="harness-points"><span><Check :size="14" /> 冻结所选资料与 Skill</span><span><Check :size="14" /> 工具调用全程留痕</span><span><Check :size="14" /> 引用缺失则不显示为已完成</span></div>
            <RouterLink :to="isLoggedIn ? '/front/research' : '/login'" class="harness-link">查看专题研究流程<ArrowUpRight :size="17" /></RouterLink>
          </div>
          <div class="run-board panel-cut">
            <div class="run-board-head"><span class="mono">AGENT RUN / LIVE TRACE</span><span class="run-status"><i></i> 示例执行</span></div>
            <div class="run-prompt"><span>研究目标</span><p>对比离心泵和螺杆空压机的高频故障、关键点检参数与预防性维护措施。</p></div>
            <div class="run-timeline">
              <div class="run-event done"><span class="event-dot"></span><div><strong>冻结范围与 Skill</strong><p>证据链核验 · 5 本资料 · 多维对比评估</p></div><span class="mono">00:01</span></div>
              <div class="run-event done"><span class="event-dot"></span><div><strong>混合检索召回证据</strong><p>关键词 + 哈希向量 + 实体匹配 → 8 条证据</p></div><span class="mono">00:04</span></div>
              <div class="run-event done"><span class="event-dot"></span><div><strong>沿图谱展开关系</strong><p>命中「温度—过热—停机」等 6 条关系线索</p></div><span class="mono">00:08</span></div>
              <div class="run-event active"><span class="event-dot"></span><div><strong>校验引用并交付报告</strong><p>每条结论回查 E 编号，保存 Markdown 与证据 JSON</p></div><span class="mono">处理中</span></div>
            </div>
            <div class="run-board-foot"><span>报告草稿</span><span>证据 8</span><span>无效引用 0</span></div>
          </div>
        </div>
      </section>

      <section class="closing-section">
        <div class="container closing-inner">
          <div><span class="eyebrow">开始用设备资料提问</span><h2>把下一份手册，变成下一条证据链。</h2><p>演示账号已内置示例资料、图谱与一份可查看的研究报告。</p></div>
          <div class="closing-actions">
            <RouterLink :to="isLoggedIn ? '/front/home' : '/login'" class="btn btn-primary btn-lg">{{ isLoggedIn ? '返回研究台' : '使用演示账号体验' }}<ArrowRight :size="18" /></RouterLink>
            <RouterLink to="/login" class="closing-credential">管理员 <b>admin / admin123</b></RouterLink>
          </div>
        </div>
      </section>
    </main>
    <footer class="site-footer">
      <div class="container footer-inner"><BrandMark /><p>Deep Agents GraphRAG 知识库图谱深度研究平台</p><span>{{ STATIC_MODE ? 'GitHub Pages · 静态演示 · Vue 3 · 浏览器本地检索' : 'FastAPI · SQLite · NetworkX · DeepSeek · Vue 3' }}</span></div>
    </footer>
  </div>
</template>

<style scoped>
.landing { overflow: hidden; background: var(--paper); }
.hero { padding: 128px 0 64px; background: radial-gradient(circle at 77% 28%, rgba(22, 108, 115, 0.1), transparent 27%), linear-gradient(180deg, #f4f8f7 0%, var(--paper) 100%); }
.hero-grid { display: grid; grid-template-columns: minmax(0, .92fr) minmax(520px, 1.08fr); gap: 54px; align-items: center; }
.hero-copy { max-width: 620px; }
.hero-title { margin: 20px 0 22px; font-family: var(--font-display); font-size: clamp(43px, 5.25vw, 72px); line-height: 1.09; letter-spacing: -.055em; font-weight: 690; }
.title-frame { position: relative; display: inline-block; color: var(--teal-deep); white-space: nowrap; }
.title-frame::after { content: ""; position: absolute; left: -3px; right: -7px; bottom: 3px; height: 11px; border-left: 2px solid var(--signal); border-right: 2px solid var(--signal); border-bottom: 2px solid var(--signal); opacity: .82; }
.hero-lead { margin-bottom: 28px; max-width: 570px; color: var(--ink-3); font-size: 17px; line-height: 1.8; }
.hero-ctas { display: flex; flex-wrap: wrap; gap: 12px; margin-bottom: 28px; }
.hero-demo { max-width: 560px; display: grid; grid-template-columns: 1fr auto; border: 1px solid var(--line); background: #fff; box-shadow: var(--shadow-sm); }
.demo-input-wrap { display: flex; align-items: center; gap: 10px; padding: 0 14px; color: var(--teal); }
.demo-input-wrap input { width: 100%; min-height: 49px; border: 0; background: transparent; outline: none; font-size: 14px; }
.demo-submit { min-width: 118px; display: inline-flex; align-items: center; justify-content: center; gap: 7px; padding: 0 16px; background: var(--ink); color: #fff; font-size: 13px; font-weight: 640; cursor: pointer; }
.demo-submit:hover { background: var(--teal-deep); }
.demo-submit:disabled { opacity: .7; cursor: wait; }
.demo-note { grid-column: 1 / -1; margin: 0; padding: 8px 13px; border-top: 1px solid var(--line-soft); color: var(--muted); font-size: 11px; }
.hero-proof { display: grid; grid-template-columns: repeat(4, 1fr); margin-top: 30px; border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); }
.hero-proof > div { padding: 14px 12px 14px 0; border-right: 1px solid var(--line-soft); }
.hero-proof > div + div { padding-left: 14px; }
.hero-proof > div:last-child { border-right: 0; }
.hero-proof strong, .hero-proof span { display: block; }
.hero-proof strong { font-size: 23px; line-height: 1.15; letter-spacing: -.04em; }
.hero-proof span { margin-top: 4px; color: var(--muted); font-size: 11px; }
.hero-visual { min-width: 0; }
.board-shell { position: relative; min-height: 590px; padding: 18px; border: 1px solid #aabfc1; background: #eef4f3; box-shadow: var(--shadow-md); }
.board-meta { display: flex; align-items: center; justify-content: space-between; padding-bottom: 12px; border-bottom: 1px solid rgba(16, 39, 41, .16); font-family: var(--font-display); font-size: 10px; font-weight: 650; letter-spacing: .11em; color: var(--muted); }
.board-status { display: inline-flex; align-items: center; gap: 6px; color: var(--teal-deep); }
.board-status i { width: 6px; height: 6px; border-radius: 50%; background: #30a17d; box-shadow: 0 0 0 3px rgba(48, 161, 125, .15); }
.board-question { position: relative; z-index: 3; display: grid; grid-template-columns: auto 1fr auto; align-items: center; gap: 10px; margin-top: 12px; padding: 10px 12px; border: 1px solid #a7bec0; background: rgba(255, 255, 255, .9); box-shadow: 0 6px 18px rgba(16, 39, 41, .05); }
.question-label { font-size: 10px; color: var(--muted); white-space: nowrap; }
.board-question strong { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 13px; font-weight: 630; }
.question-match { display: inline-flex; align-items: center; gap: 4px; font-size: 10px; color: var(--teal-deep); white-space: nowrap; }
.board-graph { height: 430px; margin-top: -2px; border: 1px solid rgba(16, 39, 41, .12); border-top: 0; background: rgba(248, 250, 249, .44); }
.selected-entity-card { position: absolute; z-index: 4; top: 142px; right: 28px; width: 214px; padding: 13px; border: 1px solid #9eb7ba; background: rgba(248, 250, 249, .95); box-shadow: 0 12px 28px rgba(16, 39, 41, .1); backdrop-filter: blur(10px); }
.entity-topline { display: flex; justify-content: space-between; font-size: 10px; color: var(--muted); }
.selected-entity-card > strong { display: block; margin-top: 5px; font-size: 19px; letter-spacing: -.03em; }
.selected-entity-card > p { margin: 5px 0 9px; font-size: 11.5px; line-height: 1.55; color: var(--ink-3); }
.entity-evidence { padding-top: 9px; border-top: 1px solid var(--line-soft); font-size: 10.5px; line-height: 1.5; color: var(--muted); }
.entity-evidence span { display: block; margin-bottom: 3px; color: var(--signal-dark); font-weight: 650; }
.answer-sheet { position: absolute; z-index: 10; left: 28px; right: 28px; bottom: 26px; max-height: 62%; overflow: auto; padding: 17px 18px 14px; border: 1px solid #95afb2; background: rgba(255, 255, 255, .97); box-shadow: 0 22px 50px rgba(16, 39, 41, .2); backdrop-filter: blur(14px); }
.answer-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; padding-bottom: 10px; border-bottom: 1px solid var(--line-soft); }
.answer-kicker { display: block; font-family: var(--font-display); font-size: 9px; letter-spacing: .1em; color: var(--signal-dark); }
.answer-head strong { display: block; margin-top: 3px; font-size: 13.5px; }
.answer-close { width: 30px; height: 30px; flex: 0 0 auto; display: grid; place-items: center; border: 1px solid var(--line); background: #fff; cursor: pointer; }
.answer-markdown { margin-top: 11px; font-size: 13px; line-height: 1.65; }
.answer-loading { padding: 20px 0 8px; }
.answer-loading p { margin: 12px 0 0; color: var(--muted); font-size: 12px; }
.answer-error { padding: 16px 0 4px; color: var(--danger); font-size: 13px; }
.answer-refs { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; padding-top: 10px; border-top: 1px solid var(--line-soft); }
.ref-chip { display: inline-flex; align-items: center; gap: 5px; padding: 4px 7px; border: 1px solid #e5b6a5; background: var(--signal-soft); color: var(--signal-dark); font-size: 10px; cursor: help; }
.answer-source { margin-left: auto; align-self: center; color: var(--muted); font-size: 10px; }
.flow-rail { border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); background: var(--ink); color: #edf4f3; }
.flow-grid { display: grid; grid-template-columns: 1.2fr repeat(3, 1fr); }
.flow-intro, .flow-step { min-height: 126px; display: flex; align-items: center; padding: 22px; border-right: 1px solid rgba(255, 255, 255, .12); }
.flow-intro { padding-left: 0; gap: 12px; flex-direction: column; align-items: flex-start; justify-content: center; }
.flow-intro .eyebrow { color: #9dc3c6; }
.flow-intro p { margin: 0; font-size: 13px; line-height: 1.55; color: #adc1c2; }
.flow-step { gap: 15px; }
.flow-step:last-child { border-right: 0; padding-right: 0; }
.flow-no { font-size: 13px; color: var(--signal); font-weight: 700; }
.flow-step strong, .flow-step span { display: block; }
.flow-step strong { font-size: 16px; }
.flow-step div span { margin-top: 4px; font-size: 11.5px; line-height: 1.45; color: #92abad; }
.intro-item { animation: intro-rise 650ms both cubic-bezier(.2, .75, .25, 1); }
.intro-item:nth-child(2) { animation-delay: 70ms; }
.intro-item:nth-child(3) { animation-delay: 130ms; }
.intro-item:nth-child(4) { animation-delay: 190ms; }
.intro-item:nth-child(5) { animation-delay: 250ms; }
.intro-item:nth-child(6) { animation-delay: 310ms; }
.intro-board { animation: intro-board 800ms 160ms both cubic-bezier(.2, .75, .25, 1); }
@keyframes intro-rise { from { transform: translateY(16px); } to { transform: translateY(0); } }
@keyframes intro-board { from { transform: translateY(18px); } to { transform: translateY(0); } }
.evidence-section { padding: 110px 0; background: #f8faf9; }
.evidence-layout { display: grid; grid-template-columns: .78fr 1.22fr; gap: 64px; align-items: start; }
.evidence-copy { position: sticky; top: 104px; }
.evidence-copy h2, .section-heading-row h2, .harness-copy h2, .closing-inner h2 { margin: 18px 0; font-family: var(--font-display); font-size: clamp(34px, 4vw, 53px); line-height: 1.12; letter-spacing: -.045em; font-weight: 680; }
.section-lead { color: var(--ink-3); font-size: 16px; line-height: 1.8; }
.stage-tabs { display: grid; margin-top: 34px; border-top: 1px solid var(--line); }
.stage-tab { display: grid; grid-template-columns: 36px 1fr auto; align-items: center; gap: 12px; padding: 14px 8px; border-bottom: 1px solid var(--line-soft); background: transparent; text-align: left; cursor: pointer; transition: padding 150ms ease, background 150ms ease; }
.stage-tab:hover { background: rgba(220, 231, 230, .35); }
.stage-tab.active { padding-left: 14px; background: var(--ink); color: #fff; border-color: var(--ink); }
.stage-no { font-size: 11px; color: var(--signal); font-weight: 700; }
.stage-text strong, .stage-text small { display: block; }
.stage-text strong { font-size: 14px; }
.stage-text small { margin-top: 2px; color: var(--muted); font-size: 11px; }
.stage-tab.active .stage-text small { color: #93adaf; }
.evidence-stage { min-height: 610px; display: flex; flex-direction: column; border: 1px solid var(--line); background: #edf3f2; box-shadow: var(--shadow-md); }
.stage-head { display: flex; justify-content: space-between; padding: 13px 18px; border-bottom: 1px solid var(--line); font-family: var(--font-display); font-size: 10px; letter-spacing: .11em; color: var(--muted); }
.stage-content { flex: 1; min-height: 390px; padding: 34px; display: flex; flex-direction: column; justify-content: center; background: linear-gradient(90deg, rgba(184, 202, 204, .25) 1px, transparent 1px) 0 0 / 38px 38px, linear-gradient(rgba(184, 202, 204, .22) 1px, transparent 1px) 0 0 / 38px 38px; }
.scene-label { font-family: var(--font-display); font-size: 10px; font-weight: 650; letter-spacing: .1em; color: var(--signal-dark); }
.quote-scene blockquote { margin: 22px 0 26px; padding: 24px 26px; border-left: 4px solid var(--signal); background: #fff; box-shadow: var(--shadow-sm); font-size: clamp(20px, 2.2vw, 28px); line-height: 1.55; font-weight: 600; letter-spacing: -.025em; }
.quote-scene mark { padding: 0 5px; background: #f7dfb8; color: var(--ink); }
.quote-source { display: flex; align-items: center; gap: 11px; color: var(--ink-3); }
.quote-source strong, .quote-source span { display: block; }
.quote-source strong { font-size: 13px; }
.quote-source span { font-size: 11px; color: var(--muted); }
.scene-note { max-width: 560px; margin: 22px 0 0; color: var(--muted); font-size: 12.5px; }
.doc-scene { position: relative; }
.doc-sheet, .report-paper { padding: 26px 28px; background: #fff; border: 1px solid #cbd9da; box-shadow: 0 16px 42px rgba(16, 39, 41, .1); }
.doc-sheet-meta { display: flex; justify-content: space-between; padding-bottom: 9px; border-bottom: 2px solid var(--ink); font-size: 10px; color: var(--muted); }
.doc-sheet h4, .report-paper h4 { margin: 15px 0 12px; font-size: 19px; letter-spacing: -.025em; }
.doc-table { border: 1px solid var(--line-soft); }
.doc-row { display: grid; grid-template-columns: .8fr 1fr 1.25fr; border-bottom: 1px solid var(--line-soft); font-size: 11px; }
.doc-row:last-child { border-bottom: 0; }
.doc-row span { padding: 8px 9px; border-right: 1px solid var(--line-soft); }
.doc-row span:last-child { border-right: 0; }
.doc-row-head { background: var(--mist); font-weight: 650; }
.highlight-cell { background: #f9e8cf; color: #7d4808; font-weight: 700; }
.doc-stamp { position: absolute; right: 27px; bottom: 22px; padding: 6px 9px; border: 1px solid var(--signal); color: var(--signal-dark); font-size: 10px; font-weight: 650; transform: rotate(-2deg); }
.graph-scene { align-items: stretch; }
.path-line { display: flex; align-items: center; justify-content: center; flex: 1; }
.path-node { width: 132px; min-height: 96px; display: flex; flex-direction: column; justify-content: center; padding: 13px; border: 1px solid var(--line); background: #fff; text-align: center; box-shadow: var(--shadow-sm); }
.path-node span { font-size: 10px; color: var(--muted); }
.path-node strong { margin-top: 3px; font-size: 15px; }
.node-signal { border-top: 4px solid var(--signal); }
.node-teal { border-top: 4px solid var(--teal); }
.path-edge { width: 88px; display: flex; flex-direction: column; align-items: center; gap: 6px; color: var(--muted); font-size: 10px; }
.path-edge i { position: relative; width: 100%; height: 1.5px; background: var(--signal); }
.path-edge i::after { content: ""; position: absolute; right: -1px; top: -4px; width: 8px; height: 8px; border-top: 1.5px solid var(--signal); border-right: 1.5px solid var(--signal); transform: rotate(45deg); }
.path-evidence { display: flex; gap: 9px; max-width: 560px; margin: 26px auto 0; padding: 12px 14px; border: 1px solid #aecdca; background: rgba(232, 244, 240, .9); color: var(--teal-deep); font-size: 12px; }
.path-evidence p { margin: 0; }
.report-scene { align-items: stretch; }
.report-kicker { font-family: var(--font-display); font-size: 9px; letter-spacing: .11em; color: var(--signal-dark); }
.report-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; margin-top: 15px; padding-top: 15px; border-top: 1px solid var(--line-soft); }
.report-grid span { display: block; color: var(--muted); font-size: 10px; }
.report-grid p { margin: 5px 0 0; font-size: 12px; line-height: 1.6; }
.report-grid b { display: inline-block; margin-right: 4px; padding: 1px 5px; background: var(--signal-soft); color: var(--signal-dark); font-family: var(--font-display); font-size: 10px; }
.report-files { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 18px; }
.report-files span { display: inline-flex; align-items: center; gap: 5px; padding: 6px 8px; border: 1px solid var(--line); background: var(--mist); font-family: var(--font-display); font-size: 10.5px; }
.stage-footer { display: flex; align-items: flex-end; justify-content: space-between; gap: 24px; padding: 20px 24px; border-top: 1px solid var(--line); background: rgba(248, 250, 249, .9); }
.stage-footer strong { font-size: 14px; }
.stage-footer p { max-width: 650px; margin: 5px 0 0; color: var(--muted); font-size: 12px; line-height: 1.6; }
.layer-dots { display: flex; gap: 5px; flex: 0 0 auto; }
.layer-dots i { width: 24px; height: 3px; background: var(--line); }
.layer-dots i.active { background: var(--signal); }
.capabilities-section { padding: 106px 0; background: var(--mist); border-top: 1px solid var(--line); }
.section-heading-row { display: grid; grid-template-columns: 1.15fr .85fr; gap: 50px; align-items: end; margin-bottom: 42px; }
.section-heading-row h2 { margin-bottom: 0; }
.section-heading-row > p { margin: 0 0 8px; color: var(--muted); font-size: 15px; }
.capability-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1px; border: 1px solid var(--line); background: var(--line); }
.capability { position: relative; min-height: 272px; display: flex; flex-direction: column; justify-content: space-between; padding: 24px; background: var(--paper); transition: background 160ms ease; }
.capability:hover { background: #fff; }
.capability:not(.cap-dark):not(.cap-warm):hover h3 { color: var(--teal-deep); }
.capability-top, .capability-foot { display: flex; align-items: center; justify-content: space-between; }
.capability-icon { width: 38px; height: 38px; display: grid; place-items: center; border: 1px solid var(--line); color: var(--teal-deep); }
.capability-mark { font-size: 9px; letter-spacing: .1em; color: var(--muted-2); }
.capability h3 { margin: 28px 0 9px; font-size: 21px; letter-spacing: -.03em; }
.capability p { margin: 0; color: var(--muted); font-size: 13px; line-height: 1.7; }
.capability-foot { margin-top: 22px; padding-top: 13px; border-top: 1px solid var(--line-soft); font-size: 10.5px; color: var(--muted); }
.capability-foot a { width: 29px; height: 29px; display: grid; place-items: center; border: 1px solid var(--line); color: var(--ink); }
.capability-foot a:hover { background: var(--ink); color: #fff; }
.cap-dark { grid-column: span 2; background: var(--ink); color: #f6faf9; }
.cap-dark:hover { background: var(--teal-deep); }
.cap-dark .capability-icon { border-color: rgba(255, 255, 255, .2); color: #b9dcdc; }
.cap-dark .capability-mark, .cap-dark p, .cap-dark .capability-foot { color: #9cb5b6; }
.cap-dark .capability-foot { border-color: rgba(255, 255, 255, .14); }
.cap-dark .capability-foot a { border-color: rgba(255, 255, 255, .2); color: #fff; }
.cap-dark h3 { font-size: 27px; }
.cap-wide { grid-column: span 2; }
.cap-warm { background: #f6eee5; }
.cap-warm .capability-icon { border-color: #dfbfae; color: var(--signal-dark); }
.cap-warm h3 { color: #7d2e18; }
.cap-warm .capability-foot { border-color: #e4cabd; }
.harness-section { padding: 104px 0; background: var(--ink); color: #f3f8f7; }
.harness-grid { display: grid; grid-template-columns: .86fr 1.14fr; gap: 68px; align-items: center; }
.eyebrow.light { color: #9ec6c8; }
.harness-copy h2 { margin-top: 18px; }
.harness-copy > p { color: #a9bec0; font-size: 15.5px; line-height: 1.8; }
.harness-points { display: grid; gap: 9px; margin: 24px 0 30px; }
.harness-points span { display: flex; align-items: center; gap: 8px; color: #c9d9d9; font-size: 13px; }
.harness-points svg { color: #6cc3a5; }
.harness-link { display: inline-flex; align-items: center; gap: 7px; padding-bottom: 4px; border-bottom: 1px solid var(--signal); color: #f2b19d; font-weight: 620; }
.run-board { border: 1px solid rgba(161, 193, 196, .32); background: #0c2022; box-shadow: 0 28px 70px rgba(0, 0, 0, .28); }
.run-board-head, .run-board-foot { display: flex; align-items: center; justify-content: space-between; padding: 13px 18px; border-bottom: 1px solid rgba(255, 255, 255, .1); font-family: var(--font-display); font-size: 10px; letter-spacing: .08em; color: #86a5a8; }
.run-status { display: inline-flex; align-items: center; gap: 6px; color: #7bc6aa; }
.run-status i { width: 6px; height: 6px; border-radius: 50%; background: #68c29f; }
.run-prompt { padding: 17px 18px; border-bottom: 1px solid rgba(255, 255, 255, .1); }
.run-prompt span { font-size: 10px; color: var(--signal); font-weight: 650; }
.run-prompt p { margin: 5px 0 0; color: #e5efee; font-size: 13px; }
.run-timeline { padding: 12px 18px 8px; }
.run-event { position: relative; display: grid; grid-template-columns: 18px 1fr auto; gap: 11px; padding: 12px 0; }
.run-event::before { content: ""; position: absolute; left: 5px; top: 28px; bottom: -12px; width: 1px; background: rgba(255, 255, 255, .14); }
.run-event:last-child::before { display: none; }
.event-dot { position: relative; z-index: 1; width: 11px; height: 11px; margin-top: 3px; border: 2px solid #0c2022; border-radius: 50%; background: #6b9295; box-shadow: 0 0 0 1px #6b9295; }
.run-event.done .event-dot { background: #64be9c; box-shadow: 0 0 0 1px #64be9c; }
.run-event.active .event-dot { background: var(--signal); box-shadow: 0 0 0 3px rgba(223, 84, 47, .2); }
.run-event strong, .run-event p { display: block; }
.run-event strong { font-size: 12.5px; color: #e9f2f1; }
.run-event p { margin: 3px 0 0; color: #78979a; font-size: 10.5px; }
.run-event > .mono { font-size: 9.5px; color: #6f9093; }
.run-event.active > .mono { color: #f19a82; }
.run-board-foot { justify-content: flex-start; gap: 18px; border-top: 1px solid rgba(255, 255, 255, .1); border-bottom: 0; }
.closing-section { padding: 86px 0; background: #f3f7f6; }
.closing-inner { display: flex; align-items: flex-end; justify-content: space-between; gap: 48px; }
.closing-inner h2 { margin-bottom: 10px; font-size: clamp(32px, 3.8vw, 50px); }
.closing-inner p { margin: 0; color: var(--muted); }
.closing-actions { display: flex; flex-direction: column; align-items: flex-end; gap: 11px; flex: 0 0 auto; }
.closing-credential { font-size: 11px; color: var(--muted); }
.closing-credential b { color: var(--ink); font-family: var(--font-display); }
.site-footer { padding: 24px 0; border-top: 1px solid var(--line); background: var(--paper); }
.footer-inner { display: flex; align-items: center; gap: 22px; }
.footer-inner p { margin: 0; color: var(--muted); font-size: 12px; }
.footer-inner > span { margin-left: auto; font-family: var(--font-display); font-size: 10px; color: var(--muted-2); }
@media (max-width: 1080px) {
  .hero-grid { grid-template-columns: 1fr; gap: 42px; }
  .hero-copy, .hero-visual { max-width: 760px; }
  .flow-grid { grid-template-columns: 1fr 1fr; }
  .flow-intro { grid-column: 1 / -1; min-height: auto; padding: 26px 0 14px; border-right: 0; }
  .flow-step:nth-child(2), .flow-step:nth-child(3) { padding-left: 0; }
  .evidence-layout, .harness-grid { grid-template-columns: 1fr; gap: 42px; }
  .evidence-copy { position: static; }
  .stage-tabs { grid-template-columns: repeat(2, 1fr); border-left: 1px solid var(--line); }
  .stage-tab { border-right: 1px solid var(--line-soft); }
  .section-heading-row { grid-template-columns: 1fr; gap: 12px; }
}
@media (max-width: 760px) {
  .hero { padding-top: 100px; }
  .hero-title { font-size: clamp(39px, 12vw, 56px); }
  .hero-proof { grid-template-columns: repeat(2, 1fr); }
  .hero-proof > div:nth-child(2) { border-right: 0; }
  .hero-proof > div:nth-child(n + 3) { border-top: 1px solid var(--line-soft); }
  .hero-proof > div:nth-child(3) { padding-left: 0; }
  .board-shell { min-height: 550px; padding: 12px; }
  .board-question { grid-template-columns: 1fr; gap: 4px; }
  .question-match { display: none; }
  .board-graph { height: 390px; }
  .selected-entity-card { top: auto; right: 18px; bottom: 18px; width: 190px; }
  .answer-sheet { left: 14px; right: 14px; bottom: 14px; max-height: 72%; }
  .flow-grid { grid-template-columns: 1fr; }
  .flow-step { min-height: 92px; padding-left: 0; border-right: 0; border-bottom: 1px solid rgba(255, 255, 255, .1); }
  .flow-step:last-child { border-bottom: 0; }
  .evidence-section, .capabilities-section, .harness-section { padding: 78px 0; }
  .stage-tabs { grid-template-columns: 1fr; }
  .stage-content { padding: 24px 18px; }
  .path-line { flex-direction: column; }
  .path-edge { width: auto; height: 48px; justify-content: center; }
  .path-edge i { width: 1.5px; height: 28px; }
  .path-edge i::after { right: -4px; top: auto; bottom: -1px; transform: rotate(135deg); }
  .stage-footer { flex-direction: column; align-items: flex-start; }
  .capability-grid { grid-template-columns: 1fr; }
  .cap-dark, .cap-wide { grid-column: span 1; }
  .closing-inner { flex-direction: column; align-items: flex-start; }
  .closing-actions { align-items: flex-start; }
  .footer-inner { flex-wrap: wrap; }
  .footer-inner > span { width: 100%; margin-left: 0; }
}
@media (max-width: 520px) {
  .hero-demo { grid-template-columns: 1fr; }
  .demo-submit { min-height: 44px; }
  .selected-entity-card { display: none; }
  .doc-row { grid-template-columns: 1fr; }
  .doc-row span { border-right: 0; border-bottom: 1px solid var(--line-soft); }
  .report-grid { grid-template-columns: 1fr; }
}
</style>
