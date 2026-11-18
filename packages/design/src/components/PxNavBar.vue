<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import PxIcon from './PxIcon.vue'

/** 상단 바: 큰 제목이 스크롤되면 가운데 작은 제목으로 접힌다(iOS 스타일). */
const props = defineProps({
  title: { type: String, required: true },
  subtitle: { type: String, default: '' },
  back: Boolean,
  large: { type: Boolean, default: true },
})
const emit = defineEmits(['back'])
const scrolled = ref(false)
function onScroll() {
  scrolled.value = window.scrollY > (props.large ? 44 : 4)
}
onMounted(() => {
  onScroll()
  window.addEventListener('scroll', onScroll, { passive: true })
})
onBeforeUnmount(() => window.removeEventListener('scroll', onScroll))
</script>

<template>
  <header>
    <div class="dk-navbar" :class="{ 'dk-navbar--scrolled': scrolled, 'dk-navbar--inline': !large }">
      <div class="dk-navbar__bar">
        <div class="dk-navbar__side">
          <button v-if="back" class="dk-btn dk-btn--ghost dk-btn--icon" aria-label="뒤로" @click="emit('back')">
            <PxIcon name="back" :size="20" />
          </button>
          <slot name="start" />
        </div>
        <div class="dk-navbar__title">{{ title }}</div>
        <div class="dk-navbar__side dk-navbar__side--end"><slot name="end" /></div>
      </div>
    </div>
    <div v-if="large" class="dk-large-title">
      <h1 class="dk-title" style="font-size: 28px">{{ title }}</h1>
      <p v-if="subtitle" class="dk-muted dk-ko" style="margin: 4px 0 0">{{ subtitle }}</p>
    </div>
  </header>
</template>
