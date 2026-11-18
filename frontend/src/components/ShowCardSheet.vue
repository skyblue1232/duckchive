<script setup>
import { ref } from 'vue'

/** 보여주기 카드: 큰 한국어 문장 아래에 내 언어가 함께 뜬다. 화면만 보여 주면 된다. */
defineProps({ modelValue: Boolean, card: { type: Object, default: null } })
const emit = defineEmits(['update:modelValue'])
const lang = ref('en')
const langs = [{ value: 'en', label: 'EN' }, { value: 'ja', label: '日本語' }, { value: 'zh', label: '中文' }]
</script>

<template>
  <PxSheet :model-value="modelValue" title="보여주기 카드" @update:model-value="emit('update:modelValue', $event)">
    <div v-if="card" class="dk-stack">
      <PxSegmented v-model="lang" :options="langs" block />
      <PxCard tone="yellow" class="big">
        <p class="big__ko dk-pixel dk-ko">{{ card.ko }}</p>
        <hr class="dk-divider" />
        <p class="big__tr dk-ko" :lang="lang">{{ card[lang] || card.en }}</p>
      </PxCard>
      <p class="dk-muted dk-small dk-ko" style="margin: 0">이 화면을 직원분께 보여 주세요. 한국어 이름과 주소는 항상 함께 보여 줘요.</p>
    </div>
  </PxSheet>
</template>

<style scoped>
.big { text-align: center; padding: 28px 16px; }
.big__ko { font-size: 28px; line-height: 1.4; margin: 0; }
.big__tr { font-size: 20px; margin: 0; font-weight: 600; }
</style>
