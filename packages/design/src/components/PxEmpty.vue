<script setup>
import PxMascot from './PxMascot.vue'

defineProps({ title: { type: String, default: '' }, message: { type: String, default: '' }, mood: { type: String, default: 'idle' } })
</script>

<template>
  <div class="dk-empty">
    <PxMascot :size="72" :mood="mood" />
    <h3 v-if="title" class="dk-subtitle">{{ title }}</h3>
    <p v-if="message" class="dk-muted dk-ko" style="margin: 0; max-width: 28ch">{{ message }}</p>
    <slot />
  </div>
</template>
