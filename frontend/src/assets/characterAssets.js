import { computed, ref, watch } from 'vue'

/**
 * 角色 / 背景素材约定路径清单
 * ---------------------------------------------------------------------------
 * 约定规则：
 *   角色立绘、头像 PNG → /assets/characters/<key>.png
 *   页面背景 PNG      → /assets/backgrounds/<key>.png
 *
 * 加载优先级：preferred（透明 PNG）→ fallback（现有 JPG 兼容）→ 占位。
 * 后续把透明 PNG 按约定路径放进 public/assets/ 即可自动生效，无需改组件代码。
 *
 * 混合模式：
 *   透明 PNG 使用 screen / lighten 融入紫罗兰光晕与渐变底；
 *   当前提供的 JPG 带实色底（白底 / 暖底），无法真正抠底，回退为 normal 低透明度
 *   + 遮罩淡出的柔光剪影，避免在 screen 下发白压过文字；透明 PNG 到位后自动切回。
 */

export const CHARACTER_ASSETS = {
  'shadow-standee': {
    label: '暗影大人 · 立绘',
    preferred: '/assets/characters/shadow-standee.png',
    fallback: '/assets/characters/shadow-standee.jpg',
    source: '暗影大人2.JPG',
    glyph: '影',
    blendPng: 'screen',
    /* 亮底 JPG 在深紫底上无法真正抠底，回退为低透明度柔光剪影，避免白框 */
    blendFallback: 'normal'
  },
  'shadow-avatar': {
    label: '暗影大人 · 头像',
    preferred: '/assets/characters/shadow-avatar.png',
    fallback: '/assets/characters/shadow-avatar.jpg',
    source: '暗影大人帅脸.JPG',
    glyph: '影',
    blendPng: 'screen',
    blendFallback: 'screen'
  },
  'sid-standee': {
    label: '路人席德 · 立绘',
    preferred: '/assets/characters/sid-standee.png',
    fallback: '/assets/characters/sid-standee.jpg',
    source: '暗影大人路人时候侧脸.JPG',
    glyph: '席',
    blendPng: 'lighten',
    blendFallback: 'normal'
  },
  'sid-avatar': {
    label: '路人席德 · 头像',
    preferred: '/assets/characters/sid-avatar.png',
    fallback: '/assets/characters/sid-avatar.jpg',
    source: '暗影大人路人时候帅脸.JPG',
    glyph: '席',
    blendPng: 'lighten',
    blendFallback: 'normal'
  },
  'shadow-key-visual': {
    label: '暗影庭园 · 主视觉',
    preferred: '/assets/backgrounds/shadow-key-visual.png',
    fallback: '/assets/backgrounds/shadow-key-visual.jpg',
    source: '暗影大人.JPG',
    glyph: '影',
    blendPng: 'screen',
    blendFallback: 'screen'
  },
  'shadow-garden': {
    label: '暗影庭园 · 据点背景',
    preferred: '/assets/backgrounds/shadow-garden.png',
    fallback: '',
    source: '',
    glyph: '庭',
    blendPng: 'screen',
    blendFallback: 'multiply'
  },
  'midgar-academy': {
    label: '米德加魔剑士学园 · 背景',
    preferred: '/assets/backgrounds/midgar-academy.png',
    fallback: '',
    source: '',
    glyph: '学',
    blendPng: 'lighten',
    blendFallback: 'normal'
  }
}

/** 尚未补齐透明 PNG 的约定路径清单（供开发排查 / README 使用） */
export const MISSING_PNG_LIST = Object.entries(CHARACTER_ASSETS)
  .filter(([, item]) => item.preferred)
  .map(([key, item]) => ({
    key,
    label: item.label,
    path: item.preferred,
    hasFallback: Boolean(item.fallback),
    source: item.source || null
  }))

const probeCache = new Map()

/** 轻量图片存在性探测，结果按 URL 缓存，避免重复 404 */
export function probeImage(url) {
  if (!url) return Promise.resolve(false)
  if (probeCache.has(url)) return probeCache.get(url)
  const result = new Promise((resolve) => {
    const img = new Image()
    img.onload = () => resolve(true)
    img.onerror = () => resolve(false)
    img.src = url
  })
  probeCache.set(url, result)
  return result
}

/**
 * 响应式解析素材：PNG → JPG 回退 → 占位
 * @param {import('vue').MaybeRefOrGetter<string | object>} assetKey
 */
export function useAsset(assetKey) {
  const entry = computed(() => {
    const value = typeof assetKey === 'function' ? assetKey() : (assetKey?.value ?? assetKey)
    if (!value) return null
    if (typeof value === 'string') return CHARACTER_ASSETS[value] || null
    return value
  })

  const resolved = ref({ src: '', kind: 'placeholder', blend: 'screen', entry: null })

  watch(
    entry,
    async (item) => {
      if (!item) {
        resolved.value = { src: '', kind: 'placeholder', blend: 'screen', entry: null }
        return
      }
      if (await probeImage(item.preferred)) {
        resolved.value = {
          src: item.preferred,
          kind: 'png',
          blend: item.blendPng || 'screen',
          entry: item
        }
        return
      }
      if (item.fallback && await probeImage(item.fallback)) {
        resolved.value = {
          src: item.fallback,
          kind: 'jpg',
          blend: item.blendFallback || 'screen',
          entry: item
        }
        return
      }
      resolved.value = {
        src: '',
        kind: 'placeholder',
        blend: item.blendPng || 'screen',
        entry: item
      }
    },
    { immediate: true }
  )

  return { asset: resolved, entry }
}
