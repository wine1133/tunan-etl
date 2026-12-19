<template>
  <div class="login-page">
    <section class="login-art" aria-label="兔南品牌介绍">
      <div class="login-art-grid" aria-hidden="true"></div>
      <RouterLink to="/" class="login-back"><ArrowLeft :size="15" /> 返回兔南首页</RouterLink>
      <div class="login-art-main">
        <span class="login-art-kicker">TUNAN / ETL-AGENT PLATFORM</span>
        <h1>数据会流动，<br />但每一步都该<br /><em>有迹可循。</em></h1>
        <p>连接器、转换、质量门、运行日志和血缘关系，都在同一张画布上。欢迎回到你的数据调度塔。</p>
        <div class="login-art-list">
          <span><CheckCircle2 :size="15" /> Agent 起草方案，工程师做最后决定</span>
          <span><CheckCircle2 :size="15" /> 每次运行都有完整日志与质量证据</span>
          <span><CheckCircle2 :size="15" /> 草稿、上线与调度状态清晰分离</span>
        </div>
      </div>
      <div class="login-art-flow" aria-hidden="true">
        <div class="flow-node node-a"><Database :size="16" /><span>数据源</span></div>
        <i class="flow-line line-a"></i>
        <div class="flow-node node-b"><Sparkles :size="16" /><span>ETL-Agent</span></div>
        <i class="flow-line line-b"></i>
        <div class="flow-node node-c"><Workflow :size="16" /><span>流水线</span></div>
        <i class="flow-line line-c"></i>
        <div class="flow-node node-d"><ShieldCheck :size="16" /><span>质量门</span></div>
      </div>
      <div class="login-art-foot"><span><i></i> FastAPI + SQLite + Vue 3</span><span>v2.0.0 · 2026</span></div>
    </section>

    <main class="login-panel">
      <div class="login-mobile-brand"><TunanLogo /></div>
      <section class="login-card">
        <div v-if="state.user?.id" class="already-signed-in"><span><CheckCircle2 :size="17" /></span><div><strong>你已登录为 {{ state.user.nickname || state.user.username }}</strong><p>可以直接继续进入工作台。</p></div><button class="btn btn-cobalt btn-sm" type="button" @click="router.push('/app')">继续 <ArrowRight :size="14" /></button></div>

        <div class="login-head">
          <p class="page-eyebrow">{{ mode === 'login' ? 'WELCOME BACK' : 'CREATE YOUR SPACE' }}</p>
          <h2>{{ mode === 'login' ? '回到你的数据调度塔。' : '创建一个兔南账号。' }}</h2>
          <p>{{ mode === 'login' ? '登录后继续管理流水线、连接器与数据资产。' : '注册后即可创建自己的流水线，默认拥有成员权限。' }}</p>
        </div>

        <div v-if="state.staticMode" class="demo-box">
          <div class="demo-box-head"><span><Sparkles :size="14" /> Pages 演示空间</span><small>无需后端，数据保存在浏览器本地</small></div>
          <div class="demo-accounts">
            <button type="button" @click="fillDemo('admin')"><span class="demo-avatar blue">兔</span><span><strong>管理员</strong><small>admin / tunan2026</small></span><ArrowRight :size="14" /></button>
            <button type="button" @click="fillDemo('analyst')"><span class="demo-avatar orange">数</span><span><strong>数据架构师</strong><small>analyst / tunan2026</small></span><ArrowRight :size="14" /></button>
          </div>
        </div>

        <div class="auth-tabs" role="tablist" aria-label="登录或注册">
          <button type="button" role="tab" :aria-selected="mode === 'login'" :class="{ active: mode === 'login' }" @click="setMode('login')">登录</button>
          <button type="button" role="tab" :aria-selected="mode === 'register'" :class="{ active: mode === 'register' }" @click="setMode('register')">注册新账号</button>
        </div>

        <form class="login-form" novalidate @submit.prevent="submit">
          <div v-if="error" class="login-error" role="alert"><AlertTriangle :size="16" /><span>{{ error }}</span></div>

          <div class="field">
            <label class="field-label" for="login-username">账号</label>
            <div class="login-input"><AtSign :size="17" /><input id="login-username" v-model.trim="form.username" type="text" autocomplete="username" maxlength="32" placeholder="输入账号，例如 admin" @input="error = ''" /></div>
          </div>

          <div v-if="mode === 'register'" class="field">
            <label class="field-label" for="login-nickname">显示名称 <span class="field-hint">可选</span></label>
            <div class="login-input"><UserRound :size="17" /><input id="login-nickname" v-model.trim="form.nickname" type="text" autocomplete="name" maxlength="32" placeholder="团队里怎么称呼你" /></div>
          </div>

          <div class="field">
            <label class="field-label" for="login-password">密码 <span v-if="mode === 'register'" class="field-hint">至少 8 位</span></label>
            <div class="login-input"><LockKeyhole :size="17" /><input id="login-password" v-model="form.password" :type="showPassword ? 'text' : 'password'" :autocomplete="mode === 'login' ? 'current-password' : 'new-password'" maxlength="64" placeholder="输入密码" @input="error = ''" /><button type="button" :aria-label="showPassword ? '隐藏密码' : '显示密码'" @click="showPassword = !showPassword"><EyeOff v-if="showPassword" :size="17" /><Eye v-else :size="17" /></button></div>
          </div>

          <div v-if="mode === 'login'" class="login-options"><label><input v-model="remember" type="checkbox" /> <span>记住登录状态</span></label><span class="login-hint">演示版 7 天内免登录</span></div>

          <button class="btn btn-cobalt login-submit" type="submit" :disabled="state.authLoading"><LoaderCircle v-if="state.authLoading" :size="17" class="spin" /><LogIn v-else :size="17" /> {{ state.authLoading ? '正在验证…' : (mode === 'login' ? '登录并进入工作台' : '注册并进入工作台') }}</button>
        </form>

        <div class="login-divider"><span>或</span></div>
        <button class="btn btn-ghost login-guest" type="button" @click="guestMode"><Sparkles :size="15" /> 在 Pages 演示版里直接体验</button>
        <p class="login-terms">继续即表示你同意仅使用演示数据体验平台；生产环境请配置自己的密钥与访问策略。</p>
      </section>
    </main>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  AlertTriangle, ArrowLeft, ArrowRight, AtSign, CheckCircle2, Database, Eye, EyeOff, LoaderCircle, LockKeyhole, LogIn,
  ShieldCheck, Sparkles, UserRound, Workflow,
} from 'lucide-vue-next'
import TunanLogo from '../components/TunanLogo.vue'
import { state, login, register, toast } from '../lib/store'

const route = useRoute()
const router = useRouter()
const mode = ref('login')
const showPassword = ref(false)
const remember = ref(true)
const error = ref('')
const form = reactive({ username: '', nickname: '', password: '' })

function setMode(next) { mode.value = next; error.value = ''; showPassword.value = false }
function fillDemo(username) {
  mode.value = 'login'
  form.username = username
  form.password = 'tunan2026'
  error.value = ''
}
function guestMode() {
  if (state.staticMode) {
    fillDemo('admin')
    submit()
  } else {
    router.push('/')
    toast('当前是真实后端模式，请使用账号登录；预览页面可回到首页。', 'info')
  }
}

async function submit() {
  error.value = ''
  if (!form.username) { error.value = '请输入账号'; return }
  if (form.password.length < 6) { error.value = '请输入至少 6 位密码'; return }
  if (mode.value === 'register' && form.password.length < 8) { error.value = '注册密码至少需要 8 位'; return }
  try {
    if (mode.value === 'login') await login({ username: form.username, password: form.password })
    else await register({ username: form.username, password: form.password, nickname: form.nickname || form.username })
    toast(mode.value === 'login' ? `欢迎回来，${state.user?.nickname || form.username}` : '账号已创建，欢迎加入兔南', 'success')
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/app'
    router.replace(redirect.startsWith('/app') ? redirect : '/app')
  } catch (err) {
    error.value = err.message || '操作失败，请稍后再试'
  }
}
</script>

<style scoped>
.login-page { min-height: 100vh; display: grid; grid-template-columns: minmax(0, 1.02fr) minmax(520px, .98fr); background: var(--paper); }
.login-art { position: relative; min-height: 100vh; padding: 34px 46px 28px; display: flex; flex-direction: column; justify-content: space-between; background: var(--ink); color: #fff; overflow: hidden; }
.login-art-grid { position: absolute; inset: 0; background-image: linear-gradient(rgba(255, 255, 255, .04) 1px, transparent 1px), linear-gradient(90deg, rgba(255, 255, 255, .04) 1px, transparent 1px); background-size: 46px 46px; mask-image: linear-gradient(180deg, #000, transparent 78%); }
.login-art::before { content: ""; position: absolute; width: 560px; height: 560px; right: -250px; top: -250px; border-radius: 50%; background: radial-gradient(circle, rgba(32, 56, 245, .65), transparent 66%); }
.login-art::after { content: ""; position: absolute; width: 360px; height: 360px; left: -180px; bottom: -150px; border-radius: 50%; border: 1px solid rgba(255, 255, 255, .1); box-shadow: 0 0 0 55px rgba(255, 255, 255, .025), 0 0 0 110px rgba(255, 255, 255, .018); }
.login-art > *:not(.login-art-grid) { position: relative; z-index: 1; }
.login-back { align-self: flex-start; display: inline-flex; align-items: center; gap: 6px; color: #A0AFCB; font-size: 12px; font-weight: 600; transition: color .16s ease; }
.login-back:hover { color: #fff; }
.login-art-main { max-width: 620px; margin: auto 0; padding: 42px 0 24px; }
.login-art-kicker { font-family: var(--font-display); font-size: 10px; font-weight: 650; letter-spacing: .15em; color: #6F81FF; }
.login-art-main h1 { margin: 20px 0 25px; font-size: clamp(48px, 5.5vw, 78px); line-height: 1.05; letter-spacing: -.06em; font-weight: 800; }
.login-art-main h1 em { color: #FF8C67; font-style: normal; }
.login-art-main > p { max-width: 530px; margin: 0; color: #A4B1CA; font-size: 15px; line-height: 1.85; }
.login-art-list { display: flex; flex-direction: column; gap: 9px; margin-top: 30px; }
.login-art-list span { display: inline-flex; align-items: center; gap: 8px; color: #D2DBED; font-size: 12px; }
.login-art-list svg { color: #5CDFAB; flex: 0 0 auto; }
.login-art-flow { position: relative; height: 75px; max-width: 640px; margin-top: 22px; }
.flow-node { position: absolute; top: 12px; display: flex; align-items: center; gap: 7px; padding: 9px 13px; border: 1px solid rgba(255, 255, 255, .13); border-radius: 11px; background: rgba(255, 255, 255, .055); color: #DCE3F4; font-size: 10px; font-weight: 600; backdrop-filter: blur(8px); }
.flow-node svg { color: #8298FF; }
.flow-node.node-a { left: 0; } .flow-node.node-b { left: 28%; border-color: rgba(255, 91, 46, .38); background: rgba(255, 91, 46, .1); } .flow-node.node-b svg { color: #FF997A; } .flow-node.node-c { left: 57%; } .flow-node.node-d { left: 82%; }
.flow-line { position: absolute; top: 36px; height: 1px; background: repeating-linear-gradient(90deg, rgba(255, 255, 255, .3) 0 4px, transparent 4px 8px); }
.flow-line.line-a { left: 100px; width: 16%; } .flow-line.line-b { left: 43%; width: 13%; } .flow-line.line-c { left: 70%; width: 10%; }
.login-art-foot { display: flex; justify-content: space-between; gap: 16px; color: #687893; font-family: var(--font-display); font-size: 9px; }
.login-art-foot span:first-child { display: inline-flex; align-items: center; gap: 6px; }
.login-art-foot i { width: 5px; height: 5px; border-radius: 50%; background: #3AD69D; }
.login-panel { display: flex; align-items: center; justify-content: center; padding: 32px 30px; background: #F7F8FC; background-image: radial-gradient(#D9DFEA 0.7px, transparent 0.7px); background-size: 22px 22px; }
.login-card { width: min(445px, 100%); }
.login-mobile-brand { display: none; }
.already-signed-in { display: flex; align-items: center; gap: 9px; margin-bottom: 18px; padding: 10px 11px; border: 1px solid #BCE6D3; border-radius: 12px; background: #F1FBF7; color: #176E4E; }
.already-signed-in > span { width: 29px; height: 29px; flex: 0 0 auto; display: inline-flex; align-items: center; justify-content: center; border-radius: 8px; background: var(--success-soft); color: var(--success); }
.already-signed-in > div { min-width: 0; flex: 1; }
.already-signed-in strong { display: block; font-size: 10px; }
.already-signed-in p { margin: 1px 0 0; color: #5C917D; font-size: 9px; }
.login-head { margin-bottom: 20px; }
.login-head .page-eyebrow { margin-bottom: 10px; }
.login-head h2 { margin: 0; font-size: 30px; line-height: 1.2; letter-spacing: -.045em; }
.login-head > p:last-child { margin: 9px 0 0; color: #768198; font-size: 12px; line-height: 1.65; }
.demo-box { padding: 12px; margin-bottom: 17px; border: 1px solid #CED7EA; border-radius: 13px; background: #fff; box-shadow: 0 6px 18px rgba(31, 45, 80, .05); }
.demo-box-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 9px; }
.demo-box-head > span { display: inline-flex; align-items: center; gap: 5px; color: var(--cobalt); font-size: 10px; font-weight: 650; }
.demo-box-head small { color: #929DB1; font-size: 8px; }
.demo-accounts { display: grid; grid-template-columns: 1fr 1fr; gap: 7px; }
.demo-accounts button { display: flex; align-items: center; gap: 7px; padding: 8px; border: 1px solid var(--line-soft); border-radius: 9px; background: #FAFBFE; text-align: left; }
.demo-accounts button:hover { border-color: var(--cobalt); background: var(--cobalt-soft); }
.demo-avatar { width: 27px; height: 27px; flex: 0 0 auto; display: inline-flex; align-items: center; justify-content: center; border-radius: 8px; color: #fff; font-size: 10px; font-weight: 700; }
.demo-avatar.blue { background: var(--cobalt); } .demo-avatar.orange { background: var(--signal); }
.demo-accounts button > span:nth-child(2) { min-width: 0; flex: 1; display: flex; flex-direction: column; gap: 1px; }
.demo-accounts strong { font-size: 9px; }
.demo-accounts small { color: #8D98AD; font-family: var(--font-display); font-size: 8px; white-space: nowrap; }
.demo-accounts button > svg { color: #A0AABD; flex: 0 0 auto; }
.auth-tabs { display: flex; gap: 3px; padding: 3px; margin-bottom: 14px; border-radius: 11px; background: #E8ECF4; }
.auth-tabs button { flex: 1; min-height: 34px; border-radius: 8px; background: transparent; color: #77839A; font-size: 11px; font-weight: 620; }
.auth-tabs button.active { background: #fff; color: var(--ink); box-shadow: 0 2px 6px rgba(13, 19, 33, .08); }
.login-form { display: flex; flex-direction: column; gap: 13px; }
.login-error { display: flex; align-items: flex-start; gap: 7px; padding: 9px 10px; border-radius: 9px; background: var(--danger-soft); color: #A93426; font-size: 10px; line-height: 1.5; }
.login-error svg { flex: 0 0 auto; margin-top: 1px; }
.login-input { position: relative; display: flex; align-items: center; }
.login-input > svg { position: absolute; left: 12px; color: #8793AA; pointer-events: none; }
.login-input input { width: 100%; height: 46px; padding: 0 41px 0 39px; border: 1px solid var(--line); border-radius: 11px; outline: none; background: #fff; color: var(--ink); font-size: 12px; transition: border-color .16s ease, box-shadow .16s ease; }
.login-input input:focus { border-color: var(--cobalt); box-shadow: 0 0 0 3px rgba(32, 56, 245, .1); }
.login-input input::placeholder { color: #9AA4B7; }
.login-input button { position: absolute; right: 6px; width: 33px; height: 33px; display: inline-flex; align-items: center; justify-content: center; border-radius: 8px; background: transparent; color: #8A96AC; }
.login-input button:hover { background: var(--paper); color: var(--ink); }
.login-options { display: flex; justify-content: space-between; align-items: center; gap: 12px; margin-top: -2px; }
.login-options label { display: inline-flex; align-items: center; gap: 6px; color: #69758C; font-size: 10px; cursor: pointer; }
.login-options input { width: 14px; height: 14px; accent-color: var(--cobalt); }
.login-hint { color: #9AA4B7; font-size: 9px; }
.login-submit { width: 100%; min-height: 46px; margin-top: 4px; border-radius: 11px; font-size: 12px; }
.login-divider { position: relative; display: flex; align-items: center; justify-content: center; margin: 17px 0 12px; }
.login-divider::before { content: ""; position: absolute; left: 0; right: 0; height: 1px; background: var(--line); }
.login-divider span { position: relative; padding: 0 10px; background: #F7F8FC; color: #9BA5B8; font-size: 9px; }
.login-guest { width: 100%; min-height: 42px; background: #fff; }
.login-terms { margin: 13px 0 0; text-align: center; color: #9BA5B8; font-size: 8px; line-height: 1.6; }
@media (max-width: 980px) {
  .login-page { grid-template-columns: 1fr; }
  .login-art { display: none; }
  .login-panel { min-height: 100vh; padding: 26px 20px; align-items: flex-start; }
  .login-mobile-brand { display: block; width: min(445px, 100%); margin: 0 auto 28px; }
  .login-card { margin: 0 auto; }
}
@media (max-width: 500px) {
  .demo-accounts { grid-template-columns: 1fr; }
  .login-head h2 { font-size: 26px; }
  .already-signed-in { flex-wrap: wrap; }
}
</style>
