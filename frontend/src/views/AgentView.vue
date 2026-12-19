<template>
  <div class="agent-view">
    <header class="page-head agent-page-head">
      <div class="page-head-copy">
        <p class="page-eyebrow">ETL-AGENT / SAFE MODE</p>
        <h1 class="page-title">把需求说清楚，剩下的交给兔南。</h1>
        <p class="page-subtitle">Agent 会先理解数据源和字段口径，给出一份可审阅、可修改的流水线方案。不会直接改生产数据。</p>
      </div>
      <div class="page-actions">
        <button class="btn btn-white" type="button" @click="newConversation"><Plus :size="16" /> 新对话</button>
        <button class="btn btn-ghost" type="button" @click="router.push('/app/pipelines')"><Workflow :size="16" /> 流水线库</button>
      </div>
    </header>

    <section class="agent-shell panel">
      <aside class="agent-history" aria-label="Agent 对话历史">
        <div class="agent-history-brand">
          <span class="agent-brand-orb"><Sparkles :size="19" /></span>
          <div><strong>兔南 ETL-Agent</strong><small><i></i> 在线 · 安全模式</small></div>
        </div>
        <button class="btn agent-new-chat" type="button" @click="newConversation"><Plus :size="15" /> 新建一条数据需求</button>
        <div class="agent-history-label"><span>最近对话</span><span>{{ state.agent_history.length }}</span></div>
        <div class="agent-history-list">
          <button v-for="session in state.agent_history.slice(0, 7)" :key="session.id" type="button" class="history-item" :class="{ active: activeSessionId === session.id }" @click="loadHistory(session)">
            <span class="history-icon"><MessageSquareText :size="15" /></span>
            <span class="history-copy"><strong>{{ session.title }}</strong><small>{{ timeAgo(session.updated_at) }} · {{ session.messages?.length || 0 }} 条消息</small></span>
            <ChevronRight :size="14" />
          </button>
          <div v-if="!state.agent_history.length" class="history-empty">还没有历史对话。说一句需求，从第一条流水线开始。</div>
        </div>
        <div class="agent-history-foot">
          <div class="agent-tip-card"><span><Zap :size="14" /></span><div><strong>本月已节省 14.2 小时</strong><p>来自 28 次自动字段映射与 6 条生成流水线</p></div></div>
          <p class="agent-safe-note"><ShieldCheck :size="13" /> 生成方案默认进入草稿，不会自动上线</p>
        </div>
      </aside>

      <div class="agent-chat">
        <header class="agent-chat-head">
          <div class="agent-chat-identity"><span class="chat-avatar"><Sparkles :size="18" /></span><div><strong>兔南 ETL-Agent</strong><small>已连接 {{ state.connectors.length }} 个数据源 · 模型会先校验字段再给方案</small></div></div>
          <div class="agent-chat-status"><span><i></i> 已就绪</span><button type="button" title="Agent 安全说明" aria-label="Agent 安全说明" @click="toast('Agent 只生成草稿；保存、上线和运行都需要你确认。', 'info')"><ShieldCheck :size="16" /></button></div>
        </header>

        <div ref="messagesEl" class="agent-messages" role="log" aria-live="polite">
          <div v-if="!messages.length && !thinking" class="agent-welcome">
            <div class="welcome-orbit" aria-hidden="true"><i></i><i></i><i></i><span><Sparkles :size="27" /></span></div>
            <p class="welcome-kicker">START WITH A SENTENCE</p>
            <h2>今天想把哪股数据接起来？</h2>
            <p class="welcome-lead">告诉兔南你的数据源、要做的处理和最终目标。越具体，方案越准；不确定的地方 Agent 会替你补齐默认值，并写进方案里。</p>
            <div class="welcome-prompts">
              <button v-for="(preset, index) in demoPromptPresets" :key="preset.label" type="button" class="welcome-prompt-card" @click="sendPrompt(preset.prompt)">
                <span class="welcome-prompt-icon" :class="`tone-${index}`"><component :is="promptIcon(index)" :size="18" /></span>
                <span class="welcome-prompt-copy"><strong>{{ preset.label }}</strong><small>{{ preset.prompt }}</small></span>
                <ArrowUpRight :size="16" />
              </button>
            </div>
            <div class="welcome-capabilities"><span><Database :size="13" /> 自动识别 12+ 数据源</span><span><ShieldCheck :size="13" /> 自动放置质量门</span><span><GitBranch :size="13" /> 每个节点可解释</span><span><Code2 :size="13" /> 保存后可在工作室继续改</span></div>
          </div>

          <template v-else>
            <div v-for="(message, index) in messages" :key="index" class="message-row" :class="message.role">
              <template v-if="message.role === 'user'">
                <div class="user-message"><p>{{ message.content }}</p><span>{{ state.user?.nickname || '你' }} · {{ formatTime(message.time) }}</span></div>
              </template>
              <template v-else>
                <div class="assistant-row">
                  <span class="assistant-avatar"><Sparkles :size="16" /></span>
                  <div class="assistant-content">
                    <div v-if="message.content" class="assistant-bubble"><p>{{ message.content }}</p></div>
                    <article v-if="message.plan" class="agent-plan-card">
                      <header class="plan-card-head">
                        <div><span class="plan-card-status"><CheckCircle2 :size="13" /> 方案已生成 · {{ message.plan.generated_by || 'tunan-agent' }}</span><h3>{{ message.plan.name }}</h3><p>{{ message.plan.description }}</p></div>
                        <span class="plan-card-confidence"><small>置信度</small><strong>{{ Math.round((message.plan.confidence || .94) * 100) }}%</strong></span>
                      </header>

                      <div class="plan-card-flow">
                        <template v-for="(item, stepIndex) in message.plan.steps" :key="item.id">
                          <div class="plan-card-node" :class="`type-${item.type}`"><span><component :is="agentStepIcon(item.type)" :size="15" /></span><div><small>{{ agentTypeLabel(item.type) }}</small><strong>{{ shortName(item.name) }}</strong></div></div>
                          <i v-if="stepIndex < message.plan.steps.length - 1" class="plan-card-link"></i>
                        </template>
                      </div>

                      <div class="plan-card-summary">
                        <div><span>数据源</span><strong>{{ message.plan.source_connector_name || connectorName(message.plan.source_connector_id) }}</strong></div>
                        <div><span>目标表</span><strong>{{ message.plan.target_name }}</strong></div>
                        <div><span>调度计划</span><strong>{{ scheduleLabel(message.plan.schedule) }}</strong></div>
                        <div><span>质量规则</span><strong>{{ message.plan.quality_rules?.length || 0 }} 条</strong></div>
                      </div>

                      <div class="plan-card-body">
                        <div class="plan-card-explain"><h4>Agent 是这样想的</h4><div v-for="(line, explainIndex) in message.plan.explanation || []" :key="explainIndex"><span>0{{ explainIndex + 1 }}</span><p>{{ line }}</p></div></div>
                        <div class="plan-card-rules"><h4>质量守门</h4><div v-for="(rule, ruleIndex) in (message.plan.quality_rules || []).slice(0, 5)" :key="ruleIndex" class="plan-rule"><span :class="`rule-${rule.level || 'warn'}`">{{ (rule.level || 'warn') === 'error' ? '拦截' : '告警' }}</span><code>{{ rule.field }}</code><p>{{ agentRuleLabel(rule) }}</p></div></div>
                      </div>

                      <footer class="plan-card-foot">
                        <span><Clock3 :size="14" /> 预计 {{ message.plan.estimated_build_seconds || 24 }} 秒生成完成 · 保存后进入草稿</span>
                        <div><button class="btn btn-white btn-sm" type="button" :disabled="applying" @click="applyAndOpen(message.plan, false)">在工作室打开</button><button class="btn btn-cobalt btn-sm" type="button" :disabled="applying" @click="applyAndOpen(message.plan, true)"><LoaderCircle v-if="applying" :size="14" class="spin" /><Play v-else :size="13" fill="currentColor" /> 保存并运行</button></div>
                      </footer>
                    </article>
                  </div>
                </div>
              </template>
            </div>

            <div v-if="thinking" class="message-row assistant">
              <div class="assistant-row">
                <span class="assistant-avatar thinking-avatar"><Sparkles :size="16" /></span>
                <div class="assistant-content">
                  <div class="agent-thinking-card">
                    <div class="thinking-head"><span class="thinking-orb"><Sparkles :size="17" /></span><div><strong>正在拆解你的数据需求</strong><p>先读数据源结构，再组装节点和质量门…</p></div><span class="thinking-dots"><i></i><i></i><i></i></span></div>
                    <div class="thinking-steps">
                      <div v-for="(stepName, index) in thinkingSteps" :key="stepName" class="thinking-step" :class="{ done: thinkingIndex > index, active: thinkingIndex === index }"><span><Check v-if="thinkingIndex > index" :size="11" /><i v-else></i></span><p>{{ stepName }}</p><small>{{ thinkingIndex > index ? '完成' : thinkingIndex === index ? '进行中' : '等待' }}</small></div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </template>
        </div>

        <footer class="agent-composer">
          <div v-if="latestPlan && messages.length && !thinking" class="refinement-chips"><span>继续调整：</span><button v-for="chip in refinements" :key="chip" type="button" @click="sendPrompt(chip)">{{ chip }}</button></div>
          <div class="composer-box">
            <textarea ref="composerInput" v-model="input" rows="2" maxlength="1200" placeholder="例如：把 MySQL 订单按小时增量同步到数仓，只保留有效订单，并检查金额不能为负…" aria-label="输入数据需求" @keydown="handleComposerKeydown" @input="autoResize"></textarea>
            <div class="composer-toolbar">
              <div class="composer-tools"><button type="button" title="文件上传请到连接器页面" aria-label="附件（请到连接器页面上传）" @click="toast('上传 CSV / JSON 请到连接器页面，接入后即可在这里引用。', 'info')"><Paperclip :size="16" /></button><span>{{ input.length }} / 1200</span><span class="composer-hint">Enter 发送 · Shift + Enter 换行</span></div>
              <button class="composer-send" type="button" :disabled="!input.trim() || thinking || applying" aria-label="发送给 ETL-Agent" @click="sendPrompt(input)"><LoaderCircle v-if="thinking" :size="17" class="spin" /><ArrowUp :size="18" v-else /></button>
            </div>
          </div>
          <p class="composer-disclaimer"><ShieldCheck :size="12" /> 兔南 Agent 可能生成不完整的字段建议；保存前请在工作室检查节点配置。</p>
        </footer>
      </div>
    </section>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  ArrowUp, ArrowUpRight, Braces, Check, CheckCircle2, ChevronRight, Clock3, Code2, CopyCheck, Database, Filter, GitBranch,
  HardDriveDownload, Layers3, LoaderCircle, MessageSquareText, Paperclip, Play, Plus, RefreshCw, ShieldCheck, Sigma, Sparkles, WandSparkles,
  Workflow, Zap,
} from 'lucide-vue-next'
import { state, analyzePrompt, applyPlan, runPipeline, toast } from '../lib/store'
import { demoPromptPresets } from '../lib/demo'
import { formatTime, scheduleLabel, timeAgo } from '../lib/format'

const route = useRoute()
const router = useRouter()
const messages = ref([])
const input = ref('')
const thinking = ref(false)
const thinkingIndex = ref(0)
const applying = ref(false)
const activeSessionId = ref(null)
const messagesEl = ref(null)
const composerInput = ref(null)
let thinkingTimer = null

const thinkingSteps = ['读取数据源结构', '匹配字段与口径', '组装转换节点', '放置质量门', '校验整条执行方案']
const refinements = ['增加一个质量门', '改成每 15 分钟运行', '先只保留有效订单', '把结果按渠道汇总']
const latestPlan = computed(() => {
  for (let index = messages.value.length - 1; index >= 0; index -= 1) {
    if (messages.value[index].plan) return messages.value[index].plan
  }
  return null
})

const promptIcons = [RefreshCw, Sparkles, Sigma, Layers3]
function promptIcon(index) { return promptIcons[index % promptIcons.length] }

const iconMap = { source: Database, agent_map: Sparkles, filter: Filter, dedupe: CopyCheck, cast: Braces, derive: WandSparkles, aggregate: Sigma, quality: ShieldCheck, sink: HardDriveDownload, sort: Layers3, limit: Layers3, transform: Sparkles }
const agentStepIcon = (type) => iconMap[type] || Sparkles
const agentTypeLabel = (type) => ({ source: '数据源', agent_map: '语义映射', filter: '过滤', dedupe: '去重', cast: '类型修正', derive: '衍生字段', aggregate: '聚合', quality: '质量门', sink: '写入', sort: '排序', limit: '限制', transform: '转换' }[type] || '转换')
const shortName = (name = '') => name.replace(/^读取\s*·\s*/, '').replace(/^写入\s*·\s*/, '写入 ').slice(0, 15)
const connectorName = (id) => state.connectors.find((item) => item.id === Number(id))?.name || '自动匹配数据源'
const agentRuleLabel = (rule) => ({ not_null: '不能为空', unique: '必须唯一', min: `不小于 ${rule.value ?? 0}`, max: `不大于 ${rule.value ?? 0}`, regex: `匹配 ${rule.value || '正则'}` }[rule.rule] || rule.rule)

function scrollToBottom() {
  nextTick(() => { if (messagesEl.value) messagesEl.value.scrollTop = messagesEl.value.scrollHeight })
}
function scrollToLatestPlan() {
  nextTick(() => {
    if (!messagesEl.value) return
    const cards = messagesEl.value.querySelectorAll('.agent-plan-card')
    const lastCard = cards[cards.length - 1]
    if (lastCard) lastCard.scrollIntoView({ behavior: 'smooth', block: 'start' })
    else messagesEl.value.scrollTop = messagesEl.value.scrollHeight
  })
}
function autoResize() {
  const element = composerInput.value
  if (!element) return
  element.style.height = 'auto'
  element.style.height = `${Math.min(element.scrollHeight, 132)}px`
}
function handleComposerKeydown(event) {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
    event.preventDefault()
    sendPrompt(input.value)
  }
}
function clearThinkingTimer() {
  if (thinkingTimer) { window.clearInterval(thinkingTimer); thinkingTimer = null }
}

async function sendPrompt(rawPrompt) {
  const prompt = String(rawPrompt || '').trim()
  if (prompt.length < 6) { toast('请把数据需求描述得再具体一点（至少 6 个字）', 'warning'); return }
  if (thinking.value) return
  if (!input.value || input.value.trim() !== prompt) input.value = prompt
  messages.value.push({ role: 'user', content: prompt, time: new Date().toISOString() })
  input.value = ''
  thinking.value = true
  thinkingIndex.value = 0
  activeSessionId.value = null
  await nextTick()
  autoResize()
  scrollToBottom()
  clearThinkingTimer()
  thinkingTimer = window.setInterval(() => {
    if (thinkingIndex.value < thinkingSteps.length - 1) thinkingIndex.value += 1
  }, 330)
  try {
    const plan = await analyzePrompt(prompt)
    clearThinkingTimer()
    messages.value.push({ role: 'assistant', content: plan.reply || '方案已经生成。你可以先在工作室预览，再决定是否保存运行。', plan, time: new Date().toISOString() })
    scrollToLatestPlan()
  } catch (error) {
    clearThinkingTimer()
    messages.value.push({ role: 'assistant', content: error.message || '这次没有生成方案，请换一种说法再试试。', time: new Date().toISOString() })
    toast(error.message || 'Agent 生成失败', 'error')
    scrollToBottom()
  } finally {
    thinking.value = false
    thinkingIndex.value = 0
  }
}

async function applyAndOpen(plan, runAfter = false) {
  if (applying.value) return
  applying.value = true
  try {
    const saved = await applyPlan(plan)
    toast(`“${saved.name}”已保存到工作室`, 'success')
    await router.push(`/app/studio/${saved.id}`)
    if (runAfter) {
      window.setTimeout(() => { runPipeline(saved.id).catch((error) => toast(error.message || '运行失败', 'error')) }, 180)
    }
  } catch (error) { toast(error.message || '保存方案失败', 'error') }
  finally { applying.value = false }
}

function newConversation() {
  clearThinkingTimer()
  messages.value = []
  input.value = ''
  thinking.value = false
  applying.value = false
  activeSessionId.value = null
  nextTick(() => { autoResize(); composerInput.value?.focus() })
}

function loadHistory(session) {
  clearThinkingTimer()
  thinking.value = false
  activeSessionId.value = session.id
  messages.value = (session.messages || []).map((message) => ({
    role: message.role === 'assistant' ? 'assistant' : 'user',
    content: message.content,
    plan: message.plan?.steps?.length ? message.plan : null,
    time: message.created_at || session.updated_at,
  }))
  scrollToBottom()
}

onMounted(async () => {
  const prompt = typeof route.query.prompt === 'string' ? route.query.prompt : ''
  await nextTick()
  composerInput.value?.focus()
  if (prompt) {
    input.value = prompt
    sendPrompt(prompt)
  }
})
onBeforeUnmount(clearThinkingTimer)
</script>

<style scoped>
.agent-page-head { margin-bottom: 18px; }
.agent-shell { height: calc(100vh - var(--topbar-height) - 168px); min-height: 610px; max-height: 920px; display: grid; grid-template-columns: 262px minmax(0, 1fr); border-radius: 24px; overflow: hidden; }
.agent-history { min-width: 0; padding: 19px 14px 14px; display: flex; flex-direction: column; background: var(--ink); color: #fff; position: relative; overflow: hidden; }
.agent-history::before { content: ""; position: absolute; inset: 0; background-image: radial-gradient(rgba(255, 255, 255, .09) 1px, transparent 1px); background-size: 22px 22px; mask-image: linear-gradient(180deg, #000, transparent 70%); pointer-events: none; }
.agent-history > * { position: relative; z-index: 1; }
.agent-history-brand { display: flex; align-items: center; gap: 9px; padding: 0 4px 16px; }
.agent-brand-orb { width: 37px; height: 37px; flex: 0 0 auto; display: inline-flex; align-items: center; justify-content: center; border-radius: 11px; background: var(--cobalt); color: #fff; box-shadow: 0 8px 18px rgba(32, 56, 245, .35); }
.agent-history-brand > div { min-width: 0; display: flex; flex-direction: column; gap: 2px; }
.agent-history-brand strong { font-size: 13px; letter-spacing: -.01em; }
.agent-history-brand small { display: inline-flex; align-items: center; gap: 5px; color: #8A9AB6; font-size: 9px; }
.agent-history-brand small i { width: 5px; height: 5px; border-radius: 50%; background: #3DDDA3; box-shadow: 0 0 0 3px rgba(61, 221, 163, .13); }
.agent-new-chat { width: 100%; min-height: 38px; margin-top: 2px; border: 1px solid rgba(255, 255, 255, .14); border-radius: 10px; background: rgba(255, 255, 255, .07); color: #E9EDF9; font-size: 11px; }
.agent-new-chat:hover { background: var(--cobalt); border-color: var(--cobalt); }
.agent-history-label { display: flex; justify-content: space-between; margin: 21px 5px 8px; color: #657590; font-size: 9px; font-weight: 650; letter-spacing: .05em; }
.agent-history-list { flex: 1; min-height: 0; overflow-y: auto; display: flex; flex-direction: column; gap: 4px; padding-right: 2px; }
.history-item { width: 100%; display: flex; align-items: center; gap: 8px; padding: 9px 7px; border-radius: 10px; background: transparent; color: #A1AFC8; text-align: left; transition: background-color .16s ease; }
.history-item:hover { background: rgba(255, 255, 255, .055); }
.history-item.active { background: rgba(255, 255, 255, .1); color: #fff; }
.history-icon { width: 29px; height: 29px; flex: 0 0 auto; display: inline-flex; align-items: center; justify-content: center; border-radius: 8px; background: rgba(255, 255, 255, .07); color: #8797B8; }
.history-item.active .history-icon { background: var(--cobalt); color: #fff; }
.history-copy { min-width: 0; flex: 1; display: flex; flex-direction: column; gap: 2px; }
.history-copy strong { font-size: 10px; font-weight: 580; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.history-copy small { color: #657592; font-size: 8px; }
.history-item > svg { color: #566681; flex: 0 0 auto; }
.history-empty { padding: 20px 7px; color: #71809B; font-size: 10px; line-height: 1.7; }
.agent-history-foot { margin-top: 11px; }
.agent-tip-card { display: flex; align-items: flex-start; gap: 8px; padding: 11px; border-radius: 11px; background: rgba(255, 91, 46, .1); border: 1px solid rgba(255, 91, 46, .17); }
.agent-tip-card > span { width: 25px; height: 25px; flex: 0 0 auto; display: inline-flex; align-items: center; justify-content: center; border-radius: 7px; background: var(--signal); color: #fff; }
.agent-tip-card strong { display: block; color: #FFE2D9; font-size: 9px; font-weight: 650; }
.agent-tip-card p { margin: 3px 0 0; color: #AC8F88; font-size: 8px; line-height: 1.55; }
.agent-safe-note { display: flex; align-items: center; gap: 5px; margin: 10px 3px 0; color: #64748F; font-size: 8px; }

.agent-chat { min-width: 0; min-height: 0; display: flex; flex-direction: column; background: #fff; }
.agent-chat-head { height: 58px; flex: 0 0 auto; display: flex; align-items: center; justify-content: space-between; gap: 17px; padding: 0 19px; border-bottom: 1px solid var(--line-soft); background: #fff; }
.agent-chat-identity { min-width: 0; display: flex; align-items: center; gap: 9px; }
.chat-avatar { width: 34px; height: 34px; flex: 0 0 auto; display: inline-flex; align-items: center; justify-content: center; border-radius: 10px; background: var(--cobalt); color: #fff; }
.agent-chat-identity > div { min-width: 0; display: flex; flex-direction: column; gap: 1px; }
.agent-chat-identity strong { font-size: 12px; }
.agent-chat-identity small { color: #8C97AC; font-size: 9px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.agent-chat-status { display: flex; align-items: center; gap: 6px; flex: 0 0 auto; }
.agent-chat-status > span { display: inline-flex; align-items: center; gap: 5px; padding: 5px 8px; border-radius: 99px; background: var(--success-soft); color: var(--success); font-size: 9px; font-weight: 650; }
.agent-chat-status > span i { width: 5px; height: 5px; border-radius: 50%; background: currentColor; }
.agent-chat-status button { width: 30px; height: 30px; display: inline-flex; align-items: center; justify-content: center; border-radius: 8px; background: transparent; color: #8490A7; }
.agent-chat-status button:hover { background: var(--paper); color: var(--cobalt); }
.agent-messages { flex: 1; min-height: 0; overflow-y: auto; padding: 24px 28px 20px; background: #F6F8FC; background-image: linear-gradient(rgba(32, 56, 245, .023) 1px, transparent 1px), linear-gradient(90deg, rgba(32, 56, 245, .023) 1px, transparent 1px); background-size: 32px 32px; scroll-behavior: smooth; }
.agent-welcome { max-width: 790px; margin: 0 auto; padding: 17px 0 8px; display: flex; flex-direction: column; align-items: center; text-align: center; }
.welcome-orbit { position: relative; width: 76px; height: 76px; display: flex; align-items: center; justify-content: center; margin-bottom: 18px; border-radius: 50%; border: 1px dashed #B9C4DC; }
.welcome-orbit > span { width: 50px; height: 50px; display: inline-flex; align-items: center; justify-content: center; border-radius: 16px; background: var(--cobalt); color: #fff; box-shadow: 0 12px 26px rgba(32, 56, 245, .28); }
.welcome-orbit i { position: absolute; width: 8px; height: 8px; border-radius: 50%; background: var(--signal); }
.welcome-orbit i:nth-child(1) { left: 2px; top: 20px; } .welcome-orbit i:nth-child(2) { right: 5px; bottom: 12px; background: #32D69B; } .welcome-orbit i:nth-child(3) { right: 13px; top: 4px; background: #8DA1FF; }
.welcome-kicker { margin: 0; font-family: var(--font-display); font-size: 9px; font-weight: 700; letter-spacing: .14em; color: var(--cobalt); }
.agent-welcome h2 { margin: 8px 0 8px; font-size: clamp(25px, 3vw, 34px); line-height: 1.2; letter-spacing: -.045em; }
.welcome-lead { max-width: 590px; margin: 0; color: #69758C; font-size: 12px; line-height: 1.8; }
.welcome-prompts { width: 100%; display: grid; grid-template-columns: 1fr 1fr; gap: 9px; margin-top: 22px; text-align: left; }
.welcome-prompt-card { display: flex; align-items: center; gap: 10px; min-height: 78px; padding: 11px 12px; border: 1px solid #D9E0ED; border-radius: 13px; background: #fff; box-shadow: 0 4px 12px rgba(27, 40, 74, .04); transition: all .18s ease; }
.welcome-prompt-card:hover { transform: translateY(-2px); border-color: var(--cobalt); box-shadow: 0 10px 22px rgba(32, 56, 245, .11); }
.welcome-prompt-icon { width: 35px; height: 35px; flex: 0 0 auto; display: inline-flex; align-items: center; justify-content: center; border-radius: 10px; background: var(--cobalt-soft); color: var(--cobalt); }
.welcome-prompt-icon.tone-1 { background: var(--signal-soft); color: var(--signal); } .welcome-prompt-icon.tone-2 { background: #EAF8F1; color: var(--success); } .welcome-prompt-icon.tone-3 { background: var(--purple-soft); color: var(--purple); }
.welcome-prompt-copy { min-width: 0; flex: 1; display: flex; flex-direction: column; gap: 3px; }
.welcome-prompt-copy strong { font-size: 11px; }
.welcome-prompt-copy small { color: #7D899F; font-size: 9px; line-height: 1.45; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.welcome-prompt-card > svg { color: #A5AEC0; flex: 0 0 auto; }
.welcome-prompt-card:hover > svg { color: var(--cobalt); }
.welcome-capabilities { display: flex; flex-wrap: wrap; justify-content: center; gap: 8px 16px; margin-top: 19px; color: #7E8AA0; font-size: 9px; }
.welcome-capabilities span { display: inline-flex; align-items: center; gap: 4px; }
.welcome-capabilities svg { color: var(--cobalt); }

.message-row { margin-bottom: 18px; }
.message-row.user { display: flex; justify-content: flex-end; }
.user-message { max-width: min(640px, 86%); padding: 11px 14px 8px; border-radius: 15px 15px 4px 15px; background: var(--ink); color: #fff; box-shadow: 0 8px 18px rgba(13, 19, 33, .12); }
.user-message p { margin: 0; font-size: 12px; line-height: 1.7; white-space: pre-wrap; }
.user-message span { display: block; margin-top: 4px; color: #8998B6; font-size: 8px; text-align: right; }
.assistant-row { display: flex; align-items: flex-start; gap: 9px; }
.assistant-avatar { width: 31px; height: 31px; flex: 0 0 auto; display: inline-flex; align-items: center; justify-content: center; border-radius: 9px; background: var(--cobalt); color: #fff; box-shadow: 0 5px 12px rgba(32, 56, 245, .2); }
.assistant-content { min-width: 0; flex: 1; max-width: 880px; }
.assistant-bubble { display: inline-block; padding: 10px 13px; border-radius: 4px 13px 13px 13px; background: #fff; border: 1px solid #DEE4EF; box-shadow: 0 4px 12px rgba(27, 40, 74, .04); }
.assistant-bubble p { margin: 0; color: #46526A; font-size: 11px; line-height: 1.7; }

.agent-plan-card { margin-top: 9px; border: 1px solid #D6DEEC; border-radius: 17px; background: #fff; box-shadow: 0 12px 30px rgba(27, 40, 74, .08); overflow: hidden; }
.plan-card-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 20px; padding: 16px 18px 13px; border-bottom: 1px solid var(--line-soft); }
.plan-card-status { display: inline-flex; align-items: center; gap: 5px; color: var(--success); font-size: 9px; font-weight: 650; }
.plan-card-head h3 { margin: 6px 0 4px; font-size: 18px; letter-spacing: -.03em; }
.plan-card-head p { margin: 0; color: #6E7A91; font-size: 10px; line-height: 1.6; }
.plan-card-confidence { flex: 0 0 auto; min-width: 67px; padding: 7px 10px; border-radius: 10px; background: var(--success-soft); text-align: center; }
.plan-card-confidence small { display: block; color: #689883; font-size: 8px; }
.plan-card-confidence strong { display: block; margin-top: 2px; color: var(--success); font-family: var(--font-display); font-size: 16px; line-height: 1; }
.plan-card-flow { display: flex; align-items: center; padding: 13px 17px; overflow-x: auto; background: #F7F9FC; border-bottom: 1px solid var(--line-soft); }
.plan-card-node { flex: 0 0 auto; display: flex; align-items: center; gap: 6px; padding: 5px 7px 5px 5px; border: 1px solid #E1E6F0; border-radius: 9px; background: #fff; }
.plan-card-node > span { width: 26px; height: 26px; display: inline-flex; align-items: center; justify-content: center; border-radius: 7px; background: #EEF2F9; color: #64718A; }
.plan-card-node.type-source > span, .plan-card-node.type-sink > span { background: var(--cobalt-soft); color: var(--cobalt); }
.plan-card-node.type-agent_map > span, .plan-card-node.type-quality > span { background: var(--signal-soft); color: var(--signal); }
.plan-card-node > div { display: flex; flex-direction: column; gap: 1px; }
.plan-card-node small { color: #8B96AB; font-family: var(--font-display); font-size: 7px; }
.plan-card-node strong { max-width: 82px; font-size: 9px; font-weight: 630; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.plan-card-link { flex: 0 0 20px; height: 1px; background: repeating-linear-gradient(90deg, #B8C3D8 0 3px, transparent 3px 6px); }
.plan-card-summary { display: grid; grid-template-columns: repeat(4, 1fr); gap: 0; padding: 0 18px; border-bottom: 1px solid var(--line-soft); }
.plan-card-summary > div { padding: 12px 13px 12px 0; }
.plan-card-summary > div + div { padding-left: 13px; border-left: 1px solid var(--line-soft); }
.plan-card-summary span { display: block; color: #8B96AA; font-size: 8px; }
.plan-card-summary strong { display: block; margin-top: 4px; font-size: 10px; font-weight: 640; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.plan-card-body { display: grid; grid-template-columns: 1.08fr .92fr; gap: 22px; padding: 15px 18px 13px; }
.plan-card-body h4 { margin: 0 0 9px; color: #69758C; font-size: 9px; font-weight: 650; }
.plan-card-explain > div { display: flex; gap: 8px; margin-bottom: 7px; }
.plan-card-explain span { width: 20px; height: 20px; flex: 0 0 auto; display: inline-flex; align-items: center; justify-content: center; border-radius: 6px; background: #EEF1F8; color: #6B7790; font-family: var(--font-display); font-size: 8px; font-weight: 650; }
.plan-card-explain p { margin: 1px 0 0; color: #5E6A82; font-size: 10px; line-height: 1.58; }
.plan-rule { display: grid; grid-template-columns: 31px 80px 1fr; align-items: center; gap: 6px; margin-bottom: 6px; }
.plan-rule > span { padding: 2px 4px; border-radius: 4px; text-align: center; font-size: 8px; font-weight: 650; }
.plan-rule .rule-error { background: var(--danger-soft); color: var(--danger); } .plan-rule .rule-warn { background: var(--warning-soft); color: var(--warning); }
.plan-rule code { color: #52627F; font-family: var(--font-display); font-size: 8px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.plan-rule p { margin: 0; color: #79859C; font-size: 9px; }
.plan-card-foot { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 11px 18px; background: #FAFBFD; border-top: 1px solid var(--line-soft); }
.plan-card-foot > span { display: inline-flex; align-items: center; gap: 5px; color: #8691A6; font-size: 9px; }
.plan-card-foot > div { display: flex; gap: 7px; flex: 0 0 auto; }

.agent-thinking-card { max-width: 680px; padding: 14px 16px; border: 1px solid #D6DEEC; border-radius: 4px 15px 15px 15px; background: #fff; box-shadow: 0 8px 22px rgba(27, 40, 74, .06); }
.thinking-head { display: flex; align-items: center; gap: 9px; }
.thinking-head .thinking-orb { width: 33px; height: 33px; flex: 0 0 auto; display: inline-flex; align-items: center; justify-content: center; border-radius: 10px; background: var(--cobalt); color: #fff; animation: thinkPulse 1.6s ease-in-out infinite; }
@keyframes thinkPulse { 50% { box-shadow: 0 0 0 7px rgba(32, 56, 245, .1); transform: translateY(-1px); } }
.thinking-head > div { min-width: 0; flex: 1; }
.thinking-head strong { display: block; font-size: 11px; }
.thinking-head p { margin: 2px 0 0; color: #8894AA; font-size: 9px; }
.thinking-dots { display: inline-flex; gap: 3px; }
.thinking-dots i { width: 5px; height: 5px; border-radius: 50%; background: var(--cobalt); animation: dotBounce 1.1s ease-in-out infinite; }
.thinking-dots i:nth-child(2) { animation-delay: .14s; } .thinking-dots i:nth-child(3) { animation-delay: .28s; }
@keyframes dotBounce { 0%, 60%, 100% { opacity: .3; transform: translateY(0); } 30% { opacity: 1; transform: translateY(-3px); } }
.thinking-steps { display: flex; flex-direction: column; gap: 6px; margin-top: 12px; padding-top: 11px; border-top: 1px solid var(--line-soft); }
.thinking-step { display: flex; align-items: center; gap: 7px; color: #93A0B5; font-size: 9px; }
.thinking-step > span { width: 19px; height: 19px; display: inline-flex; align-items: center; justify-content: center; border-radius: 50%; background: #EDF0F6; color: #98A4B8; }
.thinking-step > span i { width: 5px; height: 5px; border-radius: 50%; background: currentColor; }
.thinking-step p { flex: 1; margin: 0; }
.thinking-step small { font-size: 8px; }
.thinking-step.active { color: var(--cobalt); font-weight: 650; }
.thinking-step.active > span { background: var(--cobalt-soft); color: var(--cobalt); }
.thinking-step.done { color: #58667F; }
.thinking-step.done > span { background: var(--success-soft); color: var(--success); }

.agent-composer { flex: 0 0 auto; padding: 11px 18px 9px; border-top: 1px solid var(--line-soft); background: #fff; }
.refinement-chips { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; margin-bottom: 8px; }
.refinement-chips > span { color: #8B96AB; font-size: 9px; }
.refinement-chips button { padding: 4px 9px; border: 1px solid #D9E0EC; border-radius: 99px; background: #FAFBFE; color: #5E6B83; font-size: 9px; font-weight: 580; }
.refinement-chips button:hover { border-color: var(--cobalt); color: var(--cobalt); background: var(--cobalt-soft); }
.composer-box { border: 1px solid #CDD6E6; border-radius: 15px; background: #fff; box-shadow: 0 6px 18px rgba(25, 38, 72, .06); overflow: hidden; transition: border-color .16s ease, box-shadow .16s ease; }
.composer-box:focus-within { border-color: var(--cobalt); box-shadow: 0 0 0 3px rgba(32, 56, 245, .1), 0 8px 22px rgba(25, 38, 72, .08); }
.composer-box textarea { width: 100%; min-height: 54px; max-height: 132px; padding: 12px 14px 4px; border: 0; outline: 0; background: transparent; color: var(--ink); font-size: 12px; line-height: 1.65; resize: none; }
.composer-box textarea::placeholder { color: #98A3B7; }
.composer-toolbar { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 5px 8px 8px 11px; }
.composer-tools { display: flex; align-items: center; gap: 9px; color: #929DB0; font-family: var(--font-display); font-size: 8px; }
.composer-tools button { width: 28px; height: 28px; display: inline-flex; align-items: center; justify-content: center; border-radius: 7px; background: transparent; color: #8A96AD; }
.composer-tools button:hover { background: var(--paper); color: var(--cobalt); }
.composer-hint { font-family: var(--font-sans); }
.composer-send { width: 36px; height: 36px; flex: 0 0 auto; display: inline-flex; align-items: center; justify-content: center; border-radius: 10px; background: var(--cobalt); color: #fff; box-shadow: 0 6px 14px rgba(32, 56, 245, .25); transition: all .16s ease; }
.composer-send:hover:not(:disabled) { background: var(--cobalt-deep); transform: translateY(-1px); }
.composer-send:disabled { opacity: .38; box-shadow: none; cursor: not-allowed; }
.composer-disclaimer { display: flex; align-items: center; justify-content: center; gap: 5px; margin: 7px 0 0; color: #9AA4B7; font-size: 8px; }

@media (max-width: 1100px) {
  .agent-shell { grid-template-columns: 224px minmax(0, 1fr); }
  .agent-history { padding-left: 11px; padding-right: 11px; }
  .agent-tip-card { display: none; }
}
@media (max-width: 900px) {
  .agent-shell { height: calc(100vh - var(--topbar-height) - 155px); grid-template-columns: 1fr; }
  .agent-history { display: none; }
  .agent-messages { padding: 20px; }
}
@media (max-width: 700px) {
  .agent-page-head .page-actions { display: none; }
  .agent-shell { height: calc(100vh - var(--topbar-height) - 142px); min-height: 540px; border-radius: 18px; }
  .agent-chat-head { padding: 0 13px; height: 54px; }
  .agent-chat-identity small { max-width: 190px; }
  .agent-chat-status > span { display: none; }
  .agent-messages { padding: 15px 12px; }
  .agent-welcome { padding-top: 7px; }
  .welcome-orbit { width: 62px; height: 62px; margin-bottom: 13px; }
  .welcome-orbit > span { width: 42px; height: 42px; border-radius: 13px; }
  .agent-welcome h2 { font-size: 25px; }
  .welcome-prompts { grid-template-columns: 1fr; margin-top: 16px; }
  .welcome-prompt-card { min-height: 67px; }
  .welcome-capabilities { display: none; }
  .assistant-avatar { display: none; }
  .plan-card-head { padding: 13px; flex-direction: column; gap: 8px; }
  .plan-card-confidence { align-self: flex-start; }
  .plan-card-summary { grid-template-columns: 1fr 1fr; padding: 0 13px; }
  .plan-card-summary > div:nth-child(3) { padding-left: 0; border-left: 0; border-top: 1px solid var(--line-soft); }
  .plan-card-summary > div:nth-child(4) { border-top: 1px solid var(--line-soft); }
  .plan-card-body { grid-template-columns: 1fr; gap: 14px; padding: 13px; }
  .plan-card-foot { align-items: flex-start; flex-direction: column; padding: 11px 13px; }
  .plan-card-foot > div { width: 100%; }
  .plan-card-foot .btn { flex: 1; }
  .agent-composer { padding: 9px 10px 7px; }
  .composer-hint { display: none; }
  .refinement-chips { overflow-x: auto; flex-wrap: nowrap; padding-bottom: 2px; }
  .refinement-chips button { flex: 0 0 auto; }
}
</style>
