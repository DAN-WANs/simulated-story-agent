<template>
  <component
    :is="tag"
    ref="rootRef"
    class="spotlight-title"
    :style="background ? { '--spotlight-bg': background, '--spotlight-size': `${size}px` } : { '--spotlight-size': `${size}px` }"
  >
    <span class="spotlight-title__content"><slot /></span>
    <span ref="lensRef" class="spotlight-lens" aria-hidden="true"></span>
  </component>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from 'vue'

const props = defineProps({
  tag: { type: String, default: 'h1' },
  // 容器底色：留空则跟随全局 --spotlight-bg（随 shadow / mob 主题自动切换）
  background: { type: String, default: '' },
  size: { type: Number, default: 140 },      // 圆形直径 px
  lerp: { type: Number, default: 0.16 }      // 每帧缓动系数
})

const rootRef = ref(null)
const lensRef = ref(null)

let rafId = 0
let fadeTimer = 0
let active = false
let currentX = 0
let currentY = 0
let targetX = 0
let targetY = 0
let hoverQuery = null
let motionQuery = null
let bound = false

// 仅精确指针 + 允许动态效果时启用；触摸设备与 reduced-motion 全部降级隐藏
function supported() {
  return !!hoverQuery?.matches && !!motionQuery?.matches
}

function draw() {
  if (!lensRef.value) return
  const r = props.size / 2
  lensRef.value.style.transform = `translate3d(${currentX - r}px, ${currentY - r}px, 0)`
}

function tick() {
  currentX += (targetX - currentX) * props.lerp
  currentY += (targetY - currentY) * props.lerp
  draw()
  rafId = requestAnimationFrame(tick)
}

function setTarget(e) {
  const rect = rootRef.value.getBoundingClientRect()
  const r = props.size / 2
  // 圆心限制在容器内，保证整个圆都落在有底色的区域里，反色才均匀
  const maxX = Math.max(r, rect.width - r)
  const maxY = Math.max(r, rect.height - r)
  targetX = Math.min(Math.max(e.clientX - rect.left, r), maxX)
  targetY = Math.min(Math.max(e.clientY - rect.top, r), maxY)
}

function onEnter(e) {
  if (!supported()) return
  setTarget(e)
  // 进入时直接落位，避免从上一位置或 (0,0) 缓动飞入
  currentX = targetX
  currentY = targetY
  draw()
  clearTimeout(fadeTimer)
  active = true
  lensRef.value?.classList.add('is-visible')
  if (!rafId) rafId = requestAnimationFrame(tick)
}

function onMove(e) {
  if (!active || !supported()) return
  setTarget(e)
}

function onLeave() {
  active = false
  lensRef.value?.classList.remove('is-visible')
  clearTimeout(fadeTimer)
  // 淡出结束后停止 rAF，空闲时不占用帧
  fadeTimer = setTimeout(() => {
    if (rafId) {
      cancelAnimationFrame(rafId)
      rafId = 0
    }
  }, 320)
}

function syncCapability() {
  if (!supported()) onLeave()
}

function bindEvents() {
  if (bound || !supported() || !rootRef.value) return
  const el = rootRef.value
  el.addEventListener('pointerenter', onEnter)
  el.addEventListener('pointermove', onMove)
  el.addEventListener('pointerleave', onLeave)
  bound = true
}

function unbindEvents() {
  if (bound && rootRef.value) {
    const el = rootRef.value
    el.removeEventListener('pointerenter', onEnter)
    el.removeEventListener('pointermove', onMove)
    el.removeEventListener('pointerleave', onLeave)
  }
  bound = false
}

onMounted(() => {
  hoverQuery = window.matchMedia('(hover: hover) and (pointer: fine)')
  motionQuery = window.matchMedia('(prefers-reduced-motion: no-preference)')
  hoverQuery.addEventListener('change', onCapabilityChange)
  motionQuery.addEventListener('change', onCapabilityChange)
  bindEvents()
})

function onCapabilityChange() {
  syncCapability()
  if (supported()) bindEvents()
  else unbindEvents()
}

onBeforeUnmount(() => {
  unbindEvents()
  hoverQuery?.removeEventListener('change', onCapabilityChange)
  motionQuery?.removeEventListener('change', onCapabilityChange)
  clearTimeout(fadeTimer)
  if (rafId) cancelAnimationFrame(rafId)
  rafId = 0
})
</script>

<style scoped>
.spotlight-title {
  position: relative;
  isolation: isolate;   /* difference 只与容器内的底色和文字混合 */
  overflow: hidden;     /* 兜底：容器被压扁时也不会溢出到相邻区域 */
  background: var(--spotlight-bg, #0a0510);
}
.spotlight-title__content {
  position: relative;
}
.spotlight-lens {
  position: absolute;
  top: 0;
  left: 0;
  width: var(--spotlight-size, 140px);
  height: var(--spotlight-size, 140px);
  border-radius: 50%;
  background: #ffffff;
  mix-blend-mode: difference;
  pointer-events: none;
  opacity: 0;
  will-change: transform;
  transition: opacity 0.28s cubic-bezier(.16, 1, .3, 1);
}
.spotlight-lens.is-visible {
  opacity: 1;
}

/* 触摸设备、粗指针、减少动态效果：直接隐藏聚光灯 */
@media (hover: none), (pointer: coarse), (prefers-reduced-motion: reduce) {
  .spotlight-lens {
    display: none;
  }
}
</style>
