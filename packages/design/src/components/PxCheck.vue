<script setup>
/** 픽셀 체크박스(다중 선택 목록용). 라벨은 슬롯으로. */
defineProps({ modelValue: Boolean, label: { type: String, default: '' } })
const emit = defineEmits(['update:modelValue'])
</script>

<template>
  <button type="button" class="dk-check" role="checkbox" :aria-checked="modelValue" :aria-label="label || undefined"
    @click.stop="emit('update:modelValue', !modelValue)">
    <span class="dk-check__box"><svg v-if="modelValue" viewBox="0 0 8 7" shape-rendering="crispEdges"><path d="M0 3h1v1h1v1h1V4h1V3h1V2h1V1h1V0h1v2H7v1H6v1H5v1H4v1H3v1H2V6H1V5H0z" fill="currentColor" /></svg></span>
    <slot />
  </button>
</template>
