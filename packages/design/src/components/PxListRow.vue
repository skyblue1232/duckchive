<script setup>
import PxIcon from './PxIcon.vue'

defineProps({
  title: { type: String, required: true },
  sub: { type: String, default: '' },
  icon: { type: String, default: '' },
  chevron: Boolean,
  clickable: Boolean,
})
</script>

<template>
  <component :is="clickable ? 'button' : 'div'" class="dk-row-item" :type="clickable ? 'button' : undefined">
    <slot name="start"><PxIcon v-if="icon" :name="icon" :size="22" /></slot>
    <div class="dk-grow">
      <div class="dk-row-item__title dk-ko">{{ title }}</div>
      <div v-if="sub" class="dk-row-item__sub dk-ko">{{ sub }}</div>
    </div>
    <slot name="end" />
    <PxIcon v-if="chevron" name="next" :size="14" />
  </component>
</template>
