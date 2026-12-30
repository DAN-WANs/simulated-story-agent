import { ref, watch } from 'vue'

const STORAGE_KEY = 'shadow-theme'
const VALID = ['shadow', 'mob']

function readStored() {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)
    return VALID.includes(saved) ? saved : 'shadow'
  } catch {
    // 移动端与首次访问默认优先暗影模式（AMOLED 省电且沉浸）
    return 'shadow'
  }
}

// 模块级单例：任意组件 import 后共享同一主题状态
export const theme = ref(readStored())

export function applyTheme(next) {
  const name = VALID.includes(next) ? next : 'shadow'
  document.documentElement.setAttribute('data-theme', name)
  const meta = document.querySelector('meta[name="theme-color"]')
  if (meta) meta.setAttribute('content', name === 'shadow' ? '#0a0510' : '#fdf6e3')
  try {
    localStorage.setItem(STORAGE_KEY, name)
  } catch {
    // 隐私模式下 localStorage 不可用时静默降级
  }
}

export function setTheme(next) {
  theme.value = VALID.includes(next) ? next : 'shadow'
}

export function toggleTheme() {
  setTheme(theme.value === 'shadow' ? 'mob' : 'shadow')
}

/**
 * 在根组件调用一次：监听主题变化并写入 dom / storage / theme-color。
 * 切换瞬间加一帧光效类名，prefers-reduced-motion 下由 CSS 移除动画。
 */
export function useTheme() {
  watch(
    theme,
    (value) => {
      const root = document.documentElement
      root.classList.add('theme-switching')
      applyTheme(value)
      window.setTimeout(() => root.classList.remove('theme-switching'), 340)
    },
    { immediate: true }
  )
  return { theme, setTheme, toggleTheme }
}
