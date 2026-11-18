<script setup>
import { isDark, toggleTheme } from '../theme.js'
import PxIcon from './PxIcon.vue'
</script>

<template>
  <button class="dk-btn dk-btn--sm dk-btn--icon dk-theme-toggle" type="button" :aria-label="isDark ? '라이트 모드로 전환' : '다크 모드로 전환'" :aria-pressed="isDark" @click="toggleTheme">
    <PxIcon :name="isDark ? 'sun' : 'moon'" :size="16" />
  </button>
</template>
