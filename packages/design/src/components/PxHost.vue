<script setup>
import { feedback } from '../feedback.js'
import PxButton from './PxButton.vue'
import PxIcon from './PxIcon.vue'
</script>

<template>
  <div class="dk-toasts" aria-live="polite">
    <div v-for="t in feedback.toasts" :key="t.id" class="dk-toast" :class="t.tone === 'ok' ? 'dk-toast--ok' : t.tone === 'err' ? 'dk-toast--err' : ''">
      <PxIcon :name="t.tone === 'ok' ? 'check' : t.tone === 'err' ? 'warn' : 'sparkle'" :size="16" />
      <span class="dk-ko">{{ t.message }}</span>
    </div>
  </div>
  <Teleport to="body">
    <div v-if="feedback.confirm" class="dk-scrim" style="align-items: center; padding: 16px" @click.self="feedback.confirm.resolve(false)">
      <div class="dk-card dk-card--pad dk-tone-white" style="max-width: 380px; width: 100%" role="alertdialog" aria-modal="true">
        <h2 class="dk-subtitle">{{ feedback.confirm.title }}</h2>
        <p v-if="feedback.confirm.message" class="dk-muted dk-ko" style="margin: 8px 0 16px">{{ feedback.confirm.message }}</p>
        <div class="dk-row" style="justify-content: flex-end">
          <PxButton size="sm" @click="feedback.confirm.resolve(false)">{{ feedback.confirm.cancelText || '취소' }}</PxButton>
          <PxButton size="sm" :tone="feedback.confirm.danger ? 'danger' : 'ink'" @click="feedback.confirm.resolve(true)">
            {{ feedback.confirm.okText || '확인' }}
          </PxButton>
        </div>
      </div>
    </div>
  </Teleport>
</template>
