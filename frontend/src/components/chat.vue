<template>
  <div ref="rootRef" class="chat-container" :class="{ 'is-night': statePanel?.phase === 'night' }">
    <!-- 页面背景：深紫黑渐变 + 紫罗兰 radial 光晕 + 透明人物 PNG 半透明融入 -->
    <PageBackdrop
      class="chat-backdrop"
      :character="stageStandee"
      :opacity="0.18"
      :figure="messages.length > 0"
    />

    <!-- 昼夜切换的暮雾层：白天石膏暖白，夜晚灰紫薄雾，永不纯黑 -->
    <div ref="phaseVeilRef" class="phase-veil" aria-hidden="true"></div>

    <div class="chat-frame">
      <!-- 左侧剧情档案栏 -->
      <aside class="sidebar">
        <div class="sidebar-header">
          <div class="sidebar-logo">
            <span class="sidebar-title">影之卷宗</span>
          </div>
          <button class="new-chat-btn" type="button" @click="switchStory(createStory)">
            <el-icon :size="14"><Plus /></el-icon>
            <span>新篇章</span>
          </button>
        </div>

        <div class="sidebar-search">
          <el-input
            v-model="searchKeyword"
            :prefix-icon="Search"
            clearable
            aria-label="搜索剧情"
            placeholder="翻找旧日卷宗…"
            size="small"
          />
        </div>

        <div class="history-list">
          <div v-if="filteredHistoryList.length === 0" class="history-empty">
            <el-icon :size="28"><ChatLineSquare /></el-icon>
            <p>卷宗尚空</p>
            <span>点「新篇章」，让影替你写下第一笔</span>
          </div>

          <button
            v-for="item in filteredHistoryList"
            :key="item.historyId"
            type="button"
            :class="['history-item', { active: activeHistoryId === item.historyId }]"
            @click="switchStory(() => conversationLog(item.historyId))"
          >
            <el-icon :size="16" class="history-icon"><ChatLineSquare /></el-icon>
            <span class="history-content">
              <span class="history-title">{{ item.title }}</span>
              <span class="history-time">{{ item.time }}</span>
            </span>
            <el-icon
              class="history-delete"
              :size="14"
              @click.stop="deleteHistory(item.historyId)"
            >
              <Delete />
            </el-icon>
          </button>
        </div>

        <div class="sidebar-footer">
          <div class="user-info">
            <CharacterAvatar :asset="avatarAsset" :size="34" :alt="username" />
            <span class="user-name" :title="username">{{ username }}</span>
          </div>
          <div class="footer-actions">
            <el-tooltip content="翻开新篇章" placement="top">
              <el-button :icon="Refresh" aria-label="翻开新篇章" circle size="small" @click="switchStory(createStory)" />
            </el-tooltip>
            <el-tooltip content="合上卷宗，暂别舞台" placement="top">
              <el-button :icon="SwitchButton" aria-label="退出登录" circle size="small" @click="handleLogout" />
            </el-tooltip>
          </div>
        </div>
      </aside>

      <!-- 右侧主聊天区域 -->
      <main class="main-area">
        <!-- 空状态立绘装饰：位于内容之下、遮罩朝左侧文字方向淡出 -->
        <CharacterStandee
          v-if="messages.length === 0"
          class="empty-standee"
          side="right"
          :asset="stageStandee"
          :opacity="0.22"
          position="62% top"
        />

        <header class="chat-header">
          <div class="header-left">
            <span class="header-title">影之强者</span>
            <span class="header-sub">暗影庭园 · 羁绊永不凋零</span>
          </div>
          <div class="header-right">
            <button type="button" class="header-btn" @click="switchStory(createStory)">翻开新篇章</button>
          </div>
        </header>

        <!-- 状态面板：可折叠的影之档案 HUD（随每轮 SSE state 更新） -->
        <section v-if="statePanel" ref="hudRef" class="hud" :class="{ 'is-night': statePanel.phase === 'night' }">
          <div class="hud-bar">
            <div class="hud-meta">
              <span class="hud-phase">
                <el-icon :size="14"><component :is="statePanel.phase === 'night' ? Moon : Sunny" /></el-icon>
                第 {{ statePanel.day }} 天 · {{ statePanel.phase === 'night' ? '夜晚' : '白天' }}
              </span>
              <span class="hud-location">
                <el-icon :size="13"><Location /></el-icon>
                {{ statePanel.scene }}
              </span>
              <transition name="note-fade">
                <span v-if="statePanel.phase === 'night'" class="hud-night-note">
                  夜幕降临，暗影庭园开始运转
                </span>
              </transition>
            </div>
            <div class="hud-identity">
              <CharacterAvatar
                class="hud-avatar"
                :asset="statePanel.identity === 'shadow' ? 'shadow-avatar' : 'sid-avatar'"
                :size="28"
                :alt="statePanel.identity === 'shadow' ? '暗影大人' : '路人席德'"
              />
              <span class="hud-identity-label">
                <el-icon :size="13"><Compass /></el-icon>
                此刻身份
              </span>
              <span
                class="hud-identity-badge"
                :class="statePanel.identity === 'shadow' ? 'is-shadow' : 'is-sid'"
              >
                {{ statePanel.identity_name || (statePanel.identity === 'shadow' ? '暗影大人' : '路人·席德') }}
              </span>
            </div>
            <button class="hud-toggle" type="button" @click="toggleHud">
              <el-icon :size="13"><component :is="hudExpanded ? ArrowUp : ArrowDown" /></el-icon>
              <span>{{ hudExpanded ? '合卷' : '阅卷' }}</span>
            </button>
          </div>

          <div ref="hudBodyRef" class="hud-body">
            <div class="hud-vitals">
              <div v-for="v in vitalItems" :key="v.key" class="vital">
                <div class="vital-head">
                  <span class="vital-name">{{ v.label }}</span>
                  <span class="vital-num" :class="{ low: statePanel[v.key] <= 30 }">{{ statePanel[v.key] }}</span>
                </div>
                <div class="vital-track">
                  <div class="vital-fill" :class="v.tone" :style="{ width: clampPercent(statePanel[v.key]) + '%' }"></div>
                </div>
              </div>
            </div>
            <div class="hud-supplies">
              <div v-for="s in supplyItems" :key="s.key" class="supply" :title="s.tip">
                <el-icon :size="13"><component :is="s.icon" /></el-icon>
                <span class="supply-label">{{ s.label }}</span>
                <span class="supply-num">{{ statePanel.supplies?.[s.key] ?? 0 }}</span>
              </div>
            </div>
          </div>

          <div ref="hudFooterRef" class="hud-footer">
            <div class="hud-task">
              <el-icon :size="13"><Flag /></el-icon>
              <span>此刻使命：{{ statePanel.active_task }}</span>
            </div>
            <div v-if="statePanel.relationships && Object.keys(statePanel.relationships).length" class="hud-bonds">
              <span
                v-for="(score, name) in vassalBonds"
                :key="'v-' + name"
                class="bond-chip is-loyal"
                :title="`${name} 的忠诚无需理由，也无需培养（恒为 100）`"
              >
                <svg class="bond-heart" viewBox="0 0 16 16" width="12" height="12" aria-hidden="true">
                  <path d="M8 14S1.5 9.8 1.5 5.6C1.5 3.5 3.1 2 5 2c1.2 0 2.3.6 3 1.6C8.7 2.6 9.8 2 11 2c1.9 0 3.5 1.5 3.5 3.6C14.5 9.8 8 14 8 14Z" fill="currentColor"/>
                </svg>
                {{ name }} <b>100</b>
              </span>
              <span v-for="(score, name) in externalBonds" :key="'e-' + name" class="bond-chip">
                <svg class="bond-heart" viewBox="0 0 16 16" width="12" height="12" aria-hidden="true">
                  <path d="M8 14S1.5 9.8 1.5 5.6C1.5 3.5 3.1 2 5 2c1.2 0 2.3.6 3 1.6C8.7 2.6 9.8 2 11 2c1.9 0 3.5 1.5 3.5 3.6C14.5 9.8 8 14 8 14Z" fill="currentColor"/>
                </svg>
                {{ name }} <b>{{ score }}</b>
              </span>
            </div>
          </div>
        </section>

        <div ref="messageAreaRef" class="message-area">
          <div v-if="messages.length === 0" class="empty-state">
            <h1 class="empty-title">欢迎坠入影之世界，<span class="title-latin">{{ username }}</span></h1>
            <p class="empty-desc">白日演路人，入夜掌暗影；世界是一出戏，她们只为你的谢幕而来。</p>
            <p class="empty-vow">影会褪去，但羁绊永不凋零。</p>
            <p class="empty-vow-echo">有人在代入，有人在想象，只有我陷入了回忆。</p>
            <button type="button" class="primary-btn" @click="switchStory(createStory)">
              <el-icon :size="15"><Plus /></el-icon>
              <span>拉开帷幕</span>
            </button>
            <div class="quick-prompts">
              <button
                v-for="(prompt, idx) in quickPrompts"
                :key="idx"
                type="button"
                class="prompt-chip"
                @click="sendPrompt(prompt.text)"
              >
                {{ prompt.text }}
              </button>
            </div>
          </div>

          <div
            v-for="(item, index) in messages"
            :key="index"
            :class="item.role"
            class="message-item"
            :data-msg-index="index"
          >
            <div v-if="item.role === 'user'" class="message-role-name">你</div>

            <!-- 用户消息：原样气泡 -->
            <div v-if="item.role === 'user'" class="message-bubble">
              <div class="message-content" v-html="formatMessage(item.content)"></div>
            </div>

            <!-- 旁白消息：长回复可折叠成缩略要点，右侧竖排小胶囊切换 -->
            <div v-else class="assistant-row">
              <div class="message-bubble" :class="{ 'is-folded': showDigest(index, item) }">
                <div v-if="!showDigest(index, item)" class="message-content" v-html="formatMessage(item.content)"></div>
                <div v-else class="digest">
                  <div class="digest-head">
                    <span class="digest-tag">缩略</span>
                    <span class="digest-meta">全文 {{ plainOf(item.content).length }} 字 · 已压成一段剧情梗概</span>
                  </div>
                  <!-- 首选：模型生成的连贯梗概（发生了什么、结果如何、眼下局势） -->
                  <p v-if="item.summary" class="digest-summary">{{ item.summary }}</p>
                  <!-- 兜底：旧记录没有梗概时，摘出关键几句 -->
                  <template v-else>
                    <p class="digest-fallback-note">这段还没生成梗概，先摘出关键几句给你：</p>
                    <ul class="digest-list">
                      <li v-for="(line, di) in digestOf(item.content).bullets" :key="di">{{ line }}</li>
                    </ul>
                  </template>
                  <!-- 文末的行动选项始终保留，折叠时也知道怎么往下推；点一下直接作为行动发出 -->
                  <div v-if="choicesOf(item.content).length" class="digest-options">
                    <span class="digest-options-label">
                      接下来你可以
                      <span class="digest-options-hint">{{ isLoading ? '影正在落笔，稍候再选' : '点选即发送' }}</span>
                    </span>
                    <ul class="digest-options-list">
                      <li v-for="(op, oi) in choicesOf(item.content)" :key="oi">
                        <button
                          type="button"
                          class="digest-option"
                          :class="{ 'is-free': op.free }"
                          :disabled="isLoading"
                          :title="op.free ? '自由行动：点我在输入框里写下你的做法' : `点击直接发送：${op.text}`"
                          @click="pickChoice(op)"
                        >
                          <i>{{ oi + 1 }}</i><span>{{ op.title }}</span>
                        </button>
                      </li>
                    </ul>
                  </div>
                  <button type="button" class="digest-more" @click="toggleFold(index)">展开全文 ↓</button>
                </div>
              </div>
              <button
                v-if="canFold(item.content) && !(isLoading && index === messages.length - 1)"
                type="button"
                class="fold-rail"
                :class="{ 'is-folded': showDigest(index, item) }"
                :title="showDigest(index, item) ? '展开这条长回复的全文' : '太长？收起为缩略要点'"
                :aria-label="showDigest(index, item) ? '展开全文' : '收起为缩略'"
                @click="toggleFold(index)"
              >
                <span class="fold-rail-text">{{ showDigest(index, item) ? '展开' : '缩略' }}</span>
              </button>
            </div>
          </div>
        </div>

        <footer class="input-area">
          <div class="input-wrapper">
            <div class="input-row">
              <el-input
                v-model="question"
                type="textarea"
                :autosize="{ minRows: 1, maxRows: 4 }"
                :disabled="isLoading"
                aria-label="输入你的行动或选项编号"
                placeholder="写下你的行动、编号或台词…… Enter 入场 · Shift+Enter 换行"
                class="chat-textarea"
                @keydown.enter.exact.prevent="chat"
              />
              <button
                :disabled="isLoading || !question.trim()"
                type="button"
                class="send-btn"
                aria-label="发送"
                title="发送"
                @click="chat"
              >
                <el-icon :size="18"><ArrowUp /></el-icon>
              </button>
            </div>
            <p class="input-hint">你写下的每一笔，都会改写局势、羁绊，和「暗影」被揭穿的风险——台下，有人在看。</p>
          </div>
        </footer>
      </main>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, nextTick, onMounted, onBeforeUnmount } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { gsap } from 'gsap'
import {
  ChatLineSquare,
  Plus,
  Search,
  Delete,
  Sunny,
  Moon,
  Location,
  Compass,
  Flag,
  ArrowUp,
  ArrowDown,
  Coin,
  Cloudy,
  FirstAidKit,
  MagicStick,
  Memo,
  Refresh,
  SwitchButton
} from '@element-plus/icons-vue'
import { marked } from 'marked'
import CharacterAvatar from './CharacterAvatar.vue'
import CharacterStandee from './CharacterStandee.vue'
import PageBackdrop from './PageBackdrop.vue'
import { theme } from '../composables/useTheme'
import { AUTO_FOLD_LEN, plainOf, canFold, digestOf, choicesOf } from '../utils/messageDigest.js'

// ===== 后端地址 =====
const API_BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8002'

// ===== 路由 =====
const router = useRouter()
const route = useRoute()

// ===== 用户 & 输入 =====
// 从 localStorage 读取登录时写入的用户名；默认固定账号名 Shadow
const DEFAULT_USERNAME = 'Shadow'
// 兼容改名前的旧缓存：本地还存着 cc 时自动切到新名字
const storedUsername = localStorage.getItem('username')
if (storedUsername === 'cc') localStorage.setItem('username', DEFAULT_USERNAME)
const username = ref(
  (storedUsername && storedUsername !== 'cc' ? storedUsername : '') ||
  route.query.username ||
  DEFAULT_USERNAME
)
const question = ref('')
const messages = ref([])
const isLoading = ref(false)
// 长回复折叠状态：{ [消息下标]: true } 表示已收起成缩略要点
const foldedMap = ref({})

// ===== 多轮对话 ID 管理 =====
// currentHistoryId：当前对话链【最新一条】的 history_id，下一轮作为 parent_id 传给后端
const currentHistoryId = ref(0)
// activeHistoryId：左侧历史菜单【根节点】的 history_id，用于高亮选中
const activeHistoryId = ref(null)

// ===== 历史记录菜单 =====
const searchKeyword = ref('')
const historyList = ref([]) // [{ historyId, title, time }]
const statePanel = ref(null) // 当前剧情的角色状态面板
const hudExpanded = ref(true)
// 头像随「暗影 / 路人」主题切换
const avatarAsset = computed(() => (theme.value === 'mob' ? 'sid-avatar' : 'shadow-avatar'))
// 当前身份对应的立绘素材；未进入剧情时留空，由组件随主题自动选择
const stageStandee = computed(() => {
  const identity = statePanel.value?.identity
  if (identity === 'shadow') return 'shadow-standee'
  if (identity === 'sid') return 'sid-standee'
  return ''
})
const rootRef = ref(null)
const hudRef = ref(null)
const hudBodyRef = ref(null)
const hudFooterRef = ref(null)
const phaseVeilRef = ref(null)
let motionCtx = null
let motionMM = null
let isSwitching = false

// 暗影庭园核心成员：对「暗影」忠诚恒为 100，不参与好感刷取
const SHADOW_VASSALS = new Set(['阿尔法', '贝塔', '伽玛', '戴尔塔', '伊普西隆', '泽塔', '纽'])
const vassalBonds = computed(() => {
  const rel = statePanel.value?.relationships || {}
  return Object.fromEntries(Object.entries(rel).filter(([name]) => SHADOW_VASSALS.has(name)))
})
const externalBonds = computed(() => {
  const rel = statePanel.value?.relationships || {}
  return Object.fromEntries(Object.entries(rel).filter(([name]) => !SHADOW_VASSALS.has(name)))
})

const vitalItems = [
  { key: 'hp', label: '命火', tone: 'hp' },
  { key: 'satiety', label: '饱腹', tone: 'satiety' },
  { key: 'energy', label: '气力', tone: 'energy' }
]
// 原著向物资：金币（活动资金）/ 史莱姆（战衣与黑刃原料）/ 伤药 / 魔道具 / 情报
const supplyItems = [
  { key: 'gold', label: '金币', icon: Coin, tip: '金币：影之强者的活动资金，原著一枚值十万戒尼' },
  { key: 'slime', label: '史莱姆', icon: Cloudy, tip: '史莱姆：暗影战衣、黑刃与拟态的原料，可吸收野生史莱姆补充' },
  { key: 'potion', label: '伤药', icon: FirstAidKit, tip: '伤药：负伤后的治疗用药' },
  { key: 'gadget', label: '魔道具', icon: MagicStick, tip: '魔道具：演出与潜入用的小道具，烟雾、照明、变声之类' },
  { key: 'intel', label: '情报', icon: Memo, tip: '情报：已掌握的线索与暗影庭园传回的密报' }
]
function clampPercent(value) {
  return Math.max(0, Math.min(100, Number(value) || 0))
}

const filteredHistoryList = computed(() => {
  if (!searchKeyword.value) return historyList.value
  return historyList.value.filter(item =>
    item.title.toLowerCase().includes(searchKeyword.value.toLowerCase())
  )
})

// ===== 快捷提示（未开剧情时点击会自动开启新剧情） =====
const quickPrompts = ref([
  { text: '1. 在学园继续演好不起眼的路人' },
  { text: '2. 入夜后，前往暗影庭园据点' },
  { text: '3. 召来阿尔法，核对教团的情报' }
])

// ===== DOM & SSE =====
const messageAreaRef = ref(null)
let currentEs = null

// ========== 工具函数 ==========
function scrollToBottom() {
  nextTick(() => {
    if (messageAreaRef.value) {
      messageAreaRef.value.scrollTop = messageAreaRef.value.scrollHeight
    }
  })
}

function formatMessage(content) {
  if (!content || typeof content !== 'string') return ''
  const html = marked.parse(content, { breaks: true, gfm: true })
  return html
    .replace(
      /【(系统|结算|环境警报|任务触发|提示|本幕随机判定)】/g,
      '<span class="sys-label">【$1】</span>'
    )
    // 整段都是「」台词的段落 → 毛笔念白段：只认「开头、」结尾且引号占比 ≥ 85%，避免误伤叙述里的零散引用
    .replace(/<p>([\s\S]*?)<\/p>/g, (block, inner) => {
      const plain = inner.replace(/<[^>]+>/g, '').trim()
      if (plain.length < 4 || plain.length > 160) return block
      if (!plain.startsWith('「') || !plain.endsWith('」')) return block
      const quoted = plain.match(/「[^」]*」/g) || []
      const ratio = quoted.join('').length / plain.length
      if (ratio < 0.85) return block
      return `<p class="roar-line">${inner}</p>`
    })
}

// ===== 长回复折叠 / 缩略 =====
// 正在流式生成的最后一条旁白永远展示全文，生成结束后再按长度决定是否自动收起
function showDigest(index, item) {
  if (item?.role !== 'assistant') return false
  if (!foldedMap.value[index]) return false
  if (isLoading.value && index === messages.value.length - 1) return false
  return canFold(item.content)
}

function toggleFold(index) {
  const next = { ...foldedMap.value }
  if (next[index]) delete next[index]
  else next[index] = true
  foldedMap.value = next
  nextTick(() => {
    scrollToBottom()
    if (prefersReducedMotion() || !messageAreaRef.value) return
    const host = messageAreaRef.value.querySelector(`.message-item[data-msg-index="${index}"]`)
    const target = host?.querySelector('.digest, .message-content')
    if (!target) return
    gsap.fromTo(
      target,
      { autoAlpha: 0, y: 6 },
      { autoAlpha: 1, y: 0, duration: 0.32, ease: 'power2.out', clearProps: 'transform,opacity,visibility' }
    )
  })
}

// 整段消息替换后（读档 / 新篇章）：清掉旧下标，并把过长的旁白自动收成缩略
function resetFoldForMessages() {
  const next = {}
  messages.value.forEach((m, i) => {
    if (m?.role === 'assistant' && plainOf(m.content).length >= AUTO_FOLD_LEN) next[i] = true
  })
  foldedMap.value = next
}

// ===== GSAP 动效（遵循 gsap-core / gsap-frameworks：scope + revert + reduced motion） =====
function prefersReducedMotion() {
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

function animateEntry(el, delay = 0) {
  if (!el || prefersReducedMotion()) return
  const isUser = el.classList?.contains('user')
  gsap.fromTo(
    el,
    { autoAlpha: 0, x: isUser ? 14 : 0, y: isUser ? 0 : 12 },
    {
      autoAlpha: 1,
      x: 0,
      y: 0,
      duration: 0.55,
      delay,
      ease: 'power3.out',
      overwrite: 'auto',
      clearProps: 'transform,opacity,visibility'
    }
  )
}

function animateHudPulse() {
  if (!hudRef.value || prefersReducedMotion()) return
  const phaseEl = hudRef.value.querySelector('.hud-phase')
  if (!phaseEl) return
  gsap.fromTo(
    phaseEl,
    { scale: 1.07 },
    { scale: 1, duration: 0.7, ease: 'power2.out', clearProps: 'transform' }
  )
}

// 昼夜切换：读取当前主题变量补间，暗影模式加深紫夜幕、路人模式叠暖金暮色
function themeVar(name) {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim()
}

watch(
  () => statePanel.value?.phase,
  (phase, prev) => {
    if (!phase || phase === prev || !rootRef.value) return
    const night = phase === 'night'
    const hudBg = themeVar(night ? '--hud-bg-night' : '--hud-bg')
    if (prefersReducedMotion()) {
      gsap.set(phaseVeilRef.value, { autoAlpha: night ? 1 : 0 })
      if (hudRef.value) gsap.set(hudRef.value, { clearProps: 'backgroundColor' })
      return
    }
    gsap.to(phaseVeilRef.value, {
      autoAlpha: night ? 1 : 0,
      duration: 0.9,
      ease: 'power2.inOut',
      overwrite: 'auto'
    })
    if (hudRef.value) {
      gsap.to(hudRef.value, {
        backgroundColor: hudBg,
        duration: 0.9,
        ease: 'power2.inOut',
        overwrite: 'auto',
        // 补间结束后交回 CSS，主题切换时不会被旧内联色卡住
        clearProps: 'backgroundColor'
      })
    }
  }
)

// HUD 详情折叠/展开：平滑高度动画
function toggleHud() {
  hudExpanded.value = !hudExpanded.value
  const targets = [hudBodyRef.value, hudFooterRef.value].filter(Boolean)
  if (prefersReducedMotion()) {
    targets.forEach(el => { el.style.display = hudExpanded.value ? '' : 'none' })
    return
  }
  targets.forEach((el, i) => {
    gsap.killTweensOf(el)
    if (hudExpanded.value) {
      el.style.display = ''
      gsap.fromTo(
        el,
        { height: 0, autoAlpha: 0 },
        {
          height: 'auto',
          autoAlpha: 1,
          duration: 0.38,
          delay: i * 0.04,
          ease: 'power3.out',
          clearProps: 'height,opacity,visibility'
        }
      )
    } else {
      gsap.to(el, {
        height: 0,
        autoAlpha: 0,
        duration: 0.3,
        delay: (1 - i) * 0.03,
        ease: 'power3.inOut',
        onComplete: () => { if (!hudExpanded.value) el.style.display = 'none' }
      })
    }
  })
}

// 剧情切换：旧叙事退场 → 执行切换 → 新叙事与消息交错入场
async function switchStory(action) {
  if (isSwitching) return
  isSwitching = true
  const targets = [messageAreaRef.value, hudRef.value].filter(Boolean)
  try {
    if (!prefersReducedMotion() && targets.length) {
      await gsap.to(targets, {
        autoAlpha: 0,
        y: 10,
        duration: 0.22,
        stagger: 0.04,
        ease: 'power2.in',
        overwrite: 'auto'
      })
    }
    await action()
    await nextTick()
    if (!prefersReducedMotion() && targets.length) {
      gsap.set(targets, { y: -6 })
      await gsap.to(targets, {
        autoAlpha: 1,
        y: 0,
        duration: 0.42,
        stagger: 0.05,
        ease: 'power3.out',
        clearProps: 'transform,opacity,visibility'
      })
      const items = messageAreaRef.value?.querySelectorAll('.message-item')
      if (items?.length) {
        gsap.fromTo(
          items,
          { autoAlpha: 0, y: 12 },
          {
            autoAlpha: 1,
            y: 0,
            duration: 0.45,
            stagger: Math.min(0.06, 0.5 / items.length),
            ease: 'power3.out',
            clearProps: 'transform,opacity,visibility'
          }
        )
      }
    }
    scrollToBottom()
  } finally {
    isSwitching = false
  }
}

function closeCurrentStream() {
  if (currentEs) {
    currentEs.close()
    currentEs = null
  }
  isLoading.value = false
}

// 后端时间 yyyy-MM-dd HH:mm:ss → 12-27 14:40
function shortTime(t) {
  if (!t) return ''
  const s = String(t)
  if (s.length >= 16) return s.slice(5, 16)
  return s
}

// 插入或更新左侧历史菜单
function upsertHistoryItem(historyId, title, time) {
  if (!historyId) return
  const idx = historyList.value.findIndex(x => x.historyId === historyId)
  const item = {
    historyId,
    title: title || '无名卷宗',
    time: time
      ? shortTime(time)
      : new Date()
          .toLocaleString('zh-CN', { hour12: false })
          .replace(/\//g, '-')
          .slice(5, 16)
  }
  if (idx >= 0) {
    historyList.value[idx] = item
  } else {
    historyList.value.unshift(item)
  }
}

// ========== 加载历史菜单 ==========
async function loadHistoryList() {
  try {
    const res = await fetch(
      `${API_BASE}/queryHistoryMenu?username=${encodeURIComponent(username.value)}`
    )
    const json = await res.json()
    if (json.code === 200 && Array.isArray(json.data)) {
      historyList.value = json.data.map(row => ({
        historyId: row.historyId,
        title: row.title || '无名卷宗',
        time: shortTime(row.time)
      }))
    }
  } catch (e) {
    console.warn('加载历史菜单失败:', e)
  }
}

onMounted(() => {
  loadHistoryList()
  if (!rootRef.value) return
  motionCtx = gsap.context(() => {}, rootRef.value)
  motionMM = gsap.matchMedia()
  motionMM.add('(prefers-reduced-motion: no-preference)', () => {
    gsap.from('.sidebar', { autoAlpha: 0, x: -10, duration: 0.6, ease: 'power3.out' })
    gsap.from('.chat-header', { autoAlpha: 0, y: -8, duration: 0.6, ease: 'power3.out' })
    const empty = rootRef.value?.querySelector('.empty-state')
    if (empty) {
      gsap.from(empty.children, {
        autoAlpha: 0,
        y: 14,
        duration: 0.7,
        stagger: 0.08,
        ease: 'power3.out'
      })
    }
  }, rootRef.value)
})

onBeforeUnmount(() => {
  closeCurrentStream()
  motionMM?.revert()
  motionCtx?.revert()
})

// ========== 聊天核心（SSE 流式） ==========
async function chat() {
  const myQuestion = question.value.trim()
  if (!myQuestion) return ElMessage.warning('你还没写下任何台词——影在等你开口')
  if (isLoading.value) return

  // 尚未开启剧情时，先自动创建一段新剧情并绑定存档
  if (!activeHistoryId.value) {
    await createStory()
    if (!activeHistoryId.value) return
  }

  closeCurrentStream()
  isLoading.value = true
  question.value = ''

  messages.value.push({ role: 'user', content: myQuestion })
  messages.value.push({ role: 'assistant', content: '', summary: '' })
  scrollToBottom()
  nextTick(() => {
    const items = messageAreaRef.value?.querySelectorAll('.message-item')
    if (items?.length >= 2) {
      animateEntry(items[items.length - 2])
      animateEntry(items[items.length - 1], 0.06)
    }
  })

  const aiMsgIndex = messages.value.length - 1
  let result = ''
  let finished = false

  // 记录本轮发送的 parent_id（0 表示新对话第一轮）
  const sentParentId = currentHistoryId.value || 0

  const params = new URLSearchParams({
    question: myQuestion,
    username: username.value,
    parent_id: String(sentParentId)
  })

  const es = new EventSource(`${API_BASE}/chat?${params.toString()}`)
  currentEs = es

  const finishStream = () => {
    if (finished) return
    finished = true
    es.close()
    if (currentEs === es) currentEs = null
    isLoading.value = false
    // 这一轮旁白太长？生成完毕后自动收成缩略要点，点右侧「展开」或卡片下方按钮看全文
    if (plainOf(result).length >= AUTO_FOLD_LEN) {
      foldedMap.value = { ...foldedMap.value, [aiMsgIndex]: true }
    }
    scrollToBottom()
  }

  es.onmessage = (e) => {
    const rawData = e.data
    if (rawData === '[DONE]') {
      finishStream()
      return
    }

    let parsed
    try {
      parsed = JSON.parse(rawData)
    } catch {
      result += rawData
      messages.value[aiMsgIndex].content = result
      scrollToBottom()
      return
    }

    // 状态面板实时更新
    if (parsed.state) {
      statePanel.value = parsed.state
      animateHudPulse()
    }

    // 长回复的缩略梗概：正文结束后由后端追加发送
    if (typeof parsed.summary === 'string' && parsed.summary) {
      messages.value[aiMsgIndex].summary = parsed.summary
    }

    // 兼容后端 historyId / history_id / _saved_history_id
    let newHistoryId = parsed.historyId || parsed.history_id || parsed._saved_history_id || null
    let chunk = parsed.content

    if (chunk && typeof chunk === 'object') {
      newHistoryId =
        newHistoryId || chunk.historyId || chunk._saved_history_id || chunk.history_id || null
      chunk = ''
    }

    if (newHistoryId) {
      currentHistoryId.value = newHistoryId
      if (sentParentId === 0) {
        activeHistoryId.value = newHistoryId
        upsertHistoryItem(newHistoryId, myQuestion)
      }
    }

    if (chunk === '[DONE]') {
      finishStream()
      return
    }

    if (typeof chunk === 'string' && chunk) {
      result += chunk
      messages.value[aiMsgIndex].content = result
      scrollToBottom()
    }
  }

  es.onerror = (err) => {
    console.error('SSE Error:', err)
    if (finished) return
    finished = true
    es.close()
    if (currentEs === es) currentEs = null
    isLoading.value = false
    if (!result) {
      messages.value[aiMsgIndex].content =
        '……影之回廊忽然沉寂了（服务器连接中断，请检查后端是否已启动）。'
    }
    scrollToBottom()
  }
}

function sendPrompt(text) {
  question.value = text
  chat()
}

// 缩略卡里的行动选项：点一下直接作为玩家这一轮的行动发出
function pickChoice(op) {
  if (isLoading.value) return
  if (op.free) {
    // 「自由行动」不替玩家落笔：把光标送进输入框，自己写
    nextTick(() => {
      const ta = document.querySelector('.chat-textarea textarea')
      ta?.focus()
      scrollToBottom()
    })
    return
  }
  sendPrompt(op.text)
}

// ========== 清空当前视图（不删除历史） ==========
function newChat() {
  closeCurrentStream()
  messages.value = []
  foldedMap.value = {}
  question.value = ''
  currentHistoryId.value = 0
  activeHistoryId.value = null
  statePanel.value = null
  scrollToBottom()
}

// ========== 开启一段新剧情（每人每段剧情一份独立存档） ==========
async function createStory() {
  closeCurrentStream()
  try {
    const res = await fetch(`${API_BASE}/role/create`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: username.value, role_name: username.value })
    })
    const json = await res.json()
    if (json.code !== 200 || !json.data?.historyId) {
      ElMessage.error(json.msg || '新篇章开启失败：请确认后端与 MySQL 正在运行')
      return
    }
    const hid = json.data.historyId
    currentHistoryId.value = hid
    activeHistoryId.value = hid
    statePanel.value = json.data.state || null
    messages.value = [{ role: 'assistant', content: json.data.opening || '' }]
    resetFoldForMessages()
    question.value = ''
    upsertHistoryItem(hid, '【新篇章】影之强者之路', '')
    await loadHistoryList()
    scrollToBottom()
  } catch (e) {
    console.error('开启新剧情失败:', e)
    ElMessage.error('无法触及影之回廊——请检查后端是否启动')
  }
}

// ========== 点击历史记录：还原整条对话链 ==========
async function conversationLog(historyId) {
  if (!historyId) return
  closeCurrentStream()

  activeHistoryId.value = historyId

  try {
    const res = await fetch(`${API_BASE}/conversationLog?historyId=${historyId}`)
    const json = await res.json()

    if (json.code === 200 && Array.isArray(json.data)) {
      messages.value = json.data
      resetFoldForMessages()
      currentHistoryId.value = json.lastHistoryId || historyId
      scrollToBottom()
      // 同步该剧情的存档状态
      const stateRes = await fetch(
        `${API_BASE}/role/state?username=${encodeURIComponent(username.value)}&historyId=${historyId}`
      )
      const stateJson = await stateRes.json()
      statePanel.value = stateJson.code === 200 ? stateJson.data : null
    } else {
      ElMessage.warning('加载历史记录失败')
    }
  } catch (e) {
    console.error('加载历史详情失败:', e)
    ElMessage.error('加载历史记录失败')
  }
}

// ========== 删除历史记录 ==========
async function deleteHistory(historyId) {
  try {
    await ElMessageBox.confirm('这段记忆，连同它之后的所有回响，都将一并消散。要抹去吗？', '抹去记忆', {
      type: 'warning',
      confirmButtonText: '抹去',
      cancelButtonText: '留下'
    })
  } catch {
    return
  }

  try {
    const res = await fetch(`${API_BASE}/handleDelete?historyId=${historyId}`)
    const json = await res.json()

    if (json.code === 200) {
      historyList.value = historyList.value.filter(x => x.historyId !== historyId)
      if (activeHistoryId.value === historyId) {
        switchStory(newChat)
      }
      ElMessage.success(`已抹去 ${json.data} 段记忆，影中再无人提起`)
    } else {
      ElMessage.error(json.msg || '删除失败')
    }
  } catch (e) {
    console.error('删除失败:', e)
    ElMessage.error('删除失败')
  }
}

// ========== 退出登录 ==========
async function handleLogout() {
  try {
    await ElMessageBox.confirm('要合上卷宗、暂时退场吗？', '暂别舞台', {
      type: 'warning',
      confirmButtonText: '退场',
      cancelButtonText: '再演片刻'
    })
  } catch {
    return
  }
  closeCurrentStream()
  statePanel.value = null
  localStorage.removeItem('username')
  router.push('/')
  ElMessage.success('你已退场——但影，仍会等你回来')
}
</script>

<style scoped>
/* 所有颜色、同心圆角、柔和紫光与魔力球氛围均取自全局 shadow / mob 主题变量 */
.chat-container {
  position: relative;
  display: flex;
  height: 100vh;
  width: 100%;
  overflow: hidden;
  background-color: var(--bg);
  background-image: var(--orb-glow);
  color: var(--ink);
  font-family: var(--el-font-family);
  -webkit-font-smoothing: antialiased;
}
.phase-veil {
  position: absolute;
  inset: 0;
  z-index: 0;
  pointer-events: none;
  opacity: 0;
  visibility: hidden;
  background: var(--veil);
}
.chat-frame {
  position: relative;
  z-index: 1;
  display: flex;
  height: 100%;
  width: 100%;
}

/* ===== 左侧剧情档案 ===== */
.sidebar {
  width: 248px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  background: var(--glass-bg);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  border-right: 1px solid var(--line);
}
.sidebar-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20px 16px 14px;
}
.sidebar-title {
  font-family: var(--font-display);
  font-size: 23px;
  font-weight: 900;
  line-height: 1.2;
  letter-spacing: 0.08em;
  color: var(--accent-text);
  text-shadow: var(--display-glow);
}
.new-chat-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 6px 14px;
  border: 1px solid var(--line-strong);
  border-radius: var(--radius-pill);
  background: var(--paper);
  color: var(--muted);
  font-size: 12px;
  cursor: pointer;
  transition: color 0.2s var(--ease), border-color 0.2s var(--ease), box-shadow 0.2s var(--ease), background-color 0.2s var(--ease);
}
.new-chat-btn:hover {
  color: var(--accent-text);
  border-color: var(--accent);
  background: var(--accent-soft);
  box-shadow: var(--glow);
}
.sidebar-search {
  padding: 0 16px 12px;
}
.sidebar-search :deep(.el-input__wrapper) {
  background: var(--paper);
  box-shadow: none;
  border: 1px solid var(--line);
  border-radius: var(--radius-pill);
  padding: 1px 14px;
  transition: border-color 0.2s var(--ease), box-shadow 0.2s var(--ease);
}
.sidebar-search :deep(.el-input__wrapper.is-focus) {
  border-color: var(--accent);
  box-shadow: var(--glow);
}
.sidebar-search :deep(.el-input__inner) {
  color: var(--ink);
  font-size: 13px;
}
.sidebar-search :deep(.el-input__inner::placeholder) {
  color: var(--placeholder);
}
.history-list {
  flex: 1;
  overflow-y: auto;
  padding: 0 8px;
}
.history-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 48px 16px;
  text-align: center;
  color: var(--muted);
  font-size: 13px;
}
.history-empty p {
  margin: 0;
  color: var(--ink);
}
.history-empty span {
  font-size: 12px;
}
.history-item {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 10px 12px;
  margin-bottom: 4px;
  border: 1px solid transparent;
  border-radius: var(--radius-row);
  background: transparent;
  text-align: left;
  font-family: inherit;
  cursor: pointer;
  transition: background-color 0.28s var(--ease), border-color 0.28s var(--ease), box-shadow 0.28s var(--ease);
}
.history-item:hover {
  background: var(--surface-2);
  border-color: var(--line);
}
.history-item.active {
  background: var(--accent-soft);
  border-color: var(--line-strong);
  box-shadow: var(--soft-shadow-sm);
}
.history-icon {
  color: var(--muted);
  flex-shrink: 0;
}
.history-item.active .history-icon {
  color: var(--accent-text);
}
.history-content {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.history-title {
  font-size: 13px;
  color: var(--ink);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.history-time {
  font-size: 11px;
  color: var(--muted);
  font-variant-numeric: tabular-nums;
}
.history-delete {
  color: var(--muted);
  opacity: 0;
  cursor: pointer;
  transition: opacity 0.2s, color 0.2s;
}
.history-item:hover .history-delete {
  opacity: 1;
}
.history-delete:hover {
  color: var(--crimson-bright);
}
.sidebar-footer {
  padding: 14px 16px;
  border-top: 1px solid var(--line);
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.user-info {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}
.user-info :deep(.char-avatar) {
  flex-shrink: 0;
}
.user-name {
  flex: 1;
  min-width: 0;
  font-family: var(--font-num);
  font-size: 14px;
  font-weight: 700;
  letter-spacing: 0.06em;
  color: var(--ink);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.footer-actions {
  display: flex;
  gap: 6px;
}
.footer-actions :deep(.el-button) {
  background: var(--paper);
  border-color: var(--line);
  color: var(--muted);
  border-radius: var(--radius-circle) !important;
}
.footer-actions :deep(.el-button:hover) {
  background: var(--accent-soft);
  color: var(--accent-text);
  border-color: var(--accent);
  box-shadow: var(--glow);
}

/* ===== 主区域 ===== */
.main-area {
  position: relative;
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
}
/* 所有内容层均在立绘装饰与页面背景之上（z-index 低于内容） */
.chat-header,
.hud,
.message-area,
.input-area {
  position: relative;
  z-index: 1;
}
/* 空状态立绘：靠右停靠，遮罩朝左侧文字方向淡出 */
.empty-standee.char-standee {
  top: auto;
  bottom: 0;
  right: 0;
  height: min(78vh, 680px);
  width: min(46%, 520px);
  z-index: 0;
  pointer-events: none;
}
@media (max-width: 760px) {
  .empty-standee.char-standee {
    width: min(78%, 380px);
    height: min(56vh, 460px);
  }
}
.chat-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 15px 28px;
  background: var(--glass-bg);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  border-bottom: 1px solid var(--line);
}
.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}
/* 黑底白字 + 绯红细边 + 柔和紫光胶囊：动画标题的冲击感 */
.header-title {
  display: inline-block;
  padding: 4px 20px 6px;
  background: var(--title-bg);
  color: var(--title-ink);
  border: 1px solid rgba(220, 38, 38, 0.48);
  border-radius: var(--radius-pill);
  box-shadow: var(--soft-shadow-sm);
  font-family: var(--font-display);
  font-size: 23px;
  font-weight: 900;
  line-height: 1.15;
  letter-spacing: 0.08em;
}
.header-sub {
  font-family: var(--font-drama);
  font-size: 12.5px;
  font-weight: 700;
  letter-spacing: 0.14em;
  color: var(--accent-text);
}
.header-btn {
  padding: 6px 15px;
  border: 1px solid var(--line-strong);
  border-radius: var(--radius-pill);
  background: var(--paper);
  color: var(--muted);
  font-size: 12px;
  cursor: pointer;
  transition: color 0.2s var(--ease), border-color 0.2s var(--ease), background-color 0.2s var(--ease), box-shadow 0.2s var(--ease);
}
.header-btn:hover {
  color: var(--accent-text);
  border-color: var(--accent);
  background: var(--accent-soft);
  box-shadow: var(--glow);
}

/* ===== 状态档案 HUD（魔力屏障质感） ===== */
.hud {
  margin: 12px 20px 0;
  background: var(--hud-bg);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid var(--line);
  border-radius: var(--radius-card-sm);
  box-shadow: var(--soft-shadow-sm);
  padding: 12px 24px 13px;
  font-size: 12px;
  color: var(--muted);
}
.hud.is-night {
  background: var(--hud-bg-night);
  border-color: var(--line-strong);
}
.hud-bar {
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}
.hud-meta {
  display: flex;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
}
.hud-phase {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-family: var(--font-num);
  font-weight: 700;
  letter-spacing: 0.03em;
  color: var(--crimson-bright);
}
.hud.is-night .hud-phase {
  color: var(--accent-text);
}
.hud-location {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--ink);
}
.hud-night-note {
  color: var(--accent-text);
  font-size: 12px;
}
.note-fade-enter-active,
.note-fade-leave-active {
  transition: opacity 0.35s var(--ease), transform 0.35s var(--ease);
}
.note-fade-enter-from,
.note-fade-leave-to {
  opacity: 0;
  transform: translateY(-3px);
}
.hud-identity {
  display: flex;
  align-items: center;
  gap: 9px;
  margin-left: auto;
}
.hud-avatar {
  flex-shrink: 0;
}
.hud-identity-label {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--muted);
}
/* 身份徽章：黑底白字 + 绯红细边胶囊，夜里「暗影大人」带紫光 */
.hud-identity-badge {
  display: inline-block;
  padding: 1px 14px 3px;
  background: var(--title-bg);
  color: var(--title-ink);
  border: 1px solid rgba(220, 38, 38, 0.48);
  border-radius: var(--radius-pill);
  box-shadow: var(--soft-shadow-sm);
  font-family: var(--font-display);
  font-size: 17px;
  font-weight: 900;
  line-height: 1.3;
  letter-spacing: 0.08em;
  white-space: nowrap;
}
.hud-identity-badge.is-shadow {
  box-shadow: var(--glow);
}
.hud-toggle {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 4px 12px;
  border: 1px solid var(--line);
  border-radius: var(--radius-pill);
  background: var(--paper);
  color: var(--muted);
  font-size: 11px;
  cursor: pointer;
  transition: color 0.2s, border-color 0.2s, box-shadow 0.2s;
}
.hud-toggle:hover {
  color: var(--accent-text);
  border-color: var(--accent);
  box-shadow: var(--glow);
}
.hud-body {
  display: flex;
  align-items: center;
  gap: 24px;
  flex-wrap: wrap;
  margin-top: 11px;
  padding-top: 11px;
  border-top: 1px solid var(--line);
  overflow: hidden;
}
.hud-vitals {
  display: flex;
  gap: 18px;
  flex: 1 1 280px;
  max-width: 340px;
}
.vital {
  flex: 1;
  min-width: 70px;
}
.vital-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 5px;
  font-size: 11px;
  color: var(--muted);
}
.vital-num {
  font-family: var(--font-num);
  font-weight: 700;
  letter-spacing: 0.02em;
  color: var(--ink);
  font-variant-numeric: tabular-nums;
}
.vital-num.low {
  color: var(--crimson-bright);
}
.vital-track {
  height: 5px;
  border-radius: var(--radius-pill);
  background: var(--surface-2);
  overflow: hidden;
}
.vital-fill {
  height: 100%;
  border-radius: var(--radius-pill);
  box-shadow: 0 0 10px rgba(168, 85, 247, 0.35);
  transition: width 0.4s var(--ease);
}
.vital-fill.hp { background: var(--crimson); }
.vital-fill.satiety { background: var(--gold); }
.vital-fill.energy { background: var(--accent); }
.hud-supplies {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}
.supply {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: var(--muted);
  font-size: 12px;
}
.supply-num {
  font-family: var(--font-num);
  color: var(--ink);
  font-weight: 700;
  letter-spacing: 0.02em;
  font-variant-numeric: tabular-nums;
}
.hud-footer {
  display: flex;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
  margin-top: 10px;
  overflow: hidden;
}
.hud-task {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  color: var(--ink);
  font-size: 12px;
}
.hud-task :deep(.el-icon) {
  color: var(--accent-text);
}
.hud-bonds {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  margin-left: auto;
}
.bond-chip {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 12px;
  background: var(--crimson-soft);
  border: 1px solid var(--crimson);
  border-radius: var(--radius-pill);
  box-shadow: var(--soft-shadow-sm);
  color: var(--crimson-bright);
  font-size: 12px;
  font-weight: 600;
}
.bond-heart {
  color: var(--crimson-bright);
  flex-shrink: 0;
}
.bond-chip b {
  font-family: var(--font-num);
  font-weight: 700;
  letter-spacing: 0.02em;
  font-variant-numeric: tabular-nums;
}
/* 七影忠诚：满值 100，紫罗兰标识，与外部渐进羁绊区分 */
.bond-chip.is-loyal {
  background: var(--accent-soft);
  border-color: var(--accent);
  color: var(--accent-text);
}
.bond-chip.is-loyal .bond-heart {
  color: var(--accent-text);
}

/* ===== 叙事区 ===== */
.message-area {
  flex: 1;
  overflow-y: auto;
  padding: 24px 32px 16px;
  background: transparent;
}
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  justify-content: center;
  min-height: 100%;
  max-width: 520px;
  margin: 0 auto;
}
.empty-title {
  display: inline-block;
  margin: 0 0 14px;
  padding: 7px 24px 10px;
  background: var(--title-bg);
  color: var(--title-ink);
  border: 1px solid rgba(220, 38, 38, 0.48);
  border-radius: var(--radius-pill);
  box-shadow: var(--soft-shadow);
  font-family: var(--font-display);
  font-size: 34px;
  line-height: 1.28;
  font-weight: 900;
  letter-spacing: 0.03em;
  text-align: center;
}
/* 用户名走 Cinzel 罗马雕刻体，与毛笔中文形成「洋气中二」的反差 */
.empty-title .title-latin {
  font-family: var(--font-num);
  font-weight: 900;
  font-size: 0.82em;
  letter-spacing: 0.06em;
  color: #f5d0fe;
  text-shadow: 0 0 18px rgba(192, 132, 252, 0.6);
}
.empty-desc {
  margin: 0 0 12px;
  font-family: var(--font-drama);
  font-size: 15px;
  font-weight: 500;
  line-height: 1.8;
  letter-spacing: 0.04em;
  color: var(--muted);
}
.empty-vow {
  margin: 0 0 10px;
  padding: 5px 20px 8px;
  background: var(--surface);
  border: 1px solid var(--line-strong);
  border-radius: var(--radius-pill);
  box-shadow: var(--soft-shadow-sm);
  font-family: var(--font-display);
  font-size: 18px;
  font-weight: 900;
  line-height: 1.4;
  letter-spacing: 0.06em;
  color: var(--accent-text);
}
.empty-vow-echo {
  margin: 0 0 28px;
  padding-left: 4px;
  font-family: var(--font-drama);
  font-size: 12.5px;
  line-height: 1.75;
  letter-spacing: 0.05em;
  color: var(--muted);
}
.primary-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 6px 26px 8px;
  border: 1px solid var(--crimson-bright);
  border-radius: var(--radius-pill);
  background: var(--crimson);
  box-shadow: var(--soft-shadow);
  color: #ffffff;
  font-family: var(--font-display);
  font-size: 21px;
  font-weight: 900;
  line-height: 1.35;
  letter-spacing: 0.12em;
  cursor: pointer;
  transition: background-color 0.2s var(--ease), box-shadow 0.2s var(--ease);
}
.primary-btn:hover {
  background: var(--crimson-bright);
  box-shadow: var(--glow);
}
.quick-prompts {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 28px;
}
.prompt-chip {
  padding: 7px 17px 8px;
  border: 1px solid var(--line);
  border-radius: var(--radius-pill);
  background: var(--paper);
  color: var(--muted);
  font-family: var(--font-mob);
  font-size: 13px;
  font-weight: 400;
  letter-spacing: 0.03em;
  cursor: pointer;
  transition: color 0.2s var(--ease), border-color 0.2s var(--ease), background-color 0.2s var(--ease), box-shadow 0.2s var(--ease);
}
.prompt-chip:hover {
  color: var(--accent-text);
  border-color: var(--accent);
  background: var(--accent-soft);
  box-shadow: var(--glow);
}

.message-item {
  max-width: 760px;
  margin: 0 auto 24px;
}
/* 旁白：玻璃拟态魔力屏障 + 柔和紫光 */
.message-item.assistant .message-bubble {
  background: var(--glass-bg);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  border: 1px solid var(--line-strong);
  border-radius: var(--radius-card-sm);
  box-shadow: var(--soft-shadow);
  padding: 18px 24px;
  color: var(--ink);
  font-family: var(--font-mob);
  font-size: 16px;
  line-height: 1.92;
  letter-spacing: 0.015em;
  word-break: break-word;
}
.message-item.user {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
}

/* 旁白行：左侧气泡 + 右侧竖排折叠胶囊 */
.assistant-row {
  display: flex;
  align-items: flex-start;
  gap: 10px;
}
.assistant-row .message-bubble {
  flex: 1;
  min-width: 0;
}
.fold-rail {
  flex: none;
  margin-top: 16px;
  padding: 11px 6px 12px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: 1px solid var(--line-strong);
  border-radius: var(--radius-pill);
  background: var(--glass-bg);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  color: var(--accent-text);
  font-family: var(--font-mob);
  font-size: 12px;
  font-weight: 600;
  line-height: 1;
  letter-spacing: 0.22em;
  writing-mode: vertical-rl;
  cursor: pointer;
  box-shadow: var(--soft-shadow-sm);
  transition: color 0.2s var(--ease), border-color 0.2s var(--ease), background-color 0.2s var(--ease), box-shadow 0.2s var(--ease), transform 0.2s var(--ease);
}
.fold-rail:hover {
  color: var(--ink);
  border-color: var(--accent);
  background: var(--accent-soft);
  box-shadow: var(--glow);
  transform: translateY(-1px);
}
.fold-rail.is-folded {
  color: var(--ink);
  border-color: var(--accent);
  background: var(--accent-soft);
  box-shadow: 0 0 0 3px var(--accent-soft), var(--glow);
}

/* 缩略卡片：取代长文展示 */
.message-item.assistant .message-bubble.is-folded {
  padding: 16px 20px 14px;
}
.digest-head {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 11px;
}
.digest-tag {
  display: inline-flex;
  align-items: center;
  padding: 2px 12px 3px;
  border: 1px solid var(--accent);
  border-radius: var(--radius-pill);
  background: var(--accent-soft);
  color: var(--accent-text);
  font-family: var(--font-mob);
  font-size: 12px;
  letter-spacing: 0.16em;
  box-shadow: var(--glow);
}
.digest-meta {
  color: var(--muted);
  font-family: var(--font-mob);
  font-size: 12.5px;
  letter-spacing: 0.03em;
}
.digest-summary {
  margin: 0;
  padding: 1px 2px 2px;
  color: var(--ink);
  font-family: var(--font-mob);
  font-size: 15.5px;
  line-height: 1.9;
  letter-spacing: 0.02em;
  word-break: break-word;
}
.digest-fallback-note {
  margin: 0 0 8px;
  color: var(--muted);
  font-family: var(--font-mob);
  font-size: 12px;
  letter-spacing: 0.03em;
}
.digest-options {
  margin-top: 13px;
  padding-top: 11px;
  border-top: 1px dashed var(--line-strong);
}
.digest-options-label {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 4px 10px;
  margin-bottom: 8px;
  color: var(--accent-text);
  font-family: var(--font-mob);
  font-size: 12.5px;
  letter-spacing: 0.14em;
}
.digest-options-hint {
  color: var(--muted);
  font-size: 11.5px;
  letter-spacing: 0.06em;
}
.digest-options-list {
  margin: 0;
  padding: 0;
  list-style: none;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.digest-option {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 4px 14px 5px 5px;
  border: 1px solid var(--line);
  border-radius: var(--radius-pill);
  background: var(--surface-2);
  color: var(--ink);
  font-family: var(--font-mob);
  font-size: 13px;
  line-height: 1.5;
  letter-spacing: 0.02em;
  cursor: pointer;
  transition: border-color 0.2s var(--ease), background-color 0.2s var(--ease), box-shadow 0.2s var(--ease), color 0.2s var(--ease), transform 0.2s var(--ease);
}
.digest-option:hover:not(:disabled) {
  border-color: var(--accent);
  background: var(--accent-soft);
  color: var(--accent-text);
  box-shadow: var(--glow);
  transform: translateY(-1px);
}
.digest-option:active:not(:disabled) {
  transform: translateY(0);
  box-shadow: var(--glow-strong);
}
.digest-option:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}
.digest-option:disabled {
  cursor: wait;
  opacity: 0.55;
}
.digest-option.is-free {
  border-style: dashed;
}
.digest-option i {
  font-style: normal;
  flex: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: var(--accent-soft);
  color: var(--accent-text);
  font-family: var(--font-num);
  font-size: 11px;
  font-weight: 700;
  transition: background-color 0.2s var(--ease), color 0.2s var(--ease);
}
.digest-option:hover:not(:disabled) i {
  background: var(--accent);
  color: #fff;
}
.digest-list {
  margin: 0;
  padding: 0;
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 7px;
}
.digest-list li {
  position: relative;
  padding-left: 19px;
  color: var(--ink);
  font-family: var(--font-mob);
  font-size: 15px;
  line-height: 1.72;
  letter-spacing: 0.015em;
  word-break: break-word;
}
.digest-list li::before {
  content: '';
  position: absolute;
  left: 3px;
  top: 0.64em;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--accent), #EF4444);
  box-shadow: 0 0 8px var(--accent);
  opacity: 0.85;
}
.digest-more {
  margin-top: 12px;
  padding: 5px 16px 6px;
  border: 1px dashed var(--line-strong);
  border-radius: var(--radius-pill);
  background: transparent;
  color: var(--accent-text);
  font-family: var(--font-mob);
  font-size: 12.5px;
  letter-spacing: 0.08em;
  cursor: pointer;
  transition: color 0.2s var(--ease), border-color 0.2s var(--ease), background-color 0.2s var(--ease);
}
.digest-more:hover {
  color: var(--ink);
  border-style: solid;
  border-color: var(--accent);
  background: var(--accent-soft);
}
.message-role-name {
  font-family: var(--font-mob);
  font-size: 11.5px;
  letter-spacing: 0.1em;
  color: var(--muted);
  margin-bottom: 5px;
}
.message-item.user .message-bubble {
  display: inline-block;
  max-width: 78%;
  padding: 10px 18px;
  border: 1px solid var(--accent);
  border-radius: var(--radius-card-sm);
  box-shadow: var(--soft-shadow-sm);
  background: var(--accent-soft);
  color: var(--ink);
  font-family: var(--font-mob);
  font-size: 15px;
  line-height: 1.78;
  letter-spacing: 0.015em;
  word-break: break-word;
}
.message-content :deep(.sys-label) {
  font-family: var(--font-mob);
  font-weight: 800;
  letter-spacing: 0.06em;
  color: var(--accent-text);
}
.message-content :deep(p) {
  margin: 0 0 12px;
}
.message-content :deep(p:last-child) {
  margin-bottom: 0;
}
.message-content :deep(strong) {
  font-family: var(--font-mob);
  color: var(--accent-text);
  font-weight: 900;
  letter-spacing: 0.02em;
}
/* 暗影剧场念白：整段「」台词 → 毛笔大字 + 紫光舞台 + 绯红细边圆角卡
   v-html 注入的节点不带 scoped 属性，必须用 :deep() 才能命中 */
.message-content :deep(.roar-line) {
  position: relative;
  margin: 16px 0;
  padding: 11px 20px 13px 24px;
  font-family: var(--font-roar);
  font-size: 1.72em;
  font-weight: 400;
  line-height: 1.5;
  letter-spacing: 0.06em;
  color: var(--roar-ink);
  background: var(--roar-bg);
  border: 1px solid var(--roar-border);
  border-radius: var(--radius-inner);
  box-shadow: inset 0 0 26px rgba(124, 58, 237, 0.08);
  text-shadow: var(--roar-glow);
  word-break: break-word;
}
.message-content :deep(ul),
.message-content :deep(ol) {
  margin: 8px 0;
  padding-left: 20px;
}
.message-content :deep(li) {
  margin-bottom: 4px;
}
.message-content :deep(code) {
  padding: 2px 9px;
  border: 1px solid var(--line);
  border-radius: var(--radius-pill);
  background: var(--surface-2);
  font-size: 0.9em;
}

/* ===== 输入区 ===== */
.input-area {
  padding: 12px 32px 16px;
  background: var(--glass-bg);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  border-top: 1px solid var(--line);
}
.input-wrapper {
  max-width: 760px;
  margin: 0 auto;
}
.input-row {
  display: flex;
  align-items: center;
  gap: 10px;
}
.chat-textarea {
  flex: 1;
}
.chat-textarea :deep(.el-textarea__inner) {
  background: var(--paper);
  border: 1px solid var(--line-strong);
  border-radius: var(--radius-input);
  box-shadow: var(--soft-shadow-sm);
  padding: 12px 22px;
  color: var(--ink);
  font-family: var(--font-mob);
  font-size: 15px;
  letter-spacing: 0.015em;
  line-height: 1.7;
  resize: none;
  transition: border-color 0.25s var(--ease), box-shadow 0.25s var(--ease);
}
.chat-textarea :deep(.el-textarea__inner:focus) {
  border-color: var(--accent);
  box-shadow: var(--glow), var(--soft-shadow-sm);
}
.chat-textarea :deep(.el-textarea__inner::placeholder) {
  color: var(--placeholder);
}
/* 发送键：绯红魔力球正圆 */
.send-btn {
  flex-shrink: 0;
  display: grid;
  place-items: center;
  width: 44px;
  height: 44px;
  padding: 0;
  border: 1px solid var(--crimson-bright);
  border-radius: var(--radius-circle);
  background: radial-gradient(circle at 32% 28%, var(--crimson-bright), var(--crimson));
  box-shadow: var(--soft-shadow);
  color: #ffffff;
  cursor: pointer;
  transition: background-color 0.2s var(--ease), box-shadow 0.2s var(--ease), transform 0.2s var(--ease);
}
.send-btn:hover:not(:disabled) {
  box-shadow: var(--glow-strong);
  transform: translateY(-1px);
}
.send-btn:disabled {
  background: var(--surface-2);
  border-color: var(--line);
  color: var(--muted);
  box-shadow: none;
  cursor: not-allowed;
  transform: none;
}
.input-hint {
  margin: 8px 0 0;
  font-family: var(--font-mob);
  font-size: 11.5px;
  letter-spacing: 0.03em;
  color: var(--muted);
}

@media (max-width: 760px) {
  .sidebar { width: 64px; }
  .sidebar-title, .new-chat-btn span, .sidebar-search, .history-content, .history-empty, .user-name, .footer-actions { display: none; }
  .sidebar-header { justify-content: center; padding: 16px 8px; }
  .history-item { justify-content: center; }
  .sidebar-footer { justify-content: center; }
  .chat-header, .message-area, .input-area { padding-left: 16px; padding-right: 16px; }
  .hud { margin: 10px 12px 0; padding: 12px 16px 13px; }
  .header-sub, .hud-night-note { display: none; }
  .hud-identity { margin-left: 0; }
  .empty-title { font-size: 24px; padding: 6px 16px 8px; }
  .message-content :deep(.roar-line) { font-size: 1.34em; padding: 9px 15px 11px 17px; letter-spacing: 0.05em; }
  .assistant-row { gap: 6px; }
  .fold-rail { margin-top: 12px; padding: 9px 4px 10px; font-size: 11px; letter-spacing: 0.16em; }
  .message-item.assistant .message-bubble.is-folded { padding: 13px 15px 12px; }
  .digest-list li { font-size: 14px; }
  .chat-textarea :deep(.el-textarea__inner) { padding: 10px 18px; font-size: 14px; }
  .send-btn { width: 40px; height: 40px; }
}
@media (prefers-reduced-motion: reduce) {
  .vital-fill, .new-chat-btn, .header-btn, .prompt-chip,
  .primary-btn, .send-btn, .history-item, .fold-rail, .digest-more, .digest-option, .note-fade-enter-active, .note-fade-leave-active {
    transition: none;
  }
}
</style>
