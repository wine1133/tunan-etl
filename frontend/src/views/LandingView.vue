<template>
  <div class="landing-page">
    <header class="landing-nav">
      <div class="landing-nav-inner">
        <TunanLogo />
        <nav class="landing-links" aria-label="首页导航">
          <a href="#product">产品能力</a>
          <a href="#how">Agent 编排</a>
          <a href="#connectors">连接器</a>
          <a href="#security">安全与治理</a>
        </nav>
        <div class="landing-nav-actions">
          <span class="nav-release"><i></i> v2.0 已上线</span>
          <button class="btn btn-ink btn-sm" type="button" @click="router.push('/app')">
            打开工作台 <ArrowUpRight :size="16" />
          </button>
        </div>
      </div>
    </header>

    <main>
      <section class="hero-section">
        <div class="landing-container hero-grid">
          <div class="hero-copy">
            <div class="hero-kicker">
              <span class="kicker-dot"></span>
              <span>兔南 · ETL-Agent 数据集成平台</span>
              <span class="kicker-line"></span>
              <span class="kicker-en">TUNAN / 02</span>
            </div>
            <h1 class="hero-title">
              让数据<br />
              <span class="hero-title-indent">自己跑起来。</span>
            </h1>
            <p class="hero-lead">
              把连接器、转换、质量门和运行观测收进同一张画布。说清目标，Agent 接好整条流水线；每次流转，都看得见、追得到、管得住。
            </p>
            <div class="hero-actions">
              <button class="btn btn-cobalt btn-lg" type="button" @click="router.push('/app')">
                进入工作台 <ArrowUpRight :size="18" />
              </button>
              <a class="btn btn-ghost btn-lg" href="#how">
                <span class="play-dot"><Play :size="13" fill="currentColor" /></span> 看它如何工作
              </a>
            </div>
            <div class="hero-proof">
              <div><strong>12+</strong><span>开箱即用连接器</span></div>
              <div><strong>99.8%</strong><span>示例链路成功率</span></div>
              <div><strong>&lt; 30s</strong><span>从需求到流水线</span></div>
            </div>
          </div>

          <div class="hero-visual" aria-label="兔南 ETL-Agent 数据流实时编排示意">
            <div class="board-corner-label">LIVE ORCHESTRATION BOARD</div>
            <div class="hero-board">
              <div class="board-head">
                <div class="board-dots" aria-hidden="true"><i></i><i></i><i></i></div>
                <span>订单履约 / production</span>
                <span class="board-live"><i></i> 实时运行中</span>
              </div>

              <div class="board-stage">
                <svg class="board-lines" viewBox="0 0 640 510" preserveAspectRatio="none" aria-hidden="true">
                  <path d="M152 96 C252 96 230 252 330 252" />
                  <path d="M152 184 C252 184 244 252 330 252" />
                  <path d="M152 318 C252 318 240 252 330 252" />
                  <path d="M152 410 C258 410 238 252 330 252" class="line-dim" />
                  <path d="M470 252 C535 252 520 252 585 252" class="line-orange" />
                  <path d="M405 282 C432 366 500 390 566 390" class="line-branch" />
                </svg>

                <div class="source-stack">
                  <div v-for="(source, index) in heroSources" :key="source.name" class="hero-source" :class="`source-${index + 1}`">
                    <ConnectorIcon :icon-key="source.icon" :color="source.color" :size="18" />
                    <span><strong>{{ source.name }}</strong><small>{{ source.meta }}</small></span>
                    <i class="source-state"></i>
                  </div>
                </div>

                <div class="flow-packet packet-a" aria-hidden="true"></div>
                <div class="flow-packet packet-b" aria-hidden="true"></div>
                <div class="flow-packet packet-c" aria-hidden="true"></div>

                <div class="agent-core">
                  <div class="agent-core-top">
                    <span class="agent-orb"><Sparkles :size="18" /></span>
                    <span><small>兔南 ETL-AGENT</small><strong>正在编排流水线</strong></span>
                    <span class="agent-live-dot"></span>
                  </div>
                  <div class="agent-message">
                    <span class="agent-typing"><i></i><i></i><i></i></span>
                    <span>合并重复转换 · 补充金额质量门</span>
                  </div>
                  <div class="agent-checks">
                    <span><Check :size="12" /> 10 个字段已映射</span>
                    <span><Check :size="12" /> 误差阈值 0.01</span>
                  </div>
                  <div class="agent-progress"><i></i></div>
                </div>

                <div class="target-card">
                  <div class="target-head"><span class="target-icon"><Database :size="18" /></span><span><small>写入目标</small><strong>dwd_order_fulfillment</strong></span></div>
                  <div class="target-stat"><span>质量分</span><strong>98.2</strong></div>
                  <div class="target-stat"><span>预计耗时</span><strong>4.2s</strong></div>
                  <div class="target-status"><Check :size="13" /> Schema 已校验</div>
                </div>

                <div class="board-toast toast-success">
                  <span><Check :size="14" /></span>
                  <div><small>刚刚完成一次运行</small><strong>+55,364 行 · 0 条脏数据</strong></div>
                </div>
                <div class="board-toast toast-advice">
                  <span><Sparkles :size="14" /></span>
                  <div><small>Agent 建议</small><strong>可合并 2 个转换节点</strong></div>
                </div>
              </div>

              <div class="board-foot">
                <span><i></i> 5 条流水线在线</span>
                <span>最近同步 13 秒前</span>
                <span>华东 · 生产</span>
              </div>
            </div>
            <div class="board-rail rail-left" aria-hidden="true"><span>01</span><i></i><span>04</span></div>
            <div class="board-rail rail-bottom" aria-hidden="true"><span>DATA IN</span><i></i><span>VALUE OUT</span></div>
          </div>
        </div>
      </section>

      <section id="connectors" class="connector-strip" aria-label="支持的连接器">
        <div class="landing-container connector-strip-inner">
          <p>把散落各处的数据接进来</p>
          <div class="connector-list">
            <span v-for="item in connectorShowcase" :key="item.name" class="connector-word">
              <ConnectorIcon :icon-key="item.icon" :color="item.color" :size="17" /> {{ item.name }}
            </span>
          </div>
          <span class="connector-more">还有 60+ 模板 <ArrowRight :size="15" /></span>
        </div>
      </section>

      <section id="product" class="product-section">
        <div class="landing-container">
          <div class="section-intro split-intro" v-reveal>
            <div>
              <p class="section-index"><span>01</span> 为什么是兔南</p>
              <h2>不是把数据搬过去，<br />而是让每一步都算数。</h2>
            </div>
            <div class="intro-side">
              <p>传统 ETL 把脚本、调度、告警和口径散落在不同工具里。兔南把它们收进同一个工作空间：Agent 负责起草，工程师负责拍板，质量门负责守底线。</p>
              <div class="intro-chips"><span>Agent 编排</span><span>逐节点追踪</span><span>质量门内置</span><span>血缘可回溯</span></div>
            </div>
          </div>

          <div class="feature-grid">
            <article class="feature-card feature-agent" v-reveal>
              <div class="feature-topline"><span><Sparkles :size="16" /> ETL-Agent</span><span class="feature-no">01 / 03</span></div>
              <div class="feature-agent-copy">
                <h3>说清你要什么，<br />流水线自己长出来。</h3>
                <p>Agent 会识别数据源、字段口径与业务目标，先生成一份可审阅的方案，再交给工作室继续调整。每一步都能解释，不是黑盒魔法。</p>
              </div>
              <div class="agent-demo">
                <div class="agent-prompt"><span class="prompt-avatar">你</span><p>“把订单按渠道汇总成日报，GMV 不能为负。”</p></div>
                <div class="agent-reply">
                  <span class="reply-avatar"><Sparkles :size="14" /></span>
                  <div>
                    <p>已拆成 6 个节点，并加入 2 条质量规则。主键与金额将强制拦截。</p>
                    <div class="reply-chain"><span>读取</span><i></i><span>过滤</span><i></i><span>聚合</span><i></i><span>质量门</span><i></i><span>写入</span></div>
                  </div>
                </div>
              </div>
            </article>

            <article class="feature-card feature-observability" v-reveal="90">
              <div class="feature-topline"><span><Activity :size="16" /> 全链路观测</span><span class="feature-no">02 / 03</span></div>
              <h3>不是“跑完了”，<br />而是每一行都说得清。</h3>
              <p>从读取、转换到写入，逐节点记录耗时、行数、拦截数和日志。失败时先定位到节点，再决定重试还是回滚。</p>
              <div class="observability-demo">
                <div class="obs-head"><span>ORDER SYNC / #2841</span><span>4.28s</span></div>
                <div class="obs-flow">
                  <div v-for="(name, index) in ['读取', '映射', '清洗', '质量门', '写入']" :key="name" class="obs-node" :class="{ active: index === 3 }">
                    <span><Check v-if="index < 3" :size="12" /><i v-else></i></span><small>{{ name }}</small>
                  </div>
                </div>
                <div class="obs-terminal">
                  <p><span>09:42:11</span> read source <b>· 56,000 rows</b></p>
                  <p><span>09:42:13</span> quality gate <b class="ok">· 98.2 passed</b></p>
                  <p><span>09:42:15</span> sink <b>· 55,364 rows written</b></p>
                </div>
              </div>
            </article>

            <article class="feature-card feature-quality" v-reveal="160">
              <div class="feature-topline"><span><ShieldCheck :size="16" /> 质量与治理</span><span class="feature-no">03 / 03</span></div>
              <div class="quality-layout">
                <div>
                  <h3>脏数据在门口<br />就被拦下来。</h3>
                  <p>空值、重复、范围和口径规则写在流水线里，连同运行记录一起留痕；数据目录展示完整血缘，问题能一路追到源头。</p>
                </div>
                <div class="quality-meter">
                  <div class="meter-ring"><svg viewBox="0 0 120 120"><circle cx="60" cy="60" r="50" class="ring-bg" /><circle cx="60" cy="60" r="50" class="ring-value" /></svg><div><strong>98.8</strong><span>质量均分</span></div></div>
                  <div class="rule-list"><span><Check :size="13" /> 主键唯一 <b>通过</b></span><span><Check :size="13" /> 金额非负 <b>通过</b></span><span><Check :size="13" /> 渠道非空 <b>告警 1</b></span></div>
                </div>
              </div>
            </article>
          </div>
        </div>
      </section>

      <section id="how" class="how-section">
        <div class="landing-container">
          <div class="section-intro how-heading" v-reveal>
            <div>
              <p class="section-index"><span>02</span> 从一句话开始</p>
              <h2>你负责说清目标，<br />其余交给兔南。</h2>
            </div>
            <p>选一个真实场景试试。下面不是静态截图：切换需求，看 Agent 如何重新拆解节点与质量门。</p>
          </div>

          <div class="prompt-workbench" v-reveal="80">
            <div class="prompt-panel">
              <div class="panel-label"><span>告诉兔南你的目标</span><span>01</span></div>
              <div class="prompt-chips">
                <button v-for="preset in demoPromptPresets" :key="preset.label" type="button" :class="{ active: activePrompt === preset.prompt }" @click="choosePrompt(preset.prompt)">{{ preset.label }}</button>
              </div>
              <div class="prompt-box">
                <textarea v-model="activePrompt" rows="5" aria-label="描述数据集成需求" @keydown.ctrl.enter="choosePrompt(activePrompt)"></textarea>
                <div class="prompt-box-foot"><span><kbd>Ctrl</kbd> + <kbd>Enter</kbd> 生成方案</span><button type="button" class="prompt-send" @click="choosePrompt(activePrompt)" :disabled="planning"><LoaderCircle v-if="planning" :size="16" class="spin" /><Sparkles v-else :size="16" /> {{ planning ? '正在理解…' : '让 Agent 拆解' }}</button></div>
              </div>
              <div class="prompt-helper"><ShieldCheck :size="15" /><span>不会直接改生产数据。Agent 只生成草稿，必须由你确认后才会保存与运行。</span></div>
            </div>

            <div class="plan-panel" :class="{ 'is-planning': planning }">
              <div class="panel-label"><span>Agent 生成的执行方案</span><span>02</span></div>
              <template v-if="planning">
                <div class="plan-thinking">
                  <span class="thinking-orb"><Sparkles :size="20" /></span>
                  <strong>正在拆解数据需求…</strong>
                  <p><span>读取数据源结构</span><span>匹配字段口径</span><span>放置质量门</span></p>
                </div>
              </template>
              <template v-else-if="plan">
                <div class="plan-head">
                  <div><span class="plan-status"><Check :size="12" /> 方案已生成</span><h3>{{ plan.name }}</h3></div>
                  <span class="plan-confidence">{{ Math.round(plan.confidence * 100) }}% 可信度</span>
                </div>
                <p class="plan-desc">{{ plan.description }}</p>
                <div class="plan-flow">
                  <template v-for="(item, index) in plan.steps" :key="item.id">
                    <div class="plan-node" :class="`node-${item.type}`">
                      <span><component :is="stepIcon(item.type)" :size="16" /></span>
                      <small>{{ item.name }}</small>
                    </div>
                    <i v-if="index < plan.steps.length - 1" class="plan-connector"></i>
                  </template>
                </div>
                <div class="plan-explain">
                  <div v-for="(line, index) in plan.explanation.slice(0, 3)" :key="line"><span>0{{ index + 1 }}</span><p>{{ line }}</p></div>
                </div>
                <div class="plan-footer">
                  <span><Clock3 :size="15" /> 约 {{ plan.estimated_build_seconds || 24 }} 秒生成 · {{ plan.steps.length }} 个节点 · {{ plan.quality_rules?.length || 0 }} 条质量规则</span>
                  <button class="btn btn-cobalt" type="button" @click="openAgent">在 Agent 中打开 <ArrowUpRight :size="16" /></button>
                </div>
              </template>
            </div>
          </div>
        </div>
      </section>

      <section id="security" class="trust-section">
        <div class="landing-container trust-grid">
          <div class="trust-copy" v-reveal>
            <p class="section-index"><span>03</span> 为认真做数据而设计</p>
            <h2>轻，但不轻率。<br />快，但不失控。</h2>
            <p>兔南把生产意识放进每个交互：草稿与上线分离、变更可追踪、权限按角色隔离、敏感字段可脱敏、每次运行都有完整审计记录。演示版用 SQLite 一键启动，生产可平滑替换为 PostgreSQL 与分布式执行器。</p>
            <div class="trust-links"><span><ArrowUpRight :size="15" /> JWT + 角色权限</span><span><ArrowUpRight :size="15" /> 审计日志</span><span><ArrowUpRight :size="15" /> 数据脱敏节点</span><span><ArrowUpRight :size="15" /> Docker 交付</span></div>
          </div>
          <div class="trust-points" v-reveal="100">
            <div><span>01</span><div><strong>先审阅，再上线</strong><p>Agent 生成的每一条流水线默认进入草稿，不直接触碰生产。</p></div></div>
            <div><span>02</span><div><strong>每一步都有证据</strong><p>运行日志、质量分、输入输出行数和数据血缘一起保存。</p></div></div>
            <div><span>03</span><div><strong>一套界面，两种运行方式</strong><p>GitHub Pages 本地演示与 FastAPI 真后端共用同一套交互。</p></div></div>
          </div>
        </div>
      </section>

      <section class="closing-section">
        <div class="landing-container">
          <div class="closing-card" v-reveal>
            <div class="closing-grid" aria-hidden="true"></div>
            <div class="closing-copy">
              <span class="closing-kicker">READY WHEN YOU ARE</span>
              <h2>下一根脏数据，<br />别让它自己流浪。</h2>
              <p>打开兔南工作台，从第一条流水线开始。无需安装即可体验完整 Pages 演示版。</p>
              <div class="closing-actions">
                <button class="btn btn-signal btn-lg" type="button" @click="router.push('/app')">立即进入工作台 <ArrowUpRight :size="18" /></button>
                <a class="btn btn-ghost-light btn-lg" :href="repoUrl" target="_blank" rel="noreferrer">在 GitHub 查看源码 <Github :size="18" /></a>
              </div>
            </div>
            <div class="closing-art" aria-hidden="true">
              <div class="closing-rabbit">
                <span class="rabbit-ear ear-left"></span><span class="rabbit-ear ear-right"></span>
                <span class="rabbit-head"><i></i><i></i><b></b></span>
              </div>
              <div class="closing-ring ring-one"></div><div class="closing-ring ring-two"></div><div class="closing-ring ring-three"></div>
            </div>
          </div>
        </div>
      </section>
    </main>

    <footer class="landing-footer">
      <div class="landing-container footer-grid">
        <div class="footer-brand"><TunanLogo /><p>把复杂的数据流转，变成清楚、可控、可复用的日常工作。</p></div>
        <div class="footer-col"><strong>产品</strong><a href="#product">产品能力</a><a href="#how">Agent 编排</a><a href="#connectors">连接器</a><RouterLink to="/app">工作台</RouterLink></div>
        <div class="footer-col"><strong>资源</strong><a :href="repoUrl" target="_blank" rel="noreferrer">GitHub 仓库</a><a :href="pagesUrl" target="_blank" rel="noreferrer">在线演示</a><a :href="`${repoUrl}#readme`" target="_blank" rel="noreferrer">部署说明</a></div>
        <div class="footer-col footer-status"><strong>当前版本</strong><span><i></i> Pages 演示版在线</span><small>FastAPI · SQLite · Vue 3<br />v2.0.0 · 2026</small></div>
      </div>
      <div class="landing-container footer-bottom"><span>© 2026 兔南 TUNAN. 为认真做数据的人而造。</span><span>连接 · 编排 · 守门 · 观测</span></div>
    </footer>
  </div>
</template>

<script setup>
import { onBeforeUnmount, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  Activity, ArrowRight, ArrowUpRight, Braces, Check, Clock3, CopyCheck, Database, Filter, Github, HardDriveDownload,
  Layers3, LoaderCircle, Play, ShieldCheck, Sigma, Sparkles, WandSparkles,
} from 'lucide-vue-next'
import TunanLogo from '../components/TunanLogo.vue'
import ConnectorIcon from '../components/ConnectorIcon.vue'
import { createDemoPlan, demoPromptPresets } from '../lib/demo'

const router = useRouter()
const activePrompt = ref(demoPromptPresets[0].prompt)
const plan = ref(createDemoPlan(activePrompt.value))
const planning = ref(false)
let planTimer = null

const repoUrl = import.meta.env.VITE_REPO_URL || 'https://github.com/wine1133/tunan-etl'
const pagesUrl = import.meta.env.VITE_PAGES_URL || 'https://wine1133.github.io/tunan-etl/'

const heroSources = [
  { name: 'MySQL 订单库', meta: '增量 CDC · 18.4M', icon: 'database', color: '#4B72FF' },
  { name: '抖音电商 API', meta: '订单 / 售后', icon: 'api', color: '#FFFFFF' },
  { name: '企业微信客户', meta: '会员标签', icon: 'users', color: '#58C6FF' },
  { name: 'Kafka 行为流', meta: '12.8k 条 / 分钟', icon: 'stream', color: '#A792FF' },
]
const connectorShowcase = [
  { name: 'MySQL', icon: 'database', color: '#2038F5' }, { name: 'PostgreSQL', icon: 'database', color: '#2F6FED' },
  { name: 'Kafka', icon: 'stream', color: '#6B4EFF' }, { name: '飞书', icon: 'sheet', color: '#13A36B' },
  { name: '企业微信', icon: 'users', color: '#16A6D9' }, { name: '抖音电商', icon: 'api', color: '#0D1321' },
  { name: '阿里云 OSS', icon: 'cloud', color: '#FF8A1F' }, { name: '微信支付', icon: 'wallet', color: '#08A85C' },
]

const iconMap = { source: Database, agent_map: Sparkles, filter: Filter, dedupe: CopyCheck, cast: Braces, derive: WandSparkles, aggregate: Sigma, quality: ShieldCheck, sink: HardDriveDownload, sort: Layers3, limit: Layers3, transform: Sparkles }
const stepIcon = (type) => iconMap[type] || Sparkles

function choosePrompt(prompt) {
  activePrompt.value = prompt
  planning.value = true
  plan.value = null
  window.clearTimeout(planTimer)
  planTimer = window.setTimeout(() => {
    plan.value = createDemoPlan(prompt)
    planning.value = false
  }, 760)
}

function openAgent() {
  router.push({ path: '/app/agent', query: { prompt: activePrompt.value } })
}

onBeforeUnmount(() => window.clearTimeout(planTimer))
</script>

<style scoped>
.landing-page { background: var(--paper); color: var(--ink); overflow: hidden; }
.landing-container { width: min(1240px, calc(100% - 48px)); margin: 0 auto; }
.landing-nav { position: sticky; top: 0; z-index: 40; background: rgba(247, 248, 252, .9); backdrop-filter: blur(18px); border-bottom: 1px solid rgba(13, 19, 33, .08); }
.landing-nav-inner { width: min(1240px, calc(100% - 48px)); height: 76px; margin: 0 auto; display: flex; align-items: center; justify-content: space-between; gap: 28px; }
.landing-links { display: flex; align-items: center; gap: 32px; font-size: 14px; font-weight: 590; color: #3C465D; }
.landing-links a { position: relative; padding: 6px 0; }
.landing-links a::after { content: ""; position: absolute; left: 0; right: 100%; bottom: 0; height: 2px; background: var(--cobalt); transition: right .22s ease; }
.landing-links a:hover { color: var(--ink); }
.landing-links a:hover::after { right: 0; }
.landing-nav-actions { display: flex; align-items: center; gap: 14px; }
.nav-release { display: inline-flex; align-items: center; gap: 7px; font-size: 12px; font-weight: 650; color: #3B4660; }
.nav-release i { width: 7px; height: 7px; border-radius: 50%; background: #17A76C; box-shadow: 0 0 0 4px rgba(23, 167, 108, .13); }

.hero-section { position: relative; padding: 72px 0 112px; background: linear-gradient(180deg, #F7F8FC 0%, #EEF2FA 100%); }
.hero-section::before { content: ""; position: absolute; inset: 0; pointer-events: none; background-image: linear-gradient(rgba(32, 56, 245, .045) 1px, transparent 1px), linear-gradient(90deg, rgba(32, 56, 245, .045) 1px, transparent 1px); background-size: 48px 48px; mask-image: linear-gradient(90deg, transparent, #000 25%, #000 82%, transparent); }
.hero-section::after { content: ""; position: absolute; width: 440px; height: 440px; border-radius: 50%; right: -180px; top: -180px; background: radial-gradient(circle, rgba(32, 56, 245, .18), transparent 68%); pointer-events: none; }
.hero-grid { position: relative; z-index: 1; display: grid; grid-template-columns: .95fr 1.05fr; gap: 58px; align-items: center; }
.hero-copy { padding: 24px 0 12px; }
.hero-kicker { display: flex; align-items: center; gap: 12px; margin-bottom: 28px; font-size: 12px; font-weight: 650; color: #4C5770; letter-spacing: .015em; }
.kicker-dot { width: 9px; height: 9px; border-radius: 2px; background: var(--signal); transform: rotate(45deg); }
.kicker-line { width: 34px; height: 1px; background: #B4BDD1; }
.kicker-en { font-family: var(--font-display); font-weight: 600; color: #768198; }
.hero-title { margin: 0; font-size: clamp(54px, 5.6vw, 84px); font-weight: 840; line-height: .98; letter-spacing: -.065em; color: var(--ink); }
.hero-title-indent { display: inline-block; padding-left: .42em; color: var(--cobalt); white-space: nowrap; }
.hero-lead { max-width: 570px; margin: 32px 0 0; font-size: 17px; line-height: 1.86; color: #4A546B; }
.hero-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 13px; margin-top: 34px; }
.play-dot { width: 28px; height: 28px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; background: var(--ink); color: #fff; }
.hero-proof { display: flex; gap: 0; margin-top: 44px; padding-top: 26px; border-top: 1px solid #D4DAE8; }
.hero-proof > div { flex: 1; padding: 0 22px; border-left: 1px solid #D4DAE8; display: flex; flex-direction: column; gap: 3px; }
.hero-proof > div:first-child { padding-left: 0; border-left: 0; }
.hero-proof strong { font-family: var(--font-display); font-size: 22px; line-height: 1.1; letter-spacing: -.03em; color: var(--ink); }
.hero-proof span { font-size: 12px; color: #6C768C; }

.hero-visual { position: relative; padding: 12px 16px 28px 8px; }
.board-corner-label { position: absolute; top: -7px; right: 28px; padding: 5px 11px; background: var(--signal); color: #fff; font-family: var(--font-display); font-size: 10px; font-weight: 700; letter-spacing: .1em; border-radius: 6px; z-index: 4; transform: rotate(2deg); box-shadow: 0 7px 18px rgba(255, 91, 46, .25); }
.hero-board { position: relative; background: var(--ink); color: #fff; border-radius: 28px; padding: 14px; box-shadow: 22px 26px 0 rgba(32, 56, 245, .11), 0 34px 80px rgba(13, 19, 33, .2); overflow: hidden; }
.hero-board::before { content: ""; position: absolute; inset: 0; background-image: linear-gradient(rgba(255, 255, 255, .04) 1px, transparent 1px), linear-gradient(90deg, rgba(255, 255, 255, .04) 1px, transparent 1px); background-size: 34px 34px; pointer-events: none; }
.board-head { position: relative; display: flex; align-items: center; gap: 12px; height: 42px; padding: 0 10px; color: #AAB4CB; font-family: var(--font-display); font-size: 11px; letter-spacing: .02em; }
.board-dots { display: flex; gap: 5px; margin-right: 4px; }
.board-dots i { width: 7px; height: 7px; border-radius: 50%; background: #3B4661; }
.board-dots i:first-child { background: var(--signal); }
.board-live { margin-left: auto; display: inline-flex; align-items: center; gap: 6px; color: #BDF3DD; }
.board-live i { width: 6px; height: 6px; border-radius: 50%; background: #35E29B; box-shadow: 0 0 0 4px rgba(53, 226, 155, .13); animation: livePulse 2.2s ease-in-out infinite; }
.board-stage { position: relative; height: 504px; border-radius: 18px; background: radial-gradient(circle at 52% 46%, rgba(32, 56, 245, .2), transparent 42%), rgba(255, 255, 255, .018); border: 1px solid rgba(255, 255, 255, .07); overflow: hidden; }
.board-lines { position: absolute; inset: 0; width: 100%; height: 100%; }
.board-lines path { fill: none; stroke: rgba(103, 130, 255, .65); stroke-width: 1.6; stroke-dasharray: 5 7; animation: dashFlow 8s linear infinite; }
.board-lines .line-dim { stroke: rgba(255, 255, 255, .16); }
.board-lines .line-orange { stroke: rgba(255, 111, 68, .85); stroke-width: 2; }
.board-lines .line-branch { stroke: rgba(255, 255, 255, .18); }
.source-stack { position: absolute; left: 16px; top: 44px; width: 148px; display: flex; flex-direction: column; gap: 17px; z-index: 2; }
.hero-source { display: flex; align-items: center; gap: 9px; min-height: 62px; padding: 10px 9px; border-radius: 13px; background: rgba(255, 255, 255, .055); border: 1px solid rgba(255, 255, 255, .11); backdrop-filter: blur(10px); position: relative; }
.hero-source :deep(.connector-icon) { width: 31px; height: 31px; border-radius: 9px; flex: 0 0 auto; background: rgba(255, 255, 255, .1) !important; color: currentColor !important; }
.hero-source:nth-child(1) :deep(.connector-icon) { color: #7D96FF !important; }
.hero-source:nth-child(2) :deep(.connector-icon) { color: #fff !important; }
.hero-source:nth-child(3) :deep(.connector-icon) { color: #63CFFF !important; }
.hero-source:nth-child(4) :deep(.connector-icon) { color: #B2A2FF !important; }
.hero-source > span:nth-child(2) { min-width: 0; display: flex; flex-direction: column; gap: 2px; }
.hero-source strong { font-size: 11px; font-weight: 650; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.hero-source small { font-size: 9px; color: #8F9BB6; white-space: nowrap; }
.source-state { position: absolute; right: 7px; top: 7px; width: 5px; height: 5px; border-radius: 50%; background: #35E29B; }
.source-4 .source-state { background: #FFB34D; }

.agent-core { position: absolute; z-index: 3; left: 41%; top: 42%; width: 186px; padding: 14px; border-radius: 18px; background: linear-gradient(145deg, #2642FF, #1B30D4); box-shadow: 0 20px 45px rgba(13, 24, 110, .55), inset 0 1px rgba(255, 255, 255, .26); transform: translateY(-50%); }
.agent-core::before { content: ""; position: absolute; inset: -1px; border-radius: inherit; border: 1px solid rgba(255, 255, 255, .28); pointer-events: none; }
.agent-core-top { display: flex; align-items: center; gap: 8px; }
.agent-orb { width: 31px; height: 31px; border-radius: 10px; display: inline-flex; align-items: center; justify-content: center; background: #fff; color: var(--cobalt); flex: 0 0 auto; }
.agent-core-top > span:nth-child(2) { display: flex; flex-direction: column; min-width: 0; }
.agent-core-top small { font-family: var(--font-display); font-size: 7px; letter-spacing: .08em; color: #C5CEFF; }
.agent-core-top strong { font-size: 12px; white-space: nowrap; }
.agent-live-dot { margin-left: auto; width: 6px; height: 6px; border-radius: 50%; background: #FF8A5B; box-shadow: 0 0 0 4px rgba(255, 138, 91, .17); }
.agent-message { display: flex; align-items: center; gap: 7px; margin-top: 12px; padding: 8px 9px; border-radius: 9px; background: rgba(8, 16, 72, .35); font-size: 9px; color: #DCE2FF; }
.agent-typing { display: inline-flex; gap: 2px; flex: 0 0 auto; }
.agent-typing i { width: 3px; height: 3px; border-radius: 50%; background: #fff; animation: typing 1.2s ease-in-out infinite; }
.agent-typing i:nth-child(2) { animation-delay: .15s; }
.agent-typing i:nth-child(3) { animation-delay: .3s; }
.agent-checks { display: flex; flex-direction: column; gap: 5px; margin-top: 10px; font-size: 9px; color: #E1E6FF; }
.agent-checks span { display: flex; align-items: center; gap: 5px; }
.agent-progress { height: 4px; border-radius: 99px; background: rgba(255, 255, 255, .2); margin-top: 11px; overflow: hidden; }
.agent-progress i { display: block; width: 68%; height: 100%; border-radius: inherit; background: #fff; animation: progressSweep 3.4s ease-in-out infinite alternate; }

.target-card { position: absolute; z-index: 3; right: 12px; top: 38%; width: 152px; padding: 13px; border-radius: 16px; background: #F8FAFF; color: var(--ink); border: 1px solid #fff; box-shadow: 0 18px 34px rgba(0, 0, 0, .26); }
.target-head { display: flex; align-items: center; gap: 8px; padding-bottom: 10px; border-bottom: 1px solid #DDE3F1; }
.target-icon { width: 31px; height: 31px; border-radius: 9px; display: inline-flex; align-items: center; justify-content: center; background: #E7EBFF; color: var(--cobalt); flex: 0 0 auto; }
.target-head > span:last-child { min-width: 0; display: flex; flex-direction: column; }
.target-head small { font-size: 8px; color: #7C879F; }
.target-head strong { font-family: var(--font-display); font-size: 9px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.target-stat { display: flex; justify-content: space-between; align-items: center; margin-top: 9px; }
.target-stat span { font-size: 9px; color: #7A859D; }
.target-stat strong { font-family: var(--font-display); font-size: 13px; }
.target-status { display: flex; align-items: center; gap: 5px; margin-top: 11px; padding: 6px 7px; border-radius: 7px; background: #E9F8F0; color: #107B4C; font-size: 8px; font-weight: 650; }

.board-toast { position: absolute; z-index: 4; display: flex; align-items: center; gap: 8px; border-radius: 12px; padding: 9px 11px; color: var(--ink); box-shadow: 0 14px 32px rgba(0, 0, 0, .24); }
.board-toast > span { width: 25px; height: 25px; border-radius: 8px; display: inline-flex; align-items: center; justify-content: center; flex: 0 0 auto; }
.board-toast div { display: flex; flex-direction: column; gap: 1px; }
.board-toast small { font-size: 8px; color: #778097; }
.board-toast strong { font-size: 9px; }
.toast-success { left: 21%; bottom: 28px; background: #F8FAFF; }
.toast-success > span { background: #E6F8EF; color: #11935C; }
.toast-advice { right: 20px; top: 28px; background: #FFF5EF; transform: rotate(1.5deg); }
.toast-advice > span { background: #FFE2D4; color: var(--signal); }
.flow-packet { position: absolute; z-index: 4; width: 8px; height: 8px; border-radius: 50%; background: #fff; box-shadow: 0 0 0 5px rgba(255, 255, 255, .14), 0 0 18px #7A95FF; pointer-events: none; }
.packet-a { left: 24%; top: 39%; animation: packetA 3.5s ease-in-out infinite; }
.packet-b { left: 24%; top: 65%; animation: packetB 4.1s .7s ease-in-out infinite; }
.packet-c { left: 68%; top: 49%; background: #FF8B60; box-shadow: 0 0 0 5px rgba(255, 139, 96, .16), 0 0 18px #FF8B60; animation: packetC 3s .2s ease-in-out infinite; }
.board-foot { position: relative; display: flex; align-items: center; gap: 18px; min-height: 36px; padding: 0 10px; color: #8D99B4; font-size: 9px; }
.board-foot span { display: inline-flex; align-items: center; gap: 5px; }
.board-foot span:first-child { color: #C7EFE0; }
.board-foot i { width: 5px; height: 5px; border-radius: 50%; background: #35E29B; }
.board-foot span:last-child { margin-left: auto; }
.board-rail { position: absolute; font-family: var(--font-display); font-size: 9px; color: #8993A9; display: flex; align-items: center; gap: 7px; letter-spacing: .06em; }
.rail-left { left: -19px; top: 28%; writing-mode: vertical-rl; transform: rotate(180deg); }
.rail-left i { width: 1px; height: 28px; background: #C1C9D9; }
.rail-bottom { right: 36px; bottom: 6px; }
.rail-bottom i { width: 24px; height: 1px; background: #C1C9D9; }

.connector-strip { background: #fff; border-top: 1px solid #DFE4EF; border-bottom: 1px solid #DFE4EF; padding: 22px 0; }
.connector-strip-inner { display: flex; align-items: center; gap: 28px; }
.connector-strip-inner > p { flex: 0 0 auto; margin: 0; font-size: 12px; font-weight: 600; color: #6F7990; }
.connector-list { flex: 1; display: flex; flex-wrap: wrap; align-items: center; gap: 12px 26px; }
.connector-word { display: inline-flex; align-items: center; gap: 7px; font-family: var(--font-display); font-size: 13px; font-weight: 650; color: #2D374E; white-space: nowrap; }
.connector-word :deep(.connector-icon) { width: 26px; height: 26px; border-radius: 8px; }
.connector-more { display: inline-flex; align-items: center; gap: 5px; flex: 0 0 auto; font-size: 12px; font-weight: 650; color: var(--cobalt); }

.product-section { padding: 124px 0 132px; background: var(--paper); }
.section-intro h2 { margin: 16px 0 0; font-size: clamp(38px, 4.4vw, 60px); line-height: 1.12; letter-spacing: -.045em; font-weight: 780; }
.section-index { display: flex; align-items: center; gap: 10px; margin: 0; font-size: 12px; font-weight: 670; color: #58637A; }
.section-index span { display: inline-flex; align-items: center; justify-content: center; width: 30px; height: 21px; border-radius: 99px; background: var(--cobalt); color: #fff; font-family: var(--font-display); font-size: 10px; font-weight: 650; }
.split-intro { display: grid; grid-template-columns: 1.15fr .85fr; gap: 90px; align-items: end; margin-bottom: 56px; }
.intro-side > p { margin: 0; font-size: 16px; line-height: 1.85; color: #566077; }
.intro-chips { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 22px; }
.intro-chips span { padding: 7px 12px; border: 1px solid #D5DBE9; border-radius: 99px; font-size: 12px; font-weight: 580; background: #fff; }
.feature-grid { display: grid; grid-template-columns: 1.18fr .82fr; grid-template-rows: 1fr 1fr; gap: 20px; }
.feature-card { position: relative; border-radius: 28px; padding: 32px; overflow: hidden; }
.feature-topline { display: flex; align-items: center; justify-content: space-between; gap: 16px; font-family: var(--font-display); font-size: 11px; font-weight: 650; letter-spacing: .04em; }
.feature-topline > span:first-child { display: inline-flex; align-items: center; gap: 7px; }
.feature-no { opacity: .38; }
.feature-card h3 { margin: 22px 0 12px; font-size: clamp(28px, 2.8vw, 40px); line-height: 1.16; letter-spacing: -.035em; font-weight: 720; }
.feature-card > p, .feature-agent-copy p, .quality-layout p { margin: 0; font-size: 14px; line-height: 1.8; }
.feature-agent { grid-row: 1 / span 2; min-height: 690px; display: flex; flex-direction: column; background: linear-gradient(150deg, #2440FF 0%, #1831DA 55%, #1124A9 100%); color: #fff; }
.feature-agent::before { content: ""; position: absolute; width: 380px; height: 380px; border: 1px solid rgba(255, 255, 255, .16); border-radius: 50%; right: -180px; top: -160px; box-shadow: 0 0 0 52px rgba(255, 255, 255, .035), 0 0 0 104px rgba(255, 255, 255, .025); }
.feature-agent-copy { position: relative; max-width: 480px; }
.feature-agent-copy p { color: #D7DEFF; }
.feature-agent .feature-topline { color: #DCE2FF; }
.agent-demo { position: relative; margin-top: auto; padding-top: 34px; }
.agent-prompt { display: flex; align-items: flex-start; gap: 10px; padding: 12px 14px; border-radius: 14px; background: rgba(7, 14, 69, .38); width: 84%; margin-left: auto; }
.prompt-avatar, .reply-avatar { width: 28px; height: 28px; border-radius: 9px; display: inline-flex; align-items: center; justify-content: center; flex: 0 0 auto; font-size: 11px; font-weight: 700; }
.prompt-avatar { background: rgba(255, 255, 255, .17); }
.agent-prompt p { margin: 0; font-size: 13px; line-height: 1.65; color: #fff; }
.agent-reply { display: flex; gap: 10px; margin-top: 11px; padding: 15px; border-radius: 16px; background: #fff; color: var(--ink); width: 92%; box-shadow: 0 20px 40px rgba(8, 17, 70, .25); }
.reply-avatar { background: #E8ECFF; color: var(--cobalt); }
.agent-reply > div { min-width: 0; }
.agent-reply p { margin: 0; font-size: 12px; line-height: 1.65; color: #414C64; }
.reply-chain { display: flex; align-items: center; gap: 6px; margin-top: 12px; flex-wrap: wrap; }
.reply-chain span { padding: 4px 7px; border-radius: 6px; background: #F1F4FC; font-size: 10px; font-weight: 620; color: #354058; }
.reply-chain i { width: 10px; height: 1px; background: #C9D0E1; }
.feature-observability { background: var(--ink); color: #fff; }
.feature-observability > p { color: #A8B2C8; }
.feature-observability h3 { font-size: clamp(24px, 2.3vw, 32px); margin-top: 16px; }
.observability-demo { margin-top: 24px; padding: 16px; border-radius: 16px; background: rgba(255, 255, 255, .055); border: 1px solid rgba(255, 255, 255, .1); }
.obs-head { display: flex; justify-content: space-between; font-family: var(--font-display); font-size: 10px; color: #929EB8; }
.obs-head span:last-child { color: #fff; }
.obs-flow { display: flex; align-items: center; justify-content: space-between; gap: 4px; margin: 16px 0 13px; }
.obs-node { position: relative; flex: 1; display: flex; flex-direction: column; align-items: center; gap: 6px; font-size: 9px; color: #9FAAC2; }
.obs-node:not(:last-child)::after { content: ""; position: absolute; left: calc(50% + 14px); right: calc(-50% + 14px); top: 11px; height: 1px; background: rgba(255, 255, 255, .16); }
.obs-node > span { width: 24px; height: 24px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; background: #1C2539; border: 1px solid #3C4965; color: #48DDA2; z-index: 1; }
.obs-node.active > span { background: var(--signal); border-color: var(--signal); color: #fff; box-shadow: 0 0 0 5px rgba(255, 91, 46, .18); }
.obs-node.active > span i { width: 6px; height: 6px; border-radius: 50%; background: #fff; animation: livePulse 1.4s infinite; }
.obs-node.active small { color: #fff; }
.obs-terminal { padding: 10px 11px; border-radius: 9px; background: #080D19; font-family: var(--font-display); font-size: 9px; color: #75819B; }
.obs-terminal p { margin: 0; display: flex; gap: 8px; }
.obs-terminal p + p { margin-top: 5px; }
.obs-terminal span { color: #4D5B77; }
.obs-terminal b { color: #C6D0E5; font-weight: 500; }
.obs-terminal b.ok { color: #42D89D; }
.feature-quality { background: #fff; border: 1px solid #D9DFEC; }
.feature-quality h3 { font-size: clamp(24px, 2.3vw, 32px); }
.quality-layout { display: grid; grid-template-columns: .85fr 1.15fr; gap: 22px; align-items: center; height: calc(100% - 38px); }
.quality-layout p { color: #657088; font-size: 13px; }
.quality-meter { padding: 15px; border-radius: 18px; background: #F5F7FC; border: 1px solid #E0E5F0; }
.meter-ring { position: relative; width: 116px; height: 116px; margin: 0 auto 10px; }
.meter-ring svg { width: 100%; height: 100%; transform: rotate(-90deg); }
.meter-ring circle { fill: none; stroke-width: 9; }
.ring-bg { stroke: #DDE3F1; }
.ring-value { stroke: var(--cobalt); stroke-linecap: round; stroke-dasharray: 314; stroke-dashoffset: 16; }
.meter-ring > div { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; }
.meter-ring strong { font-family: var(--font-display); font-size: 25px; line-height: 1; letter-spacing: -.04em; }
.meter-ring span { margin-top: 4px; font-size: 9px; color: #79849B; }
.rule-list { display: flex; flex-direction: column; gap: 5px; }
.rule-list span { display: flex; align-items: center; gap: 5px; font-size: 9px; color: #5B667E; }
.rule-list b { margin-left: auto; color: #118B58; font-weight: 650; }
.rule-list span:last-child b { color: #B26016; }

.how-section { padding: 122px 0 128px; background: #E9EDF8; position: relative; overflow: hidden; }
.how-section::before { content: ""; position: absolute; inset: 0; background-image: linear-gradient(rgba(32, 56, 245, .055) 1px, transparent 1px), linear-gradient(90deg, rgba(32, 56, 245, .055) 1px, transparent 1px); background-size: 54px 54px; mask-image: linear-gradient(180deg, #000, transparent 95%); pointer-events: none; }
.how-section .landing-container { position: relative; }
.how-heading { display: grid; grid-template-columns: 1.1fr .9fr; gap: 90px; align-items: end; margin-bottom: 48px; }
.how-heading > p { margin: 0 0 6px; font-size: 16px; line-height: 1.8; color: #515D76; }
.prompt-workbench { display: grid; grid-template-columns: .88fr 1.12fr; gap: 18px; align-items: stretch; }
.prompt-panel, .plan-panel { border-radius: 26px; padding: 26px; min-height: 520px; display: flex; flex-direction: column; }
.prompt-panel { background: var(--ink); color: #fff; box-shadow: 0 24px 50px rgba(13, 19, 33, .16); }
.plan-panel { background: #fff; color: var(--ink); border: 1px solid #D6DDEC; box-shadow: 0 18px 44px rgba(45, 58, 94, .08); }
.panel-label { display: flex; align-items: center; justify-content: space-between; font-size: 11px; font-weight: 650; color: #8E9AB4; }
.panel-label span:last-child { font-family: var(--font-display); opacity: .55; }
.prompt-chips { display: flex; flex-wrap: wrap; gap: 7px; margin-top: 22px; }
.prompt-chips button { border: 1px solid rgba(255, 255, 255, .15); background: rgba(255, 255, 255, .05); color: #C7CFE1; border-radius: 99px; padding: 7px 11px; font-size: 11px; cursor: pointer; transition: all .18s ease; }
.prompt-chips button:hover { border-color: rgba(255, 255, 255, .35); color: #fff; }
.prompt-chips button.active { background: var(--signal); border-color: var(--signal); color: #fff; }
.prompt-box { margin-top: 18px; border-radius: 16px; border: 1px solid rgba(255, 255, 255, .16); background: rgba(255, 255, 255, .055); overflow: hidden; }
.prompt-box textarea { width: 100%; min-height: 158px; padding: 16px; border: 0; background: transparent; color: #F5F7FF; font-size: 14px; line-height: 1.75; outline: none; resize: vertical; }
.prompt-box-foot { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 10px 10px 10px 16px; border-top: 1px solid rgba(255, 255, 255, .1); font-size: 10px; color: #8591AD; }
.prompt-box-foot kbd { padding: 2px 5px; border-radius: 4px; background: rgba(255, 255, 255, .1); font-family: var(--font-display); }
.prompt-send { display: inline-flex; align-items: center; gap: 6px; padding: 9px 13px; border-radius: 9px; background: #fff; color: var(--ink); font-weight: 650; font-size: 11px; cursor: pointer; }
.prompt-send:disabled { opacity: .7; cursor: wait; }
.prompt-helper { display: flex; align-items: flex-start; gap: 8px; margin-top: auto; padding-top: 22px; color: #8995AF; font-size: 11px; line-height: 1.65; }
.prompt-helper svg { flex: 0 0 auto; margin-top: 2px; color: #5FD9AA; }
.plan-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 20px; margin-top: 24px; }
.plan-status { display: inline-flex; align-items: center; gap: 5px; color: #108A58; font-size: 10px; font-weight: 650; }
.plan-head h3 { margin: 7px 0 0; font-size: 27px; line-height: 1.2; letter-spacing: -.035em; }
.plan-confidence { flex: 0 0 auto; padding: 6px 9px; border-radius: 99px; background: #E9F8F0; color: #0F8052; font-family: var(--font-display); font-size: 10px; font-weight: 650; }
.plan-desc { margin: 11px 0 0; font-size: 13px; line-height: 1.7; color: #68738A; }
.plan-flow { display: flex; align-items: stretch; gap: 0; margin-top: 24px; padding: 17px 12px; border-radius: 16px; background: #F4F6FB; border: 1px solid #E0E5F0; overflow-x: auto; }
.plan-node { flex: 0 0 82px; display: flex; flex-direction: column; align-items: center; gap: 7px; text-align: center; }
.plan-node > span { width: 34px; height: 34px; border-radius: 11px; display: inline-flex; align-items: center; justify-content: center; background: #fff; color: #58647D; border: 1px solid #D9DFEC; box-shadow: 0 4px 10px rgba(33, 45, 80, .05); }
.plan-node small { font-size: 9px; line-height: 1.35; color: #566179; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.plan-node.node-source > span, .plan-node.node-sink > span { background: var(--cobalt); border-color: var(--cobalt); color: #fff; }
.plan-node.node-agent_map > span, .plan-node.node-quality > span { background: #FFF0E9; border-color: #FFD4C2; color: var(--signal); }
.plan-connector { flex: 1 1 14px; min-width: 14px; height: 1px; margin-top: 17px; background: repeating-linear-gradient(90deg, #B8C1D4 0 3px, transparent 3px 6px); }
.plan-explain { display: flex; flex-direction: column; gap: 8px; margin-top: 18px; }
.plan-explain > div { display: flex; gap: 9px; align-items: flex-start; }
.plan-explain span { flex: 0 0 auto; width: 21px; height: 21px; border-radius: 7px; display: inline-flex; align-items: center; justify-content: center; background: #EDF0F8; color: #6C7890; font-family: var(--font-display); font-size: 8px; font-weight: 650; }
.plan-explain p { margin: 1px 0 0; font-size: 12px; line-height: 1.6; color: #4F5B73; }
.plan-footer { display: flex; align-items: center; justify-content: space-between; gap: 14px; margin-top: auto; padding-top: 20px; }
.plan-footer > span { display: inline-flex; align-items: center; gap: 6px; font-size: 10px; color: #738097; }
.plan-thinking { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; }
.thinking-orb { width: 56px; height: 56px; border-radius: 18px; display: inline-flex; align-items: center; justify-content: center; background: var(--cobalt); color: #fff; box-shadow: 0 0 0 10px rgba(32, 56, 245, .09); animation: orbFloat 2s ease-in-out infinite; }
.plan-thinking strong { margin-top: 27px; font-size: 18px; }
.plan-thinking p { display: flex; gap: 7px; margin: 14px 0 0; flex-wrap: wrap; justify-content: center; }
.plan-thinking p span { padding: 5px 8px; border-radius: 99px; background: #F1F4FA; font-size: 10px; color: #738097; }
.is-planning .plan-flow { display: none; }

.trust-section { padding: 120px 0; background: #fff; }
.trust-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 96px; align-items: center; }
.trust-copy h2 { margin: 18px 0 22px; font-size: clamp(40px, 4.4vw, 60px); line-height: 1.1; letter-spacing: -.05em; }
.trust-copy > p { max-width: 570px; margin: 0; color: #5A657C; font-size: 15px; line-height: 1.9; }
.trust-links { display: flex; flex-wrap: wrap; gap: 9px; margin-top: 26px; }
.trust-links span { display: inline-flex; align-items: center; gap: 5px; padding: 8px 11px; border: 1px solid #D9DFEC; border-radius: 9px; font-size: 11px; font-weight: 630; color: #37435B; background: #FBFCFE; }
.trust-points { border-top: 1px solid #DCE2EF; }
.trust-points > div { display: grid; grid-template-columns: 50px 1fr; gap: 16px; padding: 24px 0; border-bottom: 1px solid #DCE2EF; }
.trust-points > div > span { font-family: var(--font-display); font-size: 11px; font-weight: 650; color: var(--cobalt); padding-top: 4px; }
.trust-points strong { font-size: 18px; letter-spacing: -.02em; }
.trust-points p { margin: 6px 0 0; color: #69748B; font-size: 13px; line-height: 1.7; }

.closing-section { padding: 0 0 104px; background: #fff; }
.closing-card { position: relative; min-height: 430px; border-radius: 32px; padding: 58px; display: flex; align-items: center; background: linear-gradient(130deg, #1327C7 0%, #2038F5 52%, #0F1F96 100%); color: #fff; overflow: hidden; }
.closing-grid { position: absolute; inset: 0; background-image: linear-gradient(rgba(255, 255, 255, .08) 1px, transparent 1px), linear-gradient(90deg, rgba(255, 255, 255, .08) 1px, transparent 1px); background-size: 44px 44px; mask-image: linear-gradient(90deg, transparent, #000 50%, #000); }
.closing-copy { position: relative; z-index: 2; max-width: 690px; }
.closing-kicker { font-family: var(--font-display); font-size: 11px; font-weight: 650; letter-spacing: .14em; color: #BFC9FF; }
.closing-copy h2 { margin: 16px 0 18px; font-size: clamp(42px, 5.4vw, 68px); line-height: 1.04; letter-spacing: -.055em; font-weight: 800; }
.closing-copy p { max-width: 520px; margin: 0; color: #D6DDFF; font-size: 15px; line-height: 1.8; }
.closing-actions { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 28px; }
.closing-art { position: absolute; right: 7%; top: 50%; width: 250px; height: 250px; transform: translateY(-50%); }
.closing-ring { position: absolute; border-radius: 50%; border: 1px solid rgba(255, 255, 255, .23); }
.ring-one { inset: 0; }
.ring-two { inset: 28px; border-style: dashed; animation: slowSpin 24s linear infinite; }
.ring-three { inset: 62px; }
.closing-rabbit { position: absolute; inset: 58px; z-index: 2; }
.rabbit-ear { position: absolute; top: -20px; width: 36px; height: 86px; border-radius: 50% 50% 24% 24%; background: #fff; }
.ear-left { left: 25px; transform: rotate(-14deg); }
.ear-right { right: 25px; transform: rotate(14deg); }
.rabbit-head { position: absolute; left: 16px; right: 16px; bottom: 4px; height: 92px; border-radius: 48% 48% 44% 44%; background: #fff; box-shadow: 0 16px 30px rgba(4, 12, 68, .28); }
.rabbit-head i { position: absolute; top: 35px; width: 9px; height: 12px; border-radius: 50%; background: var(--ink); }
.rabbit-head i:first-child { left: 27px; }
.rabbit-head i:nth-child(2) { right: 27px; }
.rabbit-head b { position: absolute; left: 50%; top: 54px; width: 12px; height: 8px; border-radius: 50%; background: var(--signal); transform: translateX(-50%); }

.landing-footer { background: var(--ink); color: #fff; padding: 64px 0 24px; }
.footer-grid { display: grid; grid-template-columns: 1.6fr .7fr .7fr .9fr; gap: 48px; padding-bottom: 44px; border-bottom: 1px solid rgba(255, 255, 255, .11); }
.footer-brand p { max-width: 320px; margin: 18px 0 0; color: #8F9AB2; font-size: 13px; line-height: 1.75; }
.footer-col { display: flex; flex-direction: column; gap: 10px; }
.footer-col strong { margin-bottom: 7px; font-size: 12px; color: #fff; }
.footer-col a, .footer-col span, .footer-col small { color: #8E9AB2; font-size: 12px; transition: color .18s ease; }
.footer-col a:hover { color: #fff; }
.footer-status span { display: inline-flex; align-items: center; gap: 6px; color: #9BE7C7; }
.footer-status span i { width: 6px; height: 6px; border-radius: 50%; background: #35E29B; }
.footer-status small { color: #6E7A94; line-height: 1.7; }
.footer-bottom { display: flex; justify-content: space-between; gap: 20px; padding-top: 22px; color: #6F7B95; font-size: 11px; }
.landing-page :deep(.brand-lockup) { flex: 0 0 auto; }
.landing-page .btn-sm { min-height: 38px; padding: 0 14px; font-size: 13px; border-radius: 10px; }
.landing-page .btn-lg { min-height: 52px; padding: 0 21px; border-radius: 13px; font-size: 14px; }
.landing-page .btn-ink { background: var(--ink); color: #fff; }
.landing-page .btn-ink:hover { background: var(--cobalt); }
.landing-page .btn-cobalt { background: var(--cobalt); color: #fff; box-shadow: 0 10px 24px rgba(32, 56, 245, .23); }
.landing-page .btn-cobalt:hover { background: var(--cobalt-deep); transform: translateY(-1px); }
.landing-page .btn-signal { background: var(--signal); color: #fff; box-shadow: 0 12px 26px rgba(255, 91, 46, .3); }
.landing-page .btn-signal:hover { background: #E94A1C; transform: translateY(-1px); }
.landing-page .btn-ghost { background: rgba(255, 255, 255, .65); border-color: #D2D9E8; color: var(--ink); }
.landing-page .btn-ghost:hover { background: #fff; border-color: #B7C1D7; }
.landing-page .btn-ghost-light { background: rgba(255, 255, 255, .1); border-color: rgba(255, 255, 255, .24); color: #fff; }
.landing-page .btn-ghost-light:hover { background: rgba(255, 255, 255, .18); }

@keyframes livePulse { 0%, 100% { opacity: 1; transform: scale(1); } 50% { opacity: .55; transform: scale(.78); } }
@keyframes dashFlow { to { stroke-dashoffset: -96; } }
@keyframes typing { 0%, 60%, 100% { opacity: .35; transform: translateY(0); } 30% { opacity: 1; transform: translateY(-2px); } }
@keyframes progressSweep { from { width: 35%; } to { width: 84%; } }
@keyframes packetA { 0% { transform: translate(0, 0); opacity: 0; } 18% { opacity: 1; } 100% { transform: translate(190px, 58px); opacity: 0; } }
@keyframes packetB { 0% { transform: translate(0, 0); opacity: 0; } 18% { opacity: 1; } 100% { transform: translate(182px, -54px); opacity: 0; } }
@keyframes packetC { 0% { transform: translate(0, 0); opacity: 0; } 18% { opacity: 1; } 100% { transform: translate(112px, 0); opacity: 0; } }
@keyframes orbFloat { 0%, 100% { transform: translateY(0) rotate(-2deg); } 50% { transform: translateY(-6px) rotate(2deg); } }
@keyframes slowSpin { to { transform: rotate(360deg); } }

@media (max-width: 1120px) {
  .landing-links { gap: 20px; }
  .hero-grid { gap: 34px; }
  .source-stack { width: 136px; }
  .agent-core { left: 39%; width: 176px; }
  .target-card { width: 140px; }
  .feature-grid { grid-template-columns: 1fr 1fr; }
  .feature-agent { grid-row: auto; grid-column: 1 / -1; min-height: 560px; }
  .quality-layout { grid-template-columns: 1fr; }
}
@media (max-width: 960px) {
  .landing-links { display: none; }
  .hero-grid, .split-intro, .how-heading, .trust-grid { grid-template-columns: 1fr; gap: 44px; }
  .hero-lead { max-width: 640px; }
  .hero-visual { max-width: 690px; width: 100%; margin: 0 auto; }
  .split-intro, .how-heading { align-items: start; }
  .feature-grid { grid-template-columns: 1fr; }
  .feature-agent { min-height: 620px; }
  .prompt-workbench { grid-template-columns: 1fr; }
  .prompt-panel, .plan-panel { min-height: auto; }
  .prompt-panel { min-height: 460px; }
  .trust-grid { gap: 50px; }
  .closing-art { opacity: .45; right: -30px; }
  .footer-grid { grid-template-columns: 1.4fr 1fr 1fr; }
  .footer-status { grid-column: 2 / -1; }
}
@media (max-width: 700px) {
  .landing-container, .landing-nav-inner { width: min(100% - 30px, 600px); }
  .landing-nav-inner { height: 66px; }
  .nav-release { display: none; }
  .hero-section { padding: 42px 0 70px; }
  .hero-kicker { margin-bottom: 22px; gap: 8px; font-size: 10px; }
  .kicker-line, .kicker-en { display: none; }
  .hero-title { font-size: clamp(52px, 16vw, 72px); }
  .hero-title-indent { padding-left: .35em; }
  .hero-lead { margin-top: 24px; font-size: 15px; line-height: 1.78; }
  .hero-actions { align-items: stretch; flex-direction: column; }
  .hero-actions .btn { width: 100%; }
  .hero-proof { gap: 12px; flex-wrap: wrap; margin-top: 32px; }
  .hero-proof > div { min-width: 28%; padding: 0 12px; }
  .hero-proof > div:first-child { padding-left: 0; }
  .hero-proof span { font-size: 10px; }
  .hero-visual { padding: 4px 0 22px; }
  .hero-board { padding: 8px; border-radius: 22px; box-shadow: 10px 14px 0 rgba(32, 56, 245, .11); }
  .board-head { height: 36px; padding: 0 5px; font-size: 9px; gap: 7px; }
  .board-dots { display: none; }
  .board-stage { height: 440px; }
  .source-stack { left: 8px; top: 24px; width: 114px; gap: 10px; }
  .hero-source { min-height: 56px; padding: 7px 6px; gap: 6px; }
  .hero-source strong { font-size: 9px; }
  .hero-source small { display: none; }
  .hero-source :deep(.connector-icon) { width: 26px; height: 26px; }
  .source-state { display: none; }
  .agent-core { left: 34%; top: 45%; width: 152px; padding: 11px; }
  .agent-core-top strong { font-size: 10px; }
  .agent-orb { width: 26px; height: 26px; }
  .agent-checks { font-size: 8px; }
  .target-card { right: 6px; width: 126px; padding: 10px; top: 36%; }
  .target-head strong { font-size: 8px; }
  .target-head { gap: 5px; }
  .board-toast { display: none; }
  .board-rail { display: none; }
  .board-foot { gap: 10px; font-size: 8px; }
  .board-foot span:last-child { display: none; }
  .connector-strip-inner { align-items: flex-start; gap: 13px; flex-direction: column; }
  .connector-list { gap: 10px 15px; }
  .connector-word { font-size: 11px; }
  .product-section, .how-section, .trust-section { padding: 78px 0; }
  .section-intro h2, .trust-copy h2 { font-size: 37px; }
  .intro-side > p, .how-heading > p { font-size: 14px; }
  .feature-card { padding: 24px; border-radius: 22px; }
  .feature-agent { min-height: 580px; }
  .feature-card h3 { font-size: 28px; }
  .quality-layout { grid-template-columns: 1fr; }
  .prompt-panel, .plan-panel { padding: 20px; border-radius: 22px; }
  .prompt-panel { min-height: 440px; }
  .plan-head { flex-direction: column; gap: 10px; }
  .plan-footer { align-items: flex-start; flex-direction: column; }
  .plan-footer .btn { width: 100%; }
  .trust-points > div { grid-template-columns: 34px 1fr; }
  .closing-section { padding-bottom: 72px; }
  .closing-card { padding: 34px 24px; border-radius: 24px; min-height: 460px; }
  .closing-art { width: 190px; height: 190px; right: -42px; bottom: -20px; top: auto; transform: none; opacity: .3; }
  .closing-actions { flex-direction: column; align-items: stretch; }
  .footer-grid { grid-template-columns: 1fr 1fr; gap: 28px; }
  .footer-brand { grid-column: 1 / -1; }
  .footer-status { grid-column: 1 / -1; }
  .footer-bottom { flex-direction: column; gap: 6px; }
}
@media (prefers-reduced-motion: reduce) {
  .board-lines path, .board-live i, .agent-typing i, .agent-progress i, .flow-packet, .ring-two, .thinking-orb { animation: none !important; }
}
</style>
