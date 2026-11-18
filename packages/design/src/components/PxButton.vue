<script setup>
import PxIcon from './PxIcon.vue'

defineProps({
  tone: { type: String, default: 'white' },   // white | ink | pink | yellow | mint | lavender | coral | tomato | danger | ghost
  size: { type: String, default: 'md' },      // sm | md | lg
  block: Boolean,
  loading: Boolean,
  disabled: Boolean,
  icon: { type: String, default: '' },
  iconOnly: Boolean,
  type: { type: String, default: 'button' },
  label: { type: String, default: '' },       // iconOnly 일 때 접근성 이름
})
</script>

<template>
  <button
    class="dk-btn"
    :class="[
      tone === 'ghost' ? 'dk-btn--ghost' : tone === 'danger' ? 'dk-btn--danger' : `dk-tone-${tone}`,
      size !== 'md' && `dk-btn--${size}`,
      block && 'dk-btn--block',
      iconOnly && 'dk-btn--icon',
      loading && 'dk-loading',
    ]"
    :type="type"
    :disabled="disabled || loading"
    :aria-busy="loading || undefined"
    :aria-label="iconOnly ? label : undefined"
  >
    <span v-if="loading" class="dk-spinner" aria-hidden="true" />
    <PxIcon v-else-if="icon" :name="icon" :size="size === 'sm' ? 14 : 18" />
    <slot />
  </button>
</template>
