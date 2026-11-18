<script setup>
import { devMode } from '../lib/devmode'
import { computed } from 'vue'
import { useAppStore } from '../stores/app'

const app = useAppStore()
// 키·데이터 상태는 개발자 정보라 개발자 모드에서만 보인다
const show = computed(() => devMode.value && app.meta && (app.meta.missing_keys?.length || app.meta.demo_mode))
const names = { llm: 'LLM(OpenAI 호환)', kopis: 'KOPIS', kakao: '카카오 로컬', tmap: 'TMAP' }
</script>

<template>
  <div v-if="show" class="dk-banner dk-banner--info" role="note">
    <PxIcon name="gear" :size="16" />
    <div class="dk-ko">
      <b class="dk-pixel">{{ app.meta.demo_mode ? '예시 데이터 모드' : 'API 키 설정 필요' }}</b>
      <div class="dk-small">
        {{ app.meta.missing_keys.length ? `키 없음: ${app.meta.missing_keys.map((k) => names[k]).join(', ')}.` : '' }}
        <template v-if="app.meta.demo_mode">공연·장소·이동 시간은 예시 데이터와 추정값이에요.</template>
        <template v-else>키가 없는 기능은 동작하지 않아요.</template>
        <br />설정: <span class="dk-kbd">backend/.env</span> 에 키를 넣고 서버를 다시 켜 주세요.
      </div>
    </div>
  </div>
</template>
