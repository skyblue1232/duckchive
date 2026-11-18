<script setup>
import PxIcon from './PxIcon.vue'

defineProps({ text: { type: String, default: '성덕 인증' }, icon: { type: String, default: 'star' } })
</script>

<template>
  <span class="dk-stamp"><PxIcon :name="icon" :size="14" />{{ text }}</span>
</template>
