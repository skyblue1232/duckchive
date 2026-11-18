<script setup>
import PxIcon from './PxIcon.vue'

defineProps({
  size: { type: Number, default: 96 },
  mood: { type: String, default: 'idle' },   // idle | wink
  bubble: { type: String, default: '' },
  bob: { type: Boolean, default: true },
})
</script>

<template>
  <div class="dk-mascot" :class="{ 'dk-mascot--bob': bob }">
    <div v-if="bubble" class="dk-bubble">{{ bubble }}</div>
    <PxIcon :name="mood === 'wink' ? 'tomatoWink' : 'tomato'" :size="size" label="마스코트 토마" />
  </div>
</template>
