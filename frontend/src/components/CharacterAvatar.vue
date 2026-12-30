<template>
  <span
    class="char-avatar"
    :style="{
      '--avatar-size': typeof size === 'number' ? `${size}px` : size,
      '--avatar-position': position
    }"
    :title="title || entry?.label || alt"
  >
    <img
      v-if="displaySrc && !imageFailed"
      :src="displaySrc"
      :alt="alt || entry?.label || '角色头像'"
      @error="imageFailed = true"
    />
    <span v-else class="char-avatar__placeholder" :aria-label="alt || entry?.label || '角色头像占位'">
      {{ glyph }}
    </span>
  </span>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useAsset } from '../assets/characterAssets'

const props = defineProps({
  /** 约定素材 key，见 src/assets/characterAssets.js */
  asset: { type: String, default: 'shadow-avatar' },
  /** 直接指定图片路径，优先级高于 asset */
  src: { type: String, default: '' },
  alt: { type: String, default: '' },
  title: { type: String, default: '' },
  size: { type: [Number, String], default: 36 },
  /** 头像裁切焦点，默认偏上对准面部 */
  position: { type: String, default: 'center 28%' },
  glyph: { type: String, default: '' }
})

const { asset: resolved, entry } = useAsset(() => props.asset)
const imageFailed = ref(false)

const displaySrc = computed(() => props.src || resolved.value.src)
const glyph = computed(() => props.glyph || entry.value?.glyph || '影')

watch(displaySrc, () => {
  imageFailed.value = false
})
</script>

<style scoped>
.char-avatar {
  position: relative;
  display: inline-grid;
  place-items: center;
  width: var(--avatar-size);
  height: var(--avatar-size);
  flex: 0 0 var(--avatar-size);
  border-radius: var(--radius-circle);
  border: 1px solid var(--line-strong);
  background: radial-gradient(circle at 32% 28%, rgba(168, 85, 247, 0.36), rgba(124, 58, 237, 0.14) 58%, var(--surface));
  box-shadow: 0 0 0 1px rgba(168, 85, 247, 0.16), 0 0 14px rgba(124, 58, 237, 0.38);
  overflow: hidden;
  vertical-align: middle;
  transition: box-shadow 0.25s var(--ease), border-color 0.25s var(--ease);
}
.char-avatar::after {
  content: "";
  position: absolute;
  inset: 2px;
  border-radius: var(--radius-circle);
  border: 1px solid rgba(192, 132, 252, 0.24);
  pointer-events: none;
}
.char-avatar:hover {
  border-color: var(--accent);
  box-shadow: 0 0 0 1px rgba(168, 85, 247, 0.36), 0 0 20px rgba(124, 58, 237, 0.56);
}
.char-avatar img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: var(--avatar-position);
}
.char-avatar__placeholder {
  display: grid;
  place-items: center;
  width: 100%;
  height: 100%;
  color: #e9d5ff;
  font-weight: 800;
  font-size: calc(var(--avatar-size) * 0.4);
  letter-spacing: 0;
  text-shadow: 0 0 12px rgba(168, 85, 247, 0.8);
}
[data-theme="mob"] .char-avatar {
  border-color: rgba(13, 148, 136, 0.42);
  background: radial-gradient(circle at 32% 28%, rgba(20, 184, 166, 0.28), rgba(217, 119, 6, 0.14) 60%, var(--surface));
  box-shadow: 0 0 0 1px rgba(217, 119, 6, 0.18), 0 0 12px rgba(13, 148, 136, 0.22);
}
[data-theme="mob"] .char-avatar::after {
  border-color: rgba(217, 119, 6, 0.24);
}
[data-theme="mob"] .char-avatar__placeholder {
  color: #0f766e;
  text-shadow: none;
}
@media (prefers-reduced-motion: reduce) {
  .char-avatar { transition: none; }
}
</style>
