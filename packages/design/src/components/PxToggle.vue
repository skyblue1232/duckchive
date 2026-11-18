<script setup>
defineProps({ modelValue: Boolean, label: { type: String, default: '' } })
const emit = defineEmits(['update:modelValue'])
</script>

<template>
  <button type="button" class="dk-toggle" role="switch" :aria-checked="modelValue" @click="emit('update:modelValue', !modelValue)">
    <span class="dk-toggle__track" />
    <span v-if="label || $slots.default"><slot>{{ label }}</slot></span>
  </button>
</template>
