<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  ArrowRight, BookOpen, ChevronDown, FileImage, History, ImagePlus,
  LoaderCircle, MessageSquarePlus, MessageSquareText, Network, Plus, Search, Send,
  Sparkles, UploadCloud, X,
} from 'lucide-vue-next'
import MarkdownBlock from '../components/MarkdownBlock.vue'
import { api, apiStream } from '../lib/api'
import { formatDate } from '../lib/format'

const router = useRouter()
const mode = ref('ask')
const sessions = ref([])
const sessionId = ref(null)
const messages = ref([])
const input = ref('')
const sending = ref(false)
const statusText = ref('')
const errorText = ref('')
const references = ref([])
const relations = ref([])
const messagesEl = ref(null)
const sessionMenuOpen = ref(false)

const imageFile = ref(null)
const imagePreview = ref('')
const imageHint = ref('')
const imageLoading = ref(false)
const imageResult = ref(null)
const imageError = ref('')
const fileInput = ref(null)

const suggestions = [
  '离心泵轴承温度超过多少需要停机？',
  '主轴过热可能由哪些原因造成，如何处理？',
  '螺杆空压机排气温度过高的检查步骤是什么？',
  '低压配电柜巡检时绝缘电阻和温升标准是多少？',
]

const activeSession = computed(() => sessions.value.find((item) => item.id === sessionId.value))
const hasConversation = computed(() => messages.value.length > 0)
const lastAssistant = computed(() => [...messages.value].reverse().find((item) => item.role === 'assistant'))

onMounted(async () => {
  await refreshSessions()
})

async function refreshSessions() {
  try {
    sessions.value = await api('/api/qa/sessions')
  } catch (error) {
    errorText.value = error.message
  }
}

function scrollBottom() {
  nextTick(() => {
    if (messagesEl.value) messagesEl.value.scrollTop = messagesEl.value.scrollHeight
  })
}

function newConversation() {
  sessionId.value = null
  messages.value = []
  references.value = []
  relations.value = []
  statusText.value = ''
  errorText.value = ''
  input.value = ''
  sessionMenuOpen.value = false
}

async function openSession(id) {
  try {
    const data = await api(`/api/qa/sessions/${id}/messages`)
    sessionId.value = id
    messages.value = data.messages.map((item) => ({ ...item, references: item.references || [] }))
    const last = [...messages.value].reverse().find((item) => item.role === 'assistant')
    references.value = last?.references || []
    relations.value = last?.metadata?.relations || []
    sessionMenuOpen.value = false
    scrollBottom()
  } catch (error) {
    errorText.value = error.message
  }
}

async function ask(text) {
  const question = (text ?? input.value).trim()
  if (question.length < 2 || sending.value) return
  input.value = ''
  errorText.value = ''
  statusText.value = '正在切片召回与图谱扩展…'
  sending.value = true
  messages.value.push({ role: 'user', content: question, created_at: new Date().toISOString() })
  const assistant = { role: 'assistant', content: '', references: [], relations: [], streaming: true, created_at: new Date().toISOString() }
  messages.value.push(assistant)
  scrollBottom()
  try {
    await apiStream(
      '/api/qa/ask',
      { question, session_id: sessionId.value },
      {
        meta(payload) {
          sessionId.value = payload.session_id
        },
        status(payload) {
          statusText.value = payload.text || ''
        },
        references(payload) {
          references.value = payload.items || []
          relations.value = payload.relations || []
          assistant.references = references.value
          assistant.relations = relations.value
        },
        delta(payload) {
          assistant.content += payload.text || ''
          scrollBottom()
        },
        done(payload) {
          assistant.content = payload.answer || assistant.content
          assistant.streaming = false
          assistant.source = payload.source
          statusText.value = ''
          refreshSessions()
          scrollBottom()
        },
        error(payload) {
          errorText.value = payload.message || '本轮回答中断'
          assistant.streaming = false
          statusText.value = ''
        },
      },
    )
  } catch (error) {
    errorText.value = error.message || '提问失败'
    assistant.streaming = false
    statusText.value = ''
  } finally {
    sending.value = false
    assistant.streaming = false
  }
}

function pickSuggestion(text) {
  input.value = text
  ask(text)
}

function openReference(ref) {
  if (!ref) return
  references.value = [ref, ...references.value.filter((item) => item.code !== ref.code)]
}

function onImageChange(event) {
  const file = event.target.files?.[0]
  setImage(file)
}

function onDrop(event) {
  const file = event.dataTransfer?.files?.[0]
  if (file?.type.startsWith('image/')) setImage(file)
}

function setImage(file) {
  if (!file) return
  if (!file.type.startsWith('image/')) {
    imageError.value = '请选择图片文件'
    return
  }
  imageFile.value = file
  imageError.value = ''
  imageResult.value = null
  if (imagePreview.value) URL.revokeObjectURL(imagePreview.value)
  imagePreview.value = URL.createObjectURL(file)
}

function clearImage() {
  imageFile.value = null
  if (imagePreview.value) URL.revokeObjectURL(imagePreview.value)
  imagePreview.value = ''
  imageResult.value = null
  imageHint.value = ''
  if (fileInput.value) fileInput.value.value = ''
}

async function searchImage() {
  if (!imageFile.value || imageLoading.value) return
  imageLoading.value = true
  imageError.value = ''
  try {
    const form = new FormData()
    form.append('file', imageFile.value)
    form.append('hint', imageHint.value.trim())
    imageResult.value = await api('/api/image-search', { method: 'POST', body: form })
  } catch (error) {
    imageError.value = error.message || '图片检索失败'
  } finally {
    imageLoading.value = false
  }
}
</script>

<template>
  <div class="workspace-page">
    <div class="page-heading workspace-heading">
      <div>
        <h1>问答研究台</h1>
        <p>先回答，再给出证据、页码与可继续追问的图谱关系。</p>
      </div>
      <div class="workspace-tabs">
        <button type="button" :class="{ active: mode === 'ask' }" @click="mode = 'ask'"><MessageSquareText :size="16" /> 文本问答</button>
        <button type="button" :class="{ active: mode === 'image' }" @click="mode = 'image'"><FileImage :size="16" /> 以图搜图</button>
      </div>
    </div>

    <div v-if="mode === 'ask'" class="ask-layout">
      <section class="chat-panel panel">
        <div class="chat-toolbar">
          <div class="session-control">
            <button type="button" class="session-current" @click="sessionMenuOpen = !sessionMenuOpen">
              <History :size="15" />
              <span>{{ activeSession?.title || '新对话' }}</span>
              <ChevronDown :size="14" />
            </button>
            <div v-if="sessionMenuOpen" class="session-menu">
              <button type="button" class="session-item new" @click="newConversation"><Plus :size="14" /> 新对话</button>
              <button v-for="session in sessions" :key="session.id" type="button" class="session-item" :class="{ active: session.id === sessionId }" @click="openSession(session.id)">
                <span>{{ session.title }}</span><small>{{ session.message_count }} 条</small>
              </button>
              <div v-if="!sessions.length" class="session-empty">还没有历史对话</div>
            </div>
          </div>
          <button type="button" class="btn btn-ghost btn-sm" @click="newConversation"><MessageSquarePlus :size="15" /> 新对话</button>
        </div>

        <div ref="messagesEl" class="messages">
          <div v-if="!hasConversation" class="chat-welcome">
            <div class="welcome-mark"><Network :size="26" :stroke-width="1.5" /></div>
            <span class="eyebrow">从一份手册开始追问</span>
            <h2>今天想查哪台设备？</h2>
            <p>问题越具体，证据链越清楚。系统会在 5 本设备资料中检索，并把结论标到 E 编号。</p>
            <div class="suggestion-list">
              <button v-for="item in suggestions" :key="item" type="button" @click="pickSuggestion(item)">
                <span>{{ item }}</span><ArrowRight :size="15" />
              </button>
            </div>
          </div>

          <template v-else>
            <article v-for="(message, index) in messages" :key="index" class="message" :class="message.role">
              <div class="message-avatar">{{ message.role === 'user' ? '我' : '深' }}</div>
              <div class="message-main">
                <div class="message-meta"><strong>{{ message.role === 'user' ? '我' : '兔南助手' }}</strong><span>{{ formatDate(message.created_at) }}</span></div>
                <div v-if="message.role === 'user'" class="user-bubble">{{ message.content }}</div>
                <div v-else class="assistant-bubble">
                  <MarkdownBlock :content="message.content || ' '" />
                  <div v-if="message.streaming" class="streaming-state"><span class="typing-dots"><i></i><i></i><i></i></span>{{ statusText || '正在组织答案…' }}</div>
                  <div v-if="!message.streaming && message.references?.length" class="answer-evidence-row">
                    <button v-for="ref in message.references.slice(0, 6)" :key="ref.id || ref.code" type="button" @click="openReference(ref)">[{{ ref.code }}] {{ ref.document_name }}</button>
                    <span v-if="message.source" class="source-note">{{ message.source === 'deepseek' ? 'DeepSeek 生成' : '本地证据增强' }}</span>
                  </div>
                </div>
              </div>
            </article>
          </template>

          <div v-if="errorText" class="chat-error"><X :size="15" /> {{ errorText }}</div>
        </div>

        <form class="composer" @submit.prevent="ask()">
          <textarea v-model="input" rows="2" maxlength="1000" placeholder="输入设备、故障、参数或维护步骤相关问题…" @keydown.enter.exact.prevent="ask()"></textarea>
          <div class="composer-foot">
            <span><Sparkles :size="13" /> 回答将标注 [E1] 等证据编号</span>
            <button type="submit" class="composer-send" :disabled="sending || input.trim().length < 2">
              <LoaderCircle v-if="sending" :size="17" class="spin" />
              <Send v-else :size="16" />
              {{ sending ? '检索中' : '发送' }}
            </button>
          </div>
        </form>
      </section>

      <aside class="evidence-inspector panel">
        <div class="inspector-head">
          <div><span class="eyebrow">EVIDENCE TRACE</span><h3>证据与关系</h3></div>
          <span class="inspector-count mono">{{ references.length }} E</span>
        </div>
        <div class="inspector-body">
          <template v-if="references.length">
            <div class="inspector-section-title"><BookOpen :size="14" /> 可回查原文</div>
            <article v-for="(ref, index) in references" :key="ref.id || ref.code" class="reference-card" :class="{ featured: index === 0 }">
              <div class="reference-top"><span class="ref-code mono">{{ ref.code }}</span><span class="ref-score mono">{{ Math.round((ref.score || 0) * 100) }}%</span></div>
              <strong>{{ ref.document_name }}</strong>
              <small>第 {{ ref.page_no || 1 }} 页 · {{ ref.title }}</small>
              <p>{{ ref.content }}</p>
            </article>

            <template v-if="relations.length">
              <div class="inspector-section-title relation-title"><Network :size="14" /> 图谱补查线索</div>
              <div class="relation-list">
                <div v-for="relation in relations" :key="relation.id" class="relation-item">
                  <div class="relation-chain"><span>{{ relation.source }}</span><b>{{ relation.relation_type }}</b><span>{{ relation.target }}</span></div>
                  <p>{{ relation.evidence }}</p>
                </div>
              </div>
            </template>
          </template>
          <div v-else class="inspector-empty">
            <div class="inspector-empty-icon"><Search :size="23" /></div>
            <strong>答案的证据会出现在这里</strong>
            <p>发送问题后，这里会列出命中的文档片段、页码、匹配分数和沿实体关系补查到的线索。</p>
            <div class="inspector-steps"><span>01 检索片段</span><span>02 展开关系</span><span>03 标出引用</span></div>
          </div>
        </div>
      </aside>
    </div>

    <div v-else class="image-layout">
      <section class="image-upload-panel panel">
        <div class="upload-copy"><span class="eyebrow">以图找手册位置</span><h2>上传现场照片或截图</h2><p>公网演示版提取文件名与“图片线索”做混合检索。填写设备名称、部件或故障现象，命中会更准。</p></div>
        <div class="dropzone" :class="{ filled: imagePreview }" @dragover.prevent @drop.prevent="onDrop">
          <template v-if="imagePreview">
            <img :src="imagePreview" alt="待检索图片预览" />
            <button type="button" class="remove-image" aria-label="移除图片" @click="clearImage"><X :size="16" /></button>
            <span class="file-name">{{ imageFile?.name }}</span>
          </template>
          <template v-else>
            <UploadCloud :size="32" :stroke-width="1.5" />
            <strong>拖入图片，或点击选择</strong>
            <span>PNG / JPG / WebP</span>
            <button type="button" class="btn btn-outline btn-sm" @click="fileInput?.click()">选择图片</button>
            <input ref="fileInput" class="sr-only" type="file" accept="image/*" @change="onImageChange" />
          </template>
        </div>
        <div class="image-query-field">
          <label for="image-hint">图片线索（建议填写）</label>
          <div class="image-hint-input"><Search :size="16" /><input id="image-hint" v-model="imageHint" type="text" maxlength="120" placeholder="例如：离心泵 机械密封 泄漏" /></div>
        </div>
        <button type="button" class="btn btn-primary btn-lg image-search-btn" :disabled="!imageFile || imageLoading" @click="searchImage">
          <LoaderCircle v-if="imageLoading" :size="18" class="spin" /><ImagePlus v-else :size="18" />
          {{ imageLoading ? '正在定位相关手册内容…' : '检索相似图段与处置步骤' }}
        </button>
        <div v-if="imageError" class="image-error">{{ imageError }}</div>
      </section>

      <section class="image-results panel">
        <div class="results-head"><div><span class="eyebrow">MATCHED EVIDENCE</span><h3>检索结果</h3></div><span v-if="imageResult" class="mono">{{ imageResult.matches.length }} 条命中</span></div>
        <div v-if="!imageResult" class="image-result-empty"><ImagePlus :size="30" :stroke-width="1.5" /><strong>等待上传图片</strong><p>检索结果会显示命中的手册、页码与现场处置原文。</p></div>
        <div v-else class="image-results-body">
          <div class="image-note">{{ imageResult.note }}</div>
          <article v-for="match in imageResult.matches" :key="match.id" class="image-match">
            <div class="match-head"><span class="ref-code mono">{{ match.code }}</span><div><strong>{{ match.document_name }}</strong><small>第 {{ match.page_no }} 页 · {{ match.title }}</small></div><span class="mono">{{ Math.round(match.score * 100) }}%</span></div>
            <p>{{ match.content }}</p>
            <button type="button" class="btn btn-outline btn-sm" @click="router.push('/front/graph')">沿图谱继续查 <Network :size="14" /></button>
          </article>
        </div>
      </section>
    </div>
  </div>
</template>

<style scoped>
.workspace-page { max-width: 1480px; margin: 0 auto; }
.workspace-heading { margin-bottom: 20px; }
.workspace-tabs { display: inline-flex; border: 1px solid var(--line); background: rgba(255, 255, 255, .55); padding: 3px; }
.workspace-tabs button { min-height: 36px; display: inline-flex; align-items: center; gap: 7px; padding: 0 14px; background: transparent; color: var(--muted); font-size: 12.5px; font-weight: 620; cursor: pointer; }
.workspace-tabs button.active { background: var(--ink); color: #fff; }
.ask-layout { display: grid; grid-template-columns: minmax(0, 1fr) 330px; gap: 18px; height: calc(100vh - 172px); min-height: 610px; }
.chat-panel { display: flex; flex-direction: column; min-width: 0; overflow: hidden; background: #fff; }
.chat-toolbar { position: relative; z-index: 5; display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 10px 13px; border-bottom: 1px solid var(--line-soft); background: var(--mist); }
.session-control { position: relative; }
.session-current { display: inline-flex; align-items: center; gap: 7px; min-height: 34px; padding: 0 10px; border: 1px solid var(--line); background: #fff; font-size: 12px; font-weight: 620; cursor: pointer; }
.session-current span { max-width: 250px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.session-menu { position: absolute; z-index: 10; top: calc(100% + 6px); left: 0; width: 290px; max-height: 330px; overflow: auto; border: 1px solid var(--line); background: #fff; box-shadow: var(--shadow-md); }
.session-item { width: 100%; display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 9px 11px; border-bottom: 1px solid var(--line-soft); background: #fff; text-align: left; font-size: 12px; cursor: pointer; }
.session-item:hover, .session-item.active { background: var(--mist); }
.session-item.new { justify-content: flex-start; gap: 6px; color: var(--teal-deep); font-weight: 620; }
.session-item span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.session-item small { flex: 0 0 auto; color: var(--muted); }
.session-empty { padding: 16px; color: var(--muted); font-size: 12px; text-align: center; }
.messages { flex: 1; overflow-y: auto; padding: 26px clamp(18px, 4vw, 54px); scroll-behavior: smooth; }
.chat-welcome { max-width: 680px; margin: 6vh auto 0; text-align: center; }
.welcome-mark { width: 58px; height: 58px; margin: 0 auto 20px; display: grid; place-items: center; border: 1px solid var(--line); background: var(--mist); color: var(--teal-deep); transform: rotate(45deg); }
.welcome-mark svg { transform: rotate(-45deg); }
.chat-welcome h2 { margin: 10px 0 9px; font-family: var(--font-display); font-size: clamp(28px, 3vw, 40px); letter-spacing: -.04em; }
.chat-welcome > p { max-width: 520px; margin: 0 auto; color: var(--muted); font-size: 13.5px; }
.suggestion-list { display: grid; gap: 0; margin-top: 28px; border-top: 1px solid var(--line); text-align: left; }
.suggestion-list button { display: flex; align-items: center; justify-content: space-between; gap: 16px; min-height: 46px; padding: 9px 6px; border-bottom: 1px solid var(--line-soft); background: transparent; text-align: left; font-size: 12.5px; cursor: pointer; transition: padding 140ms ease, color 140ms ease; }
.suggestion-list button:hover { padding-left: 12px; color: var(--teal-deep); }
.suggestion-list svg { flex: 0 0 auto; color: var(--signal); }
.message { display: flex; gap: 12px; margin-bottom: 26px; }
.message-avatar { flex: 0 0 auto; width: 30px; height: 30px; display: grid; place-items: center; border: 1px solid var(--line); background: var(--mist); color: var(--ink); font-size: 11px; font-weight: 700; }
.message.assistant .message-avatar { border-color: var(--ink); background: var(--ink); color: #fff; }
.message-main { min-width: 0; flex: 1; max-width: 880px; }
.message-meta { display: flex; align-items: center; gap: 8px; margin-bottom: 5px; font-size: 10.5px; color: var(--muted); }
.message-meta strong { color: var(--ink-3); font-size: 11.5px; }
.user-bubble { display: inline-block; padding: 10px 13px; background: var(--mist); border-left: 2px solid var(--teal); font-size: 13.5px; white-space: pre-wrap; }
.assistant-bubble { padding: 3px 0; font-size: 13.5px; }
.streaming-state { display: flex; align-items: center; gap: 8px; margin-top: 8px; color: var(--muted); font-size: 11.5px; }
.typing-dots { display: inline-flex; gap: 3px; }
.typing-dots i { width: 4px; height: 4px; border-radius: 50%; background: var(--signal); animation: dot 1.1s infinite ease-in-out; }
.typing-dots i:nth-child(2) { animation-delay: .15s; }
.typing-dots i:nth-child(3) { animation-delay: .3s; }
@keyframes dot { 0%, 80%, 100% { opacity: .25; transform: translateY(0); } 40% { opacity: 1; transform: translateY(-3px); } }
.answer-evidence-row { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin-top: 12px; padding-top: 10px; border-top: 1px solid var(--line-soft); }
.answer-evidence-row button { padding: 4px 7px; border: 1px solid #e8b9aa; background: var(--signal-soft); color: var(--signal-dark); font-size: 10px; cursor: pointer; }
.source-note { margin-left: auto; font-size: 10px; color: var(--muted); }
.chat-error { margin: 12px 0; padding: 10px 12px; display: flex; align-items: center; gap: 7px; border: 1px solid #e9b3aa; background: #fae8e4; color: #a63120; font-size: 12px; }
.composer { padding: 12px 14px; border-top: 1px solid var(--line); background: var(--paper); }
.composer textarea { width: 100%; min-height: 58px; resize: none; padding: 8px 2px; border: 0; outline: 0; background: transparent; font-size: 13.5px; line-height: 1.55; }
.composer-foot { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding-top: 7px; border-top: 1px solid var(--line-soft); }
.composer-foot > span { display: inline-flex; align-items: center; gap: 5px; color: var(--muted); font-size: 10.5px; }
.composer-send { min-width: 92px; min-height: 36px; display: inline-flex; align-items: center; justify-content: center; gap: 6px; background: var(--signal); color: #fff; font-size: 12px; font-weight: 650; cursor: pointer; }
.composer-send:disabled { opacity: .42; cursor: not-allowed; }
.evidence-inspector { display: flex; flex-direction: column; min-width: 0; overflow: hidden; background: var(--paper); }
.inspector-head { display: flex; align-items: flex-start; justify-content: space-between; padding: 16px 17px 13px; border-bottom: 1px solid var(--line); background: #fff; }
.inspector-head h3 { margin: 5px 0 0; font-size: 16px; }
.inspector-count { padding: 4px 7px; border: 1px solid var(--line); background: var(--mist); font-size: 10px; font-weight: 700; }
.inspector-body { flex: 1; overflow-y: auto; padding: 15px; }
.inspector-section-title { display: flex; align-items: center; gap: 6px; margin: 2px 0 9px; color: var(--teal-deep); font-size: 11px; font-weight: 680; }
.relation-title { margin-top: 21px; color: var(--signal-dark); }
.reference-card { position: relative; margin-bottom: 8px; padding: 10px 10px 11px; border: 1px solid var(--line-soft); background: #fff; }
.reference-card.featured { border-left: 3px solid var(--signal); }
.reference-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 5px; }
.ref-code { display: inline-grid; place-items: center; min-width: 27px; height: 22px; padding: 0 5px; background: var(--signal-soft); color: var(--signal-dark); border: 1px solid #e8b6a5; font-size: 10px; font-weight: 750; }
.ref-score { color: var(--muted); font-size: 10px; }
.reference-card strong, .reference-card small { display: block; }
.reference-card strong { font-size: 11.5px; }
.reference-card small { margin-top: 2px; color: var(--muted); font-size: 9.5px; }
.reference-card p { max-height: 76px; overflow: auto; margin: 7px 0 0; color: var(--ink-3); font-size: 10.5px; line-height: 1.55; }
.relation-item { margin-bottom: 8px; padding: 9px 10px; border: 1px solid #d9d1e8; background: #f4f0fa; }
.relation-chain { display: flex; flex-wrap: wrap; align-items: center; gap: 5px; font-size: 10.5px; font-weight: 620; }
.relation-chain b { padding: 1px 5px; background: #fff; border: 1px solid #d4c6e8; color: #67508f; font-size: 9px; font-weight: 650; }
.relation-item p { margin: 5px 0 0; color: var(--muted); font-size: 9.5px; line-height: 1.45; }
.inspector-empty { height: 100%; min-height: 340px; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; padding: 26px; }
.inspector-empty-icon { width: 48px; height: 48px; display: grid; place-items: center; margin-bottom: 14px; border: 1px solid var(--line); background: var(--mist); color: var(--teal-deep); }
.inspector-empty strong { font-size: 13px; }
.inspector-empty p { margin: 7px 0 18px; color: var(--muted); font-size: 11.5px; line-height: 1.65; }
.inspector-steps { width: 100%; display: grid; gap: 1px; background: var(--line-soft); border: 1px solid var(--line-soft); }
.inspector-steps span { padding: 7px 8px; background: #fff; font-size: 10px; color: var(--muted); text-align: left; }
.image-layout { display: grid; grid-template-columns: .8fr 1.2fr; gap: 18px; min-height: 650px; }
.image-upload-panel, .image-results { padding: 24px; }
.upload-copy h2 { margin: 10px 0 8px; font-family: var(--font-display); font-size: 30px; letter-spacing: -.04em; }
.upload-copy p { color: var(--muted); font-size: 13px; }
.dropzone { position: relative; min-height: 250px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 8px; margin-top: 22px; border: 1px dashed #91aeb1; background: var(--mist); color: var(--teal-deep); }
.dropzone.filled { padding: 0; overflow: hidden; background: var(--ink); border-style: solid; }
.dropzone.filled img { width: 100%; height: 250px; object-fit: contain; }
.dropzone strong { font-size: 13px; }
.dropzone span { color: var(--muted); font-size: 11px; }
.file-name { position: absolute; left: 10px; bottom: 10px; max-width: calc(100% - 54px); padding: 4px 7px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; background: rgba(16, 39, 41, .82); color: #fff !important; }
.remove-image { position: absolute; top: 10px; right: 10px; width: 32px; height: 32px; display: grid; place-items: center; background: rgba(255, 255, 255, .94); border: 1px solid var(--line); cursor: pointer; }
.image-query-field { margin-top: 18px; }
.image-query-field label { display: block; margin-bottom: 6px; font-size: 12px; font-weight: 650; color: var(--ink-3); }
.image-hint-input { display: flex; align-items: center; gap: 9px; padding: 0 11px; border: 1px solid var(--line); background: #fff; color: var(--muted); }
.image-hint-input input { width: 100%; min-height: 42px; border: 0; outline: 0; background: transparent; font-size: 13px; }
.image-search-btn { width: 100%; margin-top: 14px; }
.image-error { margin-top: 10px; color: var(--danger); font-size: 12px; }
.results-head { display: flex; align-items: flex-start; justify-content: space-between; padding-bottom: 13px; border-bottom: 1px solid var(--line); }
.results-head h3 { margin: 4px 0 0; font-size: 18px; }
.results-head > span { padding: 4px 7px; border: 1px solid var(--line); background: var(--mist); font-size: 10px; }
.image-result-empty { min-height: 500px; display: flex; flex-direction: column; align-items: center; justify-content: center; color: var(--muted); text-align: center; }
.image-result-empty strong { margin-top: 12px; color: var(--ink); }
.image-result-empty p { margin: 5px 0 0; font-size: 12px; }
.image-results-body { padding-top: 13px; }
.image-note { margin-bottom: 12px; padding: 8px 10px; border-left: 2px solid var(--warning); background: #fbf0d7; color: #79500b; font-size: 10.5px; }
.image-match { margin-bottom: 10px; padding: 13px; border: 1px solid var(--line-soft); background: #fff; }
.match-head { display: flex; align-items: center; gap: 9px; }
.match-head > div { flex: 1; }
.match-head strong, .match-head small { display: block; }
.match-head strong { font-size: 12px; }
.match-head small { margin-top: 2px; color: var(--muted); font-size: 10px; }
.match-head > .mono { color: var(--muted); font-size: 10px; }
.image-match p { margin: 10px 0; color: var(--ink-3); font-size: 12px; line-height: 1.65; }
@media (max-width: 1160px) {
  .ask-layout { grid-template-columns: 1fr; height: auto; }
  .chat-panel { height: 680px; }
  .evidence-inspector { max-height: 440px; }
  .inspector-body { max-height: 360px; }
}
@media (max-width: 860px) {
  .image-layout { grid-template-columns: 1fr; }
  .workspace-heading { align-items: flex-start; }
}
@media (max-width: 620px) {
  .workspace-tabs { width: 100%; }
  .workspace-tabs button { flex: 1; justify-content: center; }
  .chat-panel { height: calc(100vh - 230px); min-height: 560px; }
  .messages { padding: 18px 13px; }
  .message-avatar { width: 27px; height: 27px; }
  .composer-foot > span { display: none; }
  .composer-send { margin-left: auto; }
  .session-current span { max-width: 160px; }
  .image-upload-panel, .image-results { padding: 18px; }
}
</style>
