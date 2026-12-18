<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft, ArrowRight, Check, KeyRound, LoaderCircle, ShieldCheck, UserRound } from 'lucide-vue-next'
import BrandMark from '../components/BrandMark.vue'
import { api } from '../lib/api'
import { setUser } from '../lib/auth'

const route = useRoute()
const router = useRouter()
const mode = ref('login')
const loading = ref(false)
const error = ref('')
const form = reactive({ username: '', password: '', nickname: '' })

const demoAccounts = [
  { label: '管理员', username: 'admin', password: 'admin123', role: '运行总览 + 全部工作台' },
  { label: '研究员', username: 'researcher', password: 'research123', role: '问答 + 图谱 + 专题研究' },
]

function fillDemo(account) {
  form.username = account.username
  form.password = account.password
  error.value = ''
}

function switchMode(next) {
  mode.value = next
  error.value = ''
}

async function submit() {
  if (loading.value) return
  error.value = ''
  if (!form.username.trim() || !form.password) {
    error.value = '请输入账号和密码'
    return
  }
  loading.value = true
  try {
    if (mode.value === 'register') {
      await api('/api/auth/register', {
        method: 'POST',
        body: { username: form.username.trim(), password: form.password, nickname: form.nickname.trim() },
      })
      mode.value = 'login'
      form.nickname = ''
      error.value = '__success__'
      return
    }
    const user = await api('/api/auth/login', {
      method: 'POST',
      body: { username: form.username.trim(), password: form.password },
    })
    setUser(user)
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : ''
    const fallback = user.role === 'ADMIN' ? '/manager/home' : '/front/home'
    router.push(redirect && redirect.startsWith('/') ? redirect : fallback)
  } catch (err) {
    error.value = err.message || '操作失败，请重试'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="auth-page">
    <RouterLink to="/" class="back-home"><ArrowLeft :size="16" /> 返回官网</RouterLink>

    <section class="auth-story">
      <div class="story-grid" aria-hidden="true"></div>
      <div class="story-top">
        <BrandMark inverse />
        <span class="story-index mono">IDENTITY / 01</span>
      </div>

      <div class="story-core">
        <span class="story-label">EVIDENCE BEFORE ANSWER</span>
        <h1>答案可以很快，<br />但来源必须留得住。</h1>
        <p>登录后进入同一套设备知识底座：可以问手册、查图谱、做专题研究，也可以查看每一次工具调用。</p>

        <div class="story-route" aria-hidden="true">
          <div class="route-node"><span>问题</span><i></i></div>
          <div class="route-line"></div>
          <div class="route-node"><span>证据 E1—E6</span><i></i></div>
          <div class="route-line"></div>
          <div class="route-node"><span>图谱补查</span><i></i></div>
          <div class="route-line"></div>
          <div class="route-node active"><span>可审计报告</span><i></i></div>
        </div>
      </div>

      <div class="story-foot">
        <span><ShieldCheck :size="15" /> 本地资料与登录凭证受控存储</span>
        <span class="mono">TUNAN · GRAPHRAG 1.0</span>
      </div>
    </section>

    <section class="auth-panel">
      <div class="auth-box">
        <div class="auth-heading">
          <span class="eyebrow">{{ mode === 'login' ? '欢迎回来' : '创建普通用户' }}</span>
          <h2>{{ mode === 'login' ? '进入兔南研究台' : '注册研究账号' }}</h2>
          <p>{{ mode === 'login' ? '使用已有账号，或直接选择下方的演示身份。' : '新账号默认拥有问答、图谱与专题研究权限。' }}</p>
        </div>

        <div class="mode-switch" role="tablist" aria-label="登录或注册">
          <button type="button" :class="{ active: mode === 'login' }" @click="switchMode('login')">登录</button>
          <button type="button" :class="{ active: mode === 'register' }" @click="switchMode('register')">注册</button>
        </div>

        <form class="auth-form" @submit.prevent="submit">
          <div v-if="mode === 'register'" class="field">
            <label for="nickname">显示名称</label>
            <div class="auth-input"><UserRound :size="17" /><input id="nickname" v-model="form.nickname" type="text" maxlength="32" placeholder="例如：设备工程师" /></div>
          </div>
          <div class="field">
            <label for="username">账号</label>
            <div class="auth-input"><UserRound :size="17" /><input id="username" v-model="form.username" type="text" autocomplete="username" maxlength="32" placeholder="输入账号" /></div>
          </div>
          <div class="field">
            <label for="password">密码</label>
            <div class="auth-input"><KeyRound :size="17" /><input id="password" v-model="form.password" type="password" :autocomplete="mode === 'login' ? 'current-password' : 'new-password'" maxlength="64" placeholder="至少 6 位" /></div>
          </div>

          <div v-if="error" class="form-message" :class="{ success: error === '__success__' }">
            <Check v-if="error === '__success__'" :size="16" />
            {{ error === '__success__' ? '注册成功，现在可以登录了。' : error }}
          </div>

          <button type="submit" class="btn btn-primary btn-lg auth-submit" :disabled="loading">
            <LoaderCircle v-if="loading" :size="18" class="spin" />
            {{ loading ? '正在验证…' : mode === 'login' ? '登录并进入' : '创建账号' }}
            <ArrowRight v-if="!loading" :size="17" />
          </button>
        </form>

        <div v-if="mode === 'login'" class="demo-accounts">
          <div class="demo-title"><span>演示账号</span><i></i></div>
          <button v-for="account in demoAccounts" :key="account.username" type="button" class="demo-account" @click="fillDemo(account)">
            <span class="demo-role">{{ account.label }}</span>
            <span class="demo-credential mono">{{ account.username }} / {{ account.password }}</span>
            <span class="demo-desc">{{ account.role }}</span>
            <ArrowRight :size="15" />
          </button>
        </div>

        <p class="auth-legal">登录即表示你了解：本公网地址用于项目演示，请勿上传真实敏感资料。</p>
      </div>
    </section>
  </div>
</template>

<style scoped>
.auth-page { min-height: 100vh; display: grid; grid-template-columns: minmax(400px, .95fr) minmax(520px, 1.05fr); background: var(--paper); }
.back-home { position: fixed; z-index: 5; top: 22px; right: 24px; display: inline-flex; align-items: center; gap: 6px; padding: 7px 10px; border: 1px solid var(--line); background: rgba(248, 250, 249, .88); color: var(--ink-3); font-size: 12px; backdrop-filter: blur(10px); }
.auth-story { position: relative; min-height: 100vh; display: flex; flex-direction: column; justify-content: space-between; padding: 34px 44px 26px; overflow: hidden; background: var(--ink); color: #f2f7f6; }
.story-grid { position: absolute; inset: 0; background: linear-gradient(90deg, rgba(146, 186, 189, .12) 1px, transparent 1px) 0 0 / 46px 46px, linear-gradient(rgba(146, 186, 189, .1) 1px, transparent 1px) 0 0 / 46px 46px; mask-image: linear-gradient(to bottom, #000, transparent 88%); }
.auth-story::after { content: ""; position: absolute; width: 460px; height: 460px; right: -210px; bottom: 8%; border: 1px solid rgba(132, 179, 182, .23); border-radius: 50%; box-shadow: 0 0 0 78px rgba(132, 179, 182, .035), 0 0 0 156px rgba(132, 179, 182, .025); }
.story-top, .story-core, .story-foot { position: relative; z-index: 2; }
.story-top { display: flex; align-items: center; justify-content: space-between; }
.story-index { font-size: 9px; letter-spacing: .13em; color: #7e9ea0; }
.story-core { max-width: 560px; }
.story-label { font-family: var(--font-display); font-size: 10px; font-weight: 650; letter-spacing: .13em; color: #efa38c; }
.story-core h1 { margin: 18px 0 20px; font-family: var(--font-display); font-size: clamp(43px, 5vw, 68px); line-height: 1.11; letter-spacing: -.055em; font-weight: 650; }
.story-core > p { max-width: 470px; color: #a6babc; font-size: 15px; line-height: 1.8; }
.story-route { display: flex; align-items: center; margin-top: 48px; }
.route-node { flex: 0 0 auto; min-width: 74px; text-align: center; }
.route-node span { display: block; margin-bottom: 8px; font-size: 10px; color: #8ca8aa; white-space: nowrap; }
.route-node i { display: block; width: 12px; height: 12px; margin: 0 auto; border: 2px solid #64878a; border-radius: 50%; background: var(--ink); }
.route-node.active span { color: #f0ad98; }
.route-node.active i { border-color: var(--signal); background: var(--signal); box-shadow: 0 0 0 5px rgba(223, 84, 47, .18); }
.route-line { width: 62px; height: 1px; margin-bottom: 20px; background: linear-gradient(90deg, #64878a, #df542f); opacity: .7; }
.story-foot { display: flex; align-items: center; justify-content: space-between; gap: 18px; padding-top: 16px; border-top: 1px solid rgba(255, 255, 255, .12); color: #779799; font-size: 10.5px; }
.story-foot span:first-child { display: inline-flex; align-items: center; gap: 7px; }
.auth-panel { display: grid; place-items: center; padding: 76px 32px 38px; }
.auth-box { width: min(100%, 470px); }
.auth-heading .eyebrow { margin-bottom: 15px; }
.auth-heading h2 { margin: 0 0 9px; font-family: var(--font-display); font-size: clamp(34px, 4vw, 48px); line-height: 1.14; letter-spacing: -.045em; font-weight: 680; }
.auth-heading p { margin: 0; color: var(--muted); font-size: 14px; }
.mode-switch { display: grid; grid-template-columns: 1fr 1fr; margin: 29px 0 24px; border: 1px solid var(--line); background: var(--mist); }
.mode-switch button { min-height: 41px; background: transparent; color: var(--muted); font-size: 13px; font-weight: 620; cursor: pointer; }
.mode-switch button.active { background: #fff; color: var(--ink); box-shadow: 0 3px 12px rgba(16, 39, 41, .06); }
.auth-form { display: grid; gap: 17px; }
.auth-input { display: flex; align-items: center; gap: 10px; padding: 0 12px; border: 1px solid var(--line); background: #fff; color: var(--muted); transition: border-color 140ms ease, box-shadow 140ms ease; }
.auth-input:focus-within { border-color: var(--teal); box-shadow: 0 0 0 3px rgba(22, 108, 115, .1); }
.auth-input input { width: 100%; min-height: 45px; border: 0; outline: 0; background: transparent; font-size: 14px; color: var(--ink); }
.form-message { display: flex; align-items: center; gap: 7px; padding: 9px 11px; border: 1px solid #eab3a6; background: #fbebe6; color: #a43422; font-size: 12px; }
.form-message.success { border-color: #add4c5; background: #e8f5ef; color: #16634f; }
.auth-submit { width: 100%; margin-top: 3px; }
.demo-accounts { margin-top: 30px; }
.demo-title { display: flex; align-items: center; gap: 11px; margin-bottom: 9px; color: var(--muted); font-size: 11px; }
.demo-title i { flex: 1; height: 1px; background: var(--line-soft); }
.demo-account { position: relative; width: 100%; display: grid; grid-template-columns: 62px 1fr auto; gap: 3px 10px; align-items: center; padding: 11px 12px; border: 1px solid var(--line-soft); border-bottom: 0; background: rgba(255, 255, 255, .55); text-align: left; cursor: pointer; transition: background 140ms ease, border-color 140ms ease; }
.demo-account:last-child { border-bottom: 1px solid var(--line-soft); }
.demo-account:hover { background: #fff; border-color: var(--line); }
.demo-role { grid-row: span 2; align-self: stretch; display: grid; place-items: center; background: var(--mist); color: var(--teal-deep); font-size: 11px; font-weight: 680; }
.demo-credential { font-size: 12px; font-weight: 650; }
.demo-desc { color: var(--muted); font-size: 10.5px; }
.demo-account > svg { grid-row: 1 / 3; color: var(--muted); }
.auth-legal { margin: 23px 0 0; color: var(--muted-2); font-size: 10.5px; line-height: 1.6; }
@media (max-width: 980px) {
  .auth-page { grid-template-columns: 1fr; }
  .auth-story { min-height: 420px; padding: 28px 28px 22px; }
  .story-core { padding: 52px 0 36px; }
  .story-core h1 { font-size: clamp(38px, 8vw, 56px); }
  .story-route { margin-top: 30px; overflow-x: auto; }
  .auth-panel { padding: 60px 22px 42px; }
}
@media (max-width: 560px) {
  .back-home { top: 14px; right: 14px; }
  .auth-story { min-height: 360px; padding: 22px 20px; }
  .story-core { padding-top: 38px; }
  .story-core > p { font-size: 13px; }
  .story-route { display: none; }
  .story-foot span:last-child { display: none; }
  .auth-panel { padding-top: 44px; }
  .demo-account { grid-template-columns: 54px 1fr auto; }
}
</style>
