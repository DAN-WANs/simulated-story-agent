<template>
  <div
    class="char-standee"
    :class="[`is-${side}`, `is-${resolved.kind}`]"
    :data-fade="fadeTo"
    :style="{
      '--standee-opacity': clampedOpacity,
      '--standee-blend': activeBlend,
      '--standee-height': height,
      '--standee-width': width,
      '--standee-position': position,
      '--standee-fit': objectFit
    }"
    aria-hidden="true"
  >
    <img
      v-if="resolved.src && !imageFailed"
      class="char-standee__figure"
      :src="resolved.src"
      :alt="resolved.entry?.label || '角色立绘'"
      @error="imageFailed = true"
    />
    <div v-else class="char-standee__placeholder">
      <span class="char-standee__orb">{{ glyph }}</span>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { theme } from '../composables/useTheme'
import { useAsset } from '../assets/characterAssets'

const props = defineProps({
  /** 约定素材 key；留空时随「暗影 / 路人」主题自动切换 */
  asset: { type: String, default: '' },
  /** 立绘停靠侧，遮罩朝对侧（文字方向）淡出 */
  side: { type: String, default: 'right' },
  /** 人物透明度，限定在 0.18 ~ 0.32 */
  opacity: { type: Number, default: 0.24 },
  /** 覆盖混合模式；缺省按 PNG / JPG 兼容策略自动选择 */
  blend: { type: String, default: '' },
  position: { type: String, default: 'center top' },
  height: { type: String, default: '100%' },
  width: { type: String, default: 'auto' },
  objectFit: { type: String, default: 'contain' }
})

const autoAsset = computed(() => props.asset || (theme.value === 'mob' ? 'sid-standee' : 'shadow-standee'))
const { asset: resolved } = useAsset(autoAsset)
const imageFailed = ref(false)

const clampedOpacity = computed(() => Math.min(0.32, Math.max(0.18, Number(props.opacity) || 0.24)))
const activeBlend = computed(() => props.blend || resolved.value.blend || 'screen')
const fadeTo = computed(() => (props.side === 'right' ? 'left' : 'right'))
const glyph = computed(() => resolved.value.entry?.glyph || '影')

watch(() => resolved.value.src, () => {
  imageFailed.value = false
})
</script>

<style scoped>
.char-standee {
  position: absolute;
  top: 0;
  bottom: 0;
  z-index: 0;
  width: var(--standee-width);
  height: var(--standee-height);
  pointer-events: none;
  user-select: none;
  overflow: hidden;
}
.char-standee.is-right { right: 0; }
.char-standee.is-left { left: 0; }
/* 混合模式挂在根元素上：与父级背景（文字区底色 / 渐变）在同一层叠上下文内混合 */
.char-standee.is-png,
.char-standee.is-jpg {
  mix-blend-mode: var(--standee-blend);
}

.char-standee__figure {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: var(--standee-fit);
  object-position: var(--standee-position);
  opacity: var(--standee-opacity);
  -webkit-mask-image:
    linear-gradient(to left, transparent 0%, #000 10%, #000 40%, rgba(0, 0, 0, 0.5) 70%, transparent 100%),
    linear-gradient(to bottom, transparent 0%, #000 10%, #000 74%, transparent 100%);
  mask-image:
    linear-gradient(to left, transparent 0%, #000 10%, #000 40%, rgba(0, 0, 0, 0.5) 70%, transparent 100%),
    linear-gradient(to bottom, transparent 0%, #000 10%, #000 74%, transparent 100%);
  -webkit-mask-composite: source-in;
  mask-composite: intersect;
  -webkit-mask-size: 100% 100%;
  mask-size: 100% 100%;
  -webkit-mask-repeat: no-repeat;
  mask-repeat: no-repeat;
}
.char-standee.is-left .char-standee__figure {
  -webkit-mask-image:
    linear-gradient(to right, transparent 0%, #000 10%, #000 40%, rgba(0, 0, 0, 0.5) 70%, transparent 100%),
    linear-gradient(to bottom, transparent 0%, #000 10%, #000 74%, transparent 100%);
  mask-image:
    linear-gradient(to right, transparent 0%, #000 10%, #000 40%, rgba(0, 0, 0, 0.5) 70%, transparent 100%),
    linear-gradient(to bottom, transparent 0%, #000 10%, #000 74%, transparent 100%);
}
/* JPG 回退：深色主题压白底亮度，呈现柔光剪影；透明 PNG 到位后此规则不再命中 */
.char-standee.is-jpg .char-standee__figure {
  filter: brightness(0.68) saturate(0.85);
}
/* 路人模式为浅色底：白底 JPG 无需压暗，直接低透明度贴合暖白 */
[data-theme="mob"] .char-standee.is-jpg .char-standee__figure {
  filter: saturate(0.92);
}
/* 缺图占位：低透明魔力球，绝不干扰正文 */
.char-standee__placeholder {
  display: grid;
  place-items: center;
  width: 100%;
  height: 100%;
  opacity: 0.16;
  -webkit-mask-image: linear-gradient(to left, #000 0%, transparent 90%);
  mask-image: linear-gradient(to left, #000 0%, transparent 90%);
}
.char-standee.is-left .char-standee__placeholder {
  -webkit-mask-image: linear-gradient(to right, #000 0%, transparent 90%);
  mask-image: linear-gradient(to right, #000 0%, transparent 90%);
}
.char-standee__orb {
  display: grid;
  place-items: center;
  width: min(38vw, 280px);
  height: min(38vw, 280px);
  border-radius: var(--radius-circle);
  border: 1px solid var(--line-strong);
  background: radial-gradient(circle at 40% 35%, rgba(168, 85, 247, 0.42), rgba(124, 58, 237, 0.08) 62%, transparent 72%);
  box-shadow: 0 0 40px rgba(124, 58, 237, 0.28);
  color: var(--accent-text);
  font-size: 56px;
  font-weight: 800;
}

/* 移动端：降低人物透明度，保证文字可读性 */
@media (max-width: 760px) {
  .char-standee__figure {
    opacity: calc(var(--standee-opacity) * 0.6);
  }
  .char-standee__placeholder {
    opacity: 0.08;
  }
}
@media (prefers-reduced-motion: reduce) {
  .char-standee__figure { transition: none; }
}
</style>
