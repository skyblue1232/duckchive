<script setup>
import PxIcon from './PxIcon.vue'

/**
 * 앱 셸: 모바일은 하단 탭바(가운데 FAB), 데스크톱은 좌측 레일.
 * items: [{ id, label, icon, badge?, fab?, mobile?, locked? }]  locked: 자물쇠 표시(게스트에게 회원 전용 기능)  — 이동은 앱이 처리한다(select 이벤트).
 * mobile: false 인 항목은 데스크톱 레일에만 보인다(모바일 탭은 5칸 유지).
 */
defineProps({
  items: { type: Array, required: true },
  modelValue: { type: String, default: '' },
  hideNav: Boolean,
  brand: { type: String, default: '덕카이브' },
})
const emit = defineEmits(['select'])
</script>

<template>
  <div class="dk-shell dk-app-chrome" :class="{ 'dk-shell--nonav': hideNav }">
    <aside v-if="!hideNav" class="dk-rail" aria-label="주요 메뉴">
      <div class="dk-rail__brand"><slot name="brand"><span class="dk-pixel">{{ brand }}</span></slot></div>
      <button
        v-for="it in items"
        :key="it.id"
        class="dk-tab"
        :class="{ 'dk-tab--active': modelValue === it.id, 'dk-tab--fab': it.fab }"
        :aria-current="modelValue === it.id ? 'page' : undefined"
        @click="emit('select', it.id)"
      >
        <span v-if="it.fab" class="dk-fab"><PxIcon :name="it.icon" :size="26" /></span>
        <PxIcon v-else :name="it.icon" :size="22" />
        <span v-if="it.badge" class="dk-tab__badge">{{ it.badge }}</span>
        <span v-else-if="it.locked" class="dk-tab__lock" aria-label="회원 전용"><PxIcon name="lock" :size="9" /></span>
        <span class="dk-tab__label">{{ it.label }}</span>
      </button>
      <div class="dk-rail__foot"><slot name="rail-foot" /></div>
    </aside>

    <main class="dk-shell__main"><slot /></main>

    <nav v-if="!hideNav" class="dk-tabbar" aria-label="하단 메뉴">
      <button
        v-for="it in items.filter((x) => x.mobile !== false)"
        :key="it.id"
        class="dk-tab"
        :class="{ 'dk-tab--active': modelValue === it.id, 'dk-tab--fab': it.fab }"
        :aria-current="modelValue === it.id ? 'page' : undefined"
        @click="emit('select', it.id)"
      >
        <span v-if="it.fab" class="dk-fab"><PxIcon :name="it.icon" :size="26" /></span>
        <PxIcon v-else :name="it.icon" :size="22" />
        <span v-if="it.badge" class="dk-tab__badge">{{ it.badge }}</span>
        <span v-else-if="it.locked" class="dk-tab__lock" aria-label="회원 전용"><PxIcon name="lock" :size="9" /></span>
        <span class="dk-tab__label">{{ it.label }}</span>
      </button>
    </nav>
  </div>
</template>
