import { ref, onMounted, onBeforeUnmount } from 'vue'

const docEl = () => document.documentElement

function fsElement() {
  return document.fullscreenElement || document.webkitFullscreenElement || null
}

export function fullscreenSupported() {
  const el = docEl()
  return Boolean(
    (document.fullscreenEnabled ||
      document.webkitFullscreenEnabled ||
      el.requestFullscreen ||
      el.webkitRequestFullscreen) &&
      (el.requestFullscreen || el.webkitRequestFullscreen)
  )
}

// 模块级单例：全屏状态全局共享
export const isFullscreen = ref(false)

export async function enterFullscreen() {
  const el = docEl()
  try {
    if (el.requestFullscreen) await el.requestFullscreen()
    else if (el.webkitRequestFullscreen) el.webkitRequestFullscreen()
  } catch {
    // 用户拒绝或浏览器策略限制，保持原状
  }
  isFullscreen.value = Boolean(fsElement())
}

export async function exitFullscreen() {
  try {
    if (document.exitFullscreen) await document.exitFullscreen()
    else if (document.webkitExitFullscreen) document.webkitExitFullscreen()
  } catch {
    // 忽略：退出失败时保持当前状态
  }
  isFullscreen.value = Boolean(fsElement())
}

export function toggleFullscreen() {
  return fsElement() ? exitFullscreen() : enterFullscreen()
}

/** 在根组件调用一次：同步浏览器全屏状态（含 Esc / F11 等外部退出） */
export function useFullscreen() {
  const sync = () => {
    isFullscreen.value = Boolean(fsElement())
  }
  onMounted(() => {
    sync()
    document.addEventListener('fullscreenchange', sync)
    document.addEventListener('webkitfullscreenchange', sync)
  })
  onBeforeUnmount(() => {
    document.removeEventListener('fullscreenchange', sync)
    document.removeEventListener('webkitfullscreenchange', sync)
  })
}
