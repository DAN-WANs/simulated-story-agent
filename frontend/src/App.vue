<template>
  <router-view v-slot="{ Component, route }">
    <transition name="page-swap" mode="out-in">
      <component :is="Component" :key="route.path" />
    </transition>
  </router-view>

  <!-- 右侧悬浮按钮组：拉满全屏 + 「暗影 / 路人」状态切换，贴边不遮挡主内容 -->
  <div class="rail-dock">
    <button
      v-if="supported"
      type="button"
      class="rail-btn fs-rail"
      :aria-pressed="isFullscreen"
      :aria-label="isFullscreen ? '退出全屏，收拢舞台' : '进入全屏，把舞台拉满整块屏幕'"
      :title="isFullscreen ? '收拢舞台 · 退出全屏（Esc）' : '舞台太小？把幕布拉满全屏'"
      @click="toggleFullscreen"
    >
      <span class="rail-btn__glyph" aria-hidden="true">{{ isFullscreen ? '收' : '满' }}</span>
      <span class="rail-btn__text">{{ isFullscreen ? '收拢舞台' : '拉满舞台' }}</span>
    </button>

    <button
      type="button"
      class="rail-btn theme-rail"
      :data-theme="theme"
      :aria-label="theme === 'shadow' ? '当前暗影模式，点击切换为路人模式' : '当前路人模式，点击切换为暗影模式'"
      :title="theme === 'shadow' ? '此刻隐于暗影 · 点击扮作路人' : '此刻扮作路人 · 点击隐入暗影'"
      @click="toggleTheme"
    >
      <span class="rail-btn__glyph" aria-hidden="true">{{ theme === 'shadow' ? '影' : '人' }}</span>
      <span class="rail-btn__text">{{ theme === 'shadow' ? '隐入暗影' : '扮作路人' }}</span>
    </button>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useTheme, theme, toggleTheme } from './composables/useTheme'
import { useFullscreen, isFullscreen, toggleFullscreen, fullscreenSupported } from './composables/useFullscreen'

useTheme()
useFullscreen()
const supported = ref(fullscreenSupported())
</script>

<style scoped>
.rail-dock {
  position: fixed;
  right: 0;
  top: 50%;
  transform: translateY(-50%);
  z-index: 1000;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 14px;
  pointer-events: none;
}
.rail-btn {
  pointer-events: auto;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 9px;
  padding: 12px 7px;
  background: var(--glass-bg);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid var(--line-strong);
  border-right: none;
  border-radius: 9999px 0 0 9999px;
  box-shadow: var(--soft-shadow);
  color: var(--ink);
  font-family: inherit;
  cursor: pointer;
  transition: box-shadow 0.25s var(--ease), border-color 0.25s var(--ease), background-color 0.25s var(--ease);
}
.rail-btn:hover {
  border-color: var(--accent);
  box-shadow: var(--glow);
}
.rail-btn:active {
  box-shadow: var(--glow-strong);
}
.rail-btn__glyph {
  display: grid;
  place-items: center;
  width: 26px;
  height: 26px;
  background: var(--title-bg);
  color: var(--title-ink);
  border: 1px solid rgba(220, 38, 38, 0.5);
  border-radius: var(--radius-circle);
  box-shadow: 0 0 12px rgba(220, 38, 38, 0.28);
  font-family: var(--font-display);
  font-size: 16px;
  font-weight: 900;
  line-height: 1;
}
.rail-btn__text {
  writing-mode: vertical-rl;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.18em;
  color: var(--accent-text);
}
@media (max-width: 760px) {
  /* 移动端收成两颗贴边魔力球，避免遮挡 HUD 卡片与发送键 */
  .rail-dock {
    top: auto;
    bottom: 132px;
    right: 10px;
    transform: none;
    gap: 10px;
  }
  .rail-btn {
    width: 34px;
    height: 34px;
    padding: 0;
    border: 1px solid var(--line-strong);
    border-radius: var(--radius-circle);
  }
  .rail-btn__glyph { width: 22px; height: 22px; font-size: 14px; }
  .rail-btn__text { display: none; }
}
@media (prefers-reduced-motion: reduce) {
  .rail-btn { transition: none; }
}
</style>
