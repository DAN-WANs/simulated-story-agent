<template>
  <div
    class="page-backdrop"
    :class="[`fade-${fadeTo}`, `figure-${figureSide}`, `is-${charAsset.kind}`]"
    :style="{
      '--backdrop-opacity': clampedOpacity,
      '--backdrop-blend': activeBlend,
      '--scene-blend': bgAsset.blend || 'screen',
      '--figure-position': figurePosition,
      '--figure-width': figureWidth
    }"
    aria-hidden="true"
  >
    <!-- 深紫黑渐变基底（路人模式自动切换暖白浅米） -->
    <div class="page-backdrop__gradient"></div>

    <!-- 紫罗兰 radial 魔力光晕 -->
    <div class="page-backdrop__orbs"></div>

    <!-- 可选场景背景图 -->
    <img
      v-if="bgAsset.src && !bgFailed"
      class="page-backdrop__scene"
      :class="`is-${bgAsset.kind}`"
      :src="bgAsset.src"
      alt=""
      @error="bgFailed = true"
    />

    <!-- 透明人物 PNG 半透明融入，朝文字方向淡出 -->
    <template v-if="figure">
      <img
        v-if="charAsset.src && !charFailed"
        class="page-backdrop__figure"
        :src="charAsset.src"
        alt=""
        @error="charFailed = true"
      />
      <div v-else class="page-backdrop__placeholder">
        <span class="page-backdrop__orb">{{ glyph }}</span>
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { theme } from '../composables/useTheme'
import { useAsset } from '../assets/characterAssets'

const props = defineProps({
  /** 人物素材 key，留空随「暗影 / 路人」主题自动切换 */
  character: { type: String, default: '' },
  /** 可选场景背景素材 key */
  background: { type: String, default: '' },
  /** 人物停靠侧 */
  figureSide: { type: String, default: 'right' },
  /** 遮罩淡出方向（文字所在方向） */
  fadeTo: { type: String, default: 'left' },
  /** 人物透明度，限定 0.18 ~ 0.32 */
  opacity: { type: Number, default: 0.22 },
  /** 覆盖混合模式 */
  blend: { type: String, default: '' },
  /** 是否渲染人物层（页面另有独立立绘时可关闭，避免同素材双重叠加） */
  figure: { type: Boolean, default: true },
  figurePosition: { type: String, default: 'center bottom' },
  figureWidth: { type: String, default: 'min(56vw, 720px)' }
})

const autoCharacter = computed(() => props.character || (theme.value === 'mob' ? 'sid-standee' : 'shadow-standee'))
const { asset: charAsset } = useAsset(autoCharacter)
const { asset: bgAsset } = useAsset(() => props.background)

const charFailed = ref(false)
const bgFailed = ref(false)
const clampedOpacity = computed(() => Math.min(0.32, Math.max(0.18, Number(props.opacity) || 0.22)))
const activeBlend = computed(() => props.blend || charAsset.value.blend || 'screen')
const glyph = computed(() => charAsset.value.entry?.glyph || '影')

watch(() => charAsset.value.src, () => { charFailed.value = false })
watch(() => bgAsset.value.src, () => { bgFailed.value = false })
</script>

<style scoped>
.page-backdrop {
  position: absolute;
  inset: 0;
  z-index: 0;
  pointer-events: none;
  user-select: none;
  overflow: hidden;
}

/* 深紫黑渐变基底 */
.page-backdrop__gradient {
  position: absolute;
  inset: 0;
  background: linear-gradient(135deg, #0a0510 0%, #100819 46%, #1a0f25 100%);
}
/* 紫罗兰 radial 光晕 */
.page-backdrop__orbs {
  position: absolute;
  inset: 0;
  background:
    radial-gradient(circle at 78% 28%, rgba(124, 58, 237, 0.24), transparent 44%),
    radial-gradient(circle at 20% 78%, rgba(168, 85, 247, 0.14), transparent 42%),
    radial-gradient(circle at 52% 48%, rgba(220, 38, 38, 0.06), transparent 52%);
}

/* 场景背景图：极淡、朝文字方向淡出 */
.page-backdrop__scene {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: right center;
  opacity: 0.08;
  mix-blend-mode: var(--scene-blend, screen);
  -webkit-mask-image: linear-gradient(to left, transparent 0%, #000 8%, rgba(0, 0, 0, 0.4) 40%, transparent 82%);
  mask-image: linear-gradient(to left, transparent 0%, #000 8%, rgba(0, 0, 0, 0.4) 40%, transparent 82%);
}
.page-backdrop__scene.is-jpg {
  filter: saturate(0.8) brightness(0.9);
}

/* 透明人物 PNG：opacity 0.18~0.32 + mask 朝文字方向淡出 + screen/lighten */
.page-backdrop__figure {
  position: absolute;
  bottom: 0;
  width: var(--figure-width);
  height: 100%;
  object-fit: contain;
  object-position: var(--figure-position);
  opacity: var(--backdrop-opacity);
  mix-blend-mode: var(--backdrop-blend);
  -webkit-mask-image:
    linear-gradient(to left, transparent 0%, #000 10%, #000 38%, rgba(0, 0, 0, 0.5) 68%, transparent 100%),
    linear-gradient(to bottom, transparent 0%, #000 10%, #000 82%, transparent 100%);
  mask-image:
    linear-gradient(to left, transparent 0%, #000 10%, #000 38%, rgba(0, 0, 0, 0.5) 68%, transparent 100%),
    linear-gradient(to bottom, transparent 0%, #000 10%, #000 82%, transparent 100%);
  -webkit-mask-composite: source-in;
  mask-composite: intersect;
}
.page-backdrop.figure-left .page-backdrop__figure {
  left: 0;
  -webkit-mask-image:
    linear-gradient(to right, transparent 0%, #000 10%, #000 38%, rgba(0, 0, 0, 0.5) 68%, transparent 100%),
    linear-gradient(to bottom, transparent 0%, #000 10%, #000 82%, transparent 100%);
  mask-image:
    linear-gradient(to right, transparent 0%, #000 10%, #000 38%, rgba(0, 0, 0, 0.5) 68%, transparent 100%),
    linear-gradient(to bottom, transparent 0%, #000 10%, #000 82%, transparent 100%);
}
.page-backdrop.figure-right .page-backdrop__figure {
  right: 0;
}
.page-backdrop.fade-bottom .page-backdrop__figure,
.page-backdrop.fade-bottom .page-backdrop__scene,
.page-backdrop.fade-bottom.figure-left .page-backdrop__figure {
  -webkit-mask-image: linear-gradient(to top, #000 0%, transparent 96%);
  mask-image: linear-gradient(to top, #000 0%, transparent 96%);
}
.page-backdrop.is-jpg .page-backdrop__figure {
  filter: brightness(0.68) saturate(0.85);
}
[data-theme="mob"] .page-backdrop.is-jpg .page-backdrop__figure {
  filter: saturate(0.92);
}

/* 缺图占位：低透明魔力球光晕，不干扰正文 */
.page-backdrop__placeholder {
  position: absolute;
  right: 0;
  bottom: 0;
  display: grid;
  place-items: center;
  width: min(50vw, 620px);
  height: 100%;
  opacity: 0.16;
  -webkit-mask-image: linear-gradient(to left, #000 0%, transparent 88%);
  mask-image: linear-gradient(to left, #000 0%, transparent 88%);
}
.page-backdrop.figure-left .page-backdrop__placeholder {
  right: auto;
  left: 0;
  -webkit-mask-image: linear-gradient(to right, #000 0%, transparent 88%);
  mask-image: linear-gradient(to right, #000 0%, transparent 88%);
}
.page-backdrop__orb {
  display: grid;
  place-items: center;
  width: min(38vw, 300px);
  height: min(38vw, 300px);
  border-radius: var(--radius-circle);
  border: 1px solid var(--line-strong);
  background: radial-gradient(circle at 40% 35%, rgba(168, 85, 247, 0.38), rgba(124, 58, 237, 0.08) 62%, transparent 72%);
  box-shadow: 0 0 48px rgba(124, 58, 237, 0.26);
  color: var(--accent-text);
  font-size: 64px;
  font-weight: 800;
}

/* 路人模式：学园暖白基底 + 蓝绿 / 金光晕，人物仍柔和融入 */
[data-theme="mob"] .page-backdrop__gradient {
  background: linear-gradient(135deg, #fdf6e3 0%, #fff7ed 48%, #f5e7c8 100%);
}
[data-theme="mob"] .page-backdrop__orbs {
  background:
    radial-gradient(circle at 78% 28%, rgba(13, 148, 136, 0.12), transparent 44%),
    radial-gradient(circle at 20% 78%, rgba(217, 119, 6, 0.12), transparent 42%),
    radial-gradient(circle at 52% 48%, rgba(255, 255, 255, 0.42), transparent 52%);
}
[data-theme="mob"] .page-backdrop__orb {
  border-color: rgba(13, 148, 136, 0.3);
  background: radial-gradient(circle at 40% 35%, rgba(20, 184, 166, 0.24), rgba(217, 119, 6, 0.06) 62%, transparent 72%);
  box-shadow: 0 0 40px rgba(13, 148, 136, 0.16);
  color: #0f766e;
}

/* 移动端：降低人物透明度，保证文字可读性 */
@media (max-width: 760px) {
  .page-backdrop__figure {
    opacity: calc(var(--backdrop-opacity) * 0.58);
    width: min(92vw, 460px);
  }
  .page-backdrop__scene { opacity: 0.08; }
  .page-backdrop__placeholder { opacity: 0.08; }
}
@media (prefers-reduced-motion: reduce) {
  .page-backdrop * { transition: none !important; animation: none !important; }
}
</style>
