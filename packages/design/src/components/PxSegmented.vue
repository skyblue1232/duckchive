<script setup>
defineProps({
  modelValue: { type: [String, Number], default: '' },
  options: { type: Array, required: true },   // [{ value, label }]
  block: Boolean,
})
const emit = defineEmits(['update:modelValue'])
</script>

<template>
  <div class="dk-seg" :class="{ 'dk-seg--block': block }" role="group">
    <button v-for="o in options" :key="o.value" type="button" :aria-pressed="modelValue === o.value" @click="emit('update:modelValue', o.value)">
      {{ o.label }}
    </button>
  </div>
</template>
