<template>
  <div ref="rootRef" class="login-page">
    <!-- 页面背景：深紫黑渐变 + 紫罗兰 radial 光晕 + 透明人物 PNG 半透明融入 -->
    <PageBackdrop class="login-backdrop" background="shadow-key-visual" :opacity="0.2" />

    <div class="login-shell">
      <!-- 左侧：暗影与羁绊的引子 -->
      <section class="login-story" aria-label="剧情引子">
        <!-- 立绘装饰：靠右停靠，遮罩朝左侧文字方向淡出 -->
        <CharacterStandee class="story-standee" side="right" :opacity="0.22" position="100% top" />
        <p class="story-kicker">暗影庭园 · 序章</p>
        <SpotlightTitle tag="h1" class="story-title" :size="150">潜伏于暗影，<br />与你并肩。</SpotlightTitle>
        <p class="story-body">
          你是席德·卡盖诺。白天，在米德加魔剑士学园演好一个不起眼的路人；
          入夜，披上黑袍，成为「暗影」。迪亚布罗斯教团在暗处蔓延，
          而她们，值得你留一盏灯。
        </p>
        <div class="story-vow">
          <span class="vow-mark" aria-hidden="true">♥</span>
          <span class="vow-text">
            <span class="vow-main">影会褪去，但羁绊永不凋零。</span>
            <span class="vow-echo">有人在代入，有人在想象，只有我陷入了回忆。</span>
          </span>
        </div>
        <p class="story-foot">勇者的故事写在光里，你的故事只写在影里。</p>
      </section>

      <!-- 右侧：身份验证 -->
      <main class="login-panel">
        <div class="login-panel-head">
          <CharacterAvatar :asset="avatarAsset" :size="44" :alt="theme === 'mob' ? '路人席德' : '暗影大人'" />
          <h2 class="login-title">暗影之证</h2>
        </div>
        <p class="login-sub">接入影之强者演算系统，让未完的故事为你重新开场。</p>

        <form class="login-form" @submit.prevent="handleLogin">
          <label class="field">
            <span class="field-label">邮箱</span>
            <input
              id="email"
              v-model="email"
              type="email"
              placeholder="请输入邮箱，让影子找到你"
              :disabled="submitting"
              @keyup.enter="sendCode"
            />
          </label>

          <label class="field">
            <span class="field-label">验证码</span>
            <div class="code-row">
              <input
                id="code"
                v-model="code"
                placeholder="输入六位验证码，那是入场暗号"
                :disabled="submitting"
                @keyup.enter="handleLogin"
              />
              <button
                type="button"
                class="send-btn"
                :disabled="sending || countdown > 0 || !email.trim()"
                @click="sendCode"
              >
                {{ countdown > 0 ? `${countdown}s 后重发` : sending ? '暗语传递中...' : '获取验证码' }}
              </button>
            </div>
          </label>

          <transition name="notice-slide" mode="out-in">
            <p v-if="notice" class="notice" role="status">{{ notice }}</p>
          </transition>

          <button id="login-btn" class="login-btn" type="submit" :disabled="submitting">
            <span>{{ submitting ? '正在潜入影中...' : '拉开帷幕' }}</span>
          </button>
        </form>

        <p class="hint">点下「拉开帷幕」，即视为同意以邮箱为凭证与影订下契约。</p>
      </main>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import { gsap } from 'gsap'
import SpotlightTitle from './SpotlightTitle.vue'
import CharacterAvatar from './CharacterAvatar.vue'
import CharacterStandee from './CharacterStandee.vue'
import PageBackdrop from './PageBackdrop.vue'
import { theme } from '../composables/useTheme'

// 登录面板头像随「暗影 / 路人」主题切换
const avatarAsset = computed(() => (theme.value === 'mob' ? 'sid-avatar' : 'shadow-avatar'))

// ===== 后端地址（FastAPI） =====
const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8002'

const router = useRouter()
const rootRef = ref(null)

const email = ref('')
const code = ref('')
const sending = ref(false)      // 验证码发送中
const submitting = ref(false)   // 登录提交中
const countdown = ref(0)        // 重发倒计时秒数
const notice = ref('')
let timer = null
let motionCtx = null
let motionMM = null

function showNotice(msg) {
  notice.value = msg
}

// 邮箱格式校验
function isValidEmail(val) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(val)
}

// 开始倒计时
function startCountdown(seconds = 60) {
  countdown.value = seconds
  clearInterval(timer)
  timer = setInterval(() => {
    countdown.value--
    if (countdown.value <= 0) {
      clearInterval(timer)
      timer = null
      countdown.value = 0
    }
  }, 1000)
}

// 统一解析响应
async function parseJson(res) {
  try {
    return await res.json()
  } catch {
    return { code: res.status, msg: `HTTP ${res.status}`, data: null }
  }
}

// ===== 发送验证码 =====
async function sendCode() {
  const mail = email.value.trim()
  if (!mail) return showNotice('邮箱还空着——影子无法找到你')
  if (!isValidEmail(mail)) return showNotice('这个邮箱像是伪造的伪名，请再核对一次')
  if (sending.value || countdown.value > 0) return

  sending.value = true
  notice.value = ''
  try {
    const res = await fetch(
      `${API_BASE}/users/sendEmail?email=${encodeURIComponent(mail)}`,
      { method: 'GET' }
    )
    const json = await parseJson(res)
    if (json.code === 200) {
      showNotice('暗号已寄出，请查收邮箱')
      startCountdown(60)
    } else {
      showNotice(json.msg || '暗号未能送出，请稍后重试')
    }
  } catch (e) {
    console.error('发送验证码失败:', e)
    showNotice('影之回路中断了：无法连接服务器，请检查后端是否启动')
  } finally {
    sending.value = false
  }
}

// ===== 登录（验证验证码） =====
async function handleLogin() {
  const mail = email.value.trim()
  const c = code.value.trim()

  if (!mail) return showNotice('邮箱还空着——影子无法找到你')
  if (!isValidEmail(mail)) return showNotice('这个邮箱像是伪造的伪名，请再核对一次')
  if (!c) return showNotice('还没有暗号——请输入验证码')
  if (submitting.value) return

  submitting.value = true
  notice.value = ''
  try {
    const res = await fetch(`${API_BASE}/users/checkCode`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: mail, code: c })
    })
    const json = await parseJson(res)

    if (json.code === 200) {
      // 后端返回 { code, msg, data: { username, email } }
      const chatUsername = json.data?.username || mail

      localStorage.setItem('username', chatUsername)

      router.push({
        path: '/chat',
        query: { username: chatUsername }
      })
    } else {
      showNotice(json.msg || '暗号有误，或已随风消散——请重新获取验证码')
    }
  } catch (e) {
    console.error('登录失败:', e)
    showNotice('影之回路中断了：无法连接服务器，请检查后端是否启动')
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  if (!rootRef.value) return
  motionCtx = gsap.context(() => {}, rootRef.value)
  motionMM = gsap.matchMedia()
  motionMM.add('(prefers-reduced-motion: no-preference)', () => {
    gsap.from('.login-story > *', {
      autoAlpha: 0,
      y: 16,
      duration: 0.7,
      stagger: 0.08,
      ease: 'power3.out'
    })
    gsap.from('.login-panel > *', {
      autoAlpha: 0,
      y: 14,
      duration: 0.65,
      delay: 0.12,
      stagger: 0.08,
      ease: 'power3.out'
    })
  }, rootRef.value)
})

onBeforeUnmount(() => {
  if (timer) {
    clearInterval(timer)
    timer = null
  }
  motionMM?.revert()
  motionCtx?.revert()
})
</script>

<style scoped>
/* 全部颜色与圆角取自全局 [data-theme="shadow"] / [data-theme="mob"] */
.login-page {
  position: relative;
  overflow: hidden;
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 32px 24px;
  background-color: var(--bg);
  background-image: var(--orb-glow);
  color: var(--ink);
  font-family: var(--el-font-family);
  -webkit-font-smoothing: antialiased;
}
.login-backdrop {
  position: absolute;
  inset: 0;
  z-index: 0;
}
.login-shell {
  position: relative;
  z-index: 1;
  width: 100%;
  max-width: 900px;
  display: grid;
  grid-template-columns: 1.05fr 0.95fr;
  background: var(--glass-bg);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  border: 1px solid var(--line-strong);
  border-radius: var(--radius-card);
  box-shadow: var(--soft-shadow);
  overflow: hidden;
}
.login-story {
  position: relative;
  overflow: hidden;
  padding: 48px 44px 42px;
  background: var(--story-bg);
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  border-right: 1px solid var(--line);
}
/* 立绘装饰：位于内容之下、朝左侧文字方向淡出 */
.story-standee {
  position: absolute;
  inset: 0;
  z-index: 0;
  width: 100%;
  pointer-events: none;
}
/* 标题容器是定位元素，会把聚光圆叠到正文之上；把其余内容提层，保证只反色标题 */
.login-story > :not(.story-title):not(.story-standee) {
  position: relative;
  z-index: 1;
}
.login-panel-head {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 10px;
}
.story-kicker {
  margin: 0 0 22px;
  font-family: var(--font-drama);
  font-size: 13px;
  font-weight: 800;
  letter-spacing: 0.34em;
  color: var(--accent-text);
  display: inline-flex;
  align-items: center;
  gap: 9px;
}
.story-kicker::before {
  content: "";
  width: 8px;
  height: 8px;
  border-radius: var(--radius-circle);
  background: var(--crimson-bright);
  box-shadow: 0 0 12px var(--crimson);
}
.story-title {
  /* 上下撑出空间让 150px 的聚光圆完整落在标题容器内，负 margin 抵消原有间距 */
  width: 100%;
  padding: 30px 16px 30px 18px;
  margin: -30px 0 -8px;
  border-radius: var(--radius-card-sm);
  font-family: var(--font-display);
  font-size: 46px;
  line-height: 1.3;
  font-weight: 900;
  letter-spacing: 0.04em;
  color: var(--ink);
  text-shadow: var(--display-glow);
}
.story-body {
  margin: 0 0 30px;
  font-size: 14px;
  line-height: 1.9;
  color: var(--muted);
  max-width: 320px;
}
.story-vow {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 16px;
  background: var(--surface);
  border: 1px solid var(--line-strong);
  border-radius: var(--radius-inner);
  box-shadow: var(--soft-shadow-sm);
  color: var(--accent-text);
}
.vow-mark {
  display: grid;
  place-items: center;
  width: 24px;
  height: 24px;
  flex-shrink: 0;
  border-radius: var(--radius-circle);
  background: var(--crimson-soft);
  border: 1px solid rgba(220, 38, 38, 0.45);
  box-shadow: 0 0 12px rgba(220, 38, 38, 0.24);
  color: var(--crimson-bright);
  font-size: 12px;
  line-height: 1;
}
.vow-text {
  display: flex;
  flex-direction: column;
  gap: 3px;
  min-width: 0;
}
.story-vow .vow-main {
  margin: 0;
  font-family: var(--font-display);
  font-size: 17px;
  font-weight: 900;
  line-height: 1.4;
  letter-spacing: 0.05em;
  color: var(--accent-text);
}
.story-vow .vow-echo {
  font-size: 11.5px;
  font-weight: 400;
  line-height: 1.5;
  letter-spacing: 0.02em;
  color: var(--muted);
}
.story-foot {
  margin: auto 0 0;
  padding-top: 32px;
  font-size: 12px;
  color: var(--muted);
}

.login-panel {
  padding: 48px 42px 40px;
  display: flex;
  flex-direction: column;
  justify-content: center;
}
/* 黑底白字 + 绯红细边 + 柔和紫光胶囊：动画标题的冲击感 */
.login-title {
  align-self: flex-start;
  margin: 0;
  padding: 6px 20px;
  background: var(--title-bg);
  color: var(--title-ink);
  border: 1px solid rgba(220, 38, 38, 0.48);
  border-radius: var(--radius-pill);
  box-shadow: var(--soft-shadow);
  font-family: var(--font-display);
  font-size: 26px;
  font-weight: 900;
  line-height: 1.3;
  letter-spacing: 0.1em;
}
.login-sub {
  margin: 0 0 30px;
  font-family: var(--font-drama);
  font-size: 13px;
  font-weight: 500;
  line-height: 1.7;
  letter-spacing: 0.04em;
  color: var(--muted);
}
.login-form {
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.field {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.field-label {
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 0.06em;
  color: var(--muted);
}
input {
  width: 100%;
  box-sizing: border-box;
  padding: 11px 20px;
  font-size: 14px;
  font-family: inherit;
  color: var(--ink);
  background: var(--paper);
  border: 1px solid var(--line);
  border-radius: var(--radius-pill);
  box-shadow: inset 0 2px 8px rgba(10, 5, 16, 0.18);
  outline: none;
  transition: border-color 0.2s var(--ease), box-shadow 0.2s var(--ease), background-color 0.2s var(--ease);
}
input::placeholder {
  color: var(--placeholder);
}
input:focus {
  border-color: var(--accent);
  box-shadow: var(--glow);
}
input:disabled {
  color: var(--muted);
  cursor: not-allowed;
}
.code-row {
  display: flex;
  gap: 8px;
}
.code-row input {
  flex: 1;
  min-width: 0;
}
.send-btn {
  flex-shrink: 0;
  padding: 0 18px;
  font-size: 12px;
  font-family: inherit;
  font-weight: 600;
  color: var(--accent-text);
  background: transparent;
  border: 1px solid var(--line-strong);
  border-radius: var(--radius-pill);
  cursor: pointer;
  white-space: nowrap;
  transition: color 0.2s var(--ease), border-color 0.2s var(--ease), background-color 0.2s var(--ease), box-shadow 0.2s var(--ease);
}
.send-btn:hover:not(:disabled) {
  border-color: var(--accent);
  background: var(--accent-soft);
  box-shadow: var(--glow);
}
.send-btn:disabled {
  color: var(--muted);
  background: var(--surface-2);
  border-color: var(--line);
  cursor: not-allowed;
}
.notice {
  align-self: flex-start;
  margin: 0;
  padding: 5px 14px;
  background: var(--accent-soft);
  border-radius: var(--radius-pill);
  font-size: 13px;
  line-height: 1.5;
  color: var(--accent-text);
}
.notice-slide-enter-active,
.notice-slide-leave-active {
  transition: opacity 0.22s var(--ease), transform 0.22s var(--ease);
}
.notice-slide-enter-from,
.notice-slide-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
.login-btn {
  padding: 9px 24px 11px;
  font-size: 21px;
  font-weight: 900;
  line-height: 1.35;
  letter-spacing: 0.16em;
  font-family: var(--font-display);
  border: 1px solid var(--crimson-bright);
  border-radius: var(--radius-pill);
  background: var(--crimson);
  box-shadow: var(--soft-shadow);
  color: #ffffff;
  cursor: pointer;
  transition: background-color 0.2s var(--ease), box-shadow 0.2s var(--ease), transform 0.2s var(--ease);
}
.login-btn:hover:not(:disabled) {
  background: var(--crimson-bright);
  box-shadow: var(--glow);
}
.login-btn:active:not(:disabled) {
  transform: translateY(1px);
}
.login-btn:disabled {
  background: var(--surface-2);
  border-color: var(--line);
  color: var(--muted);
  cursor: not-allowed;
}
.hint {
  margin: 22px 0 0;
  text-align: center;
  font-size: 12px;
  color: var(--muted);
}

@media (max-width: 760px) {
  .login-page { padding: 16px; }
  .login-shell { grid-template-columns: 1fr; border-radius: 24px; }
  .login-story {
    padding: 28px 24px 24px;
    border-right: none;
    border-bottom: 1px solid var(--line);
  }
  .story-title { font-size: 34px; margin-bottom: -18px; }
  .story-body { margin-bottom: 18px; }
  .story-foot { padding-top: 18px; }
  .login-panel { padding: 28px 24px 30px; }
}
@media (prefers-reduced-motion: reduce) {
  input, .send-btn, .login-btn,
  .notice-slide-enter-active, .notice-slide-leave-active { transition: none; }
}
</style>
