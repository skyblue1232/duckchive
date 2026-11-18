<script setup>
import { useId } from 'vue'

defineProps({
  modelValue: { type: [String, Number], default: '' },
  label: { type: String, default: '' },
  hint: { type: String, default: '' },
  error: { type: String, default: '' },
  type: { type: String, default: 'text' },
  multiline: Boolean,
  placeholder: { type: String, default: '' },
  inputmode: { type: String, default: undefined },
  maxlength: { type: [Number, String], default: undefined },
})
const emit = defineEmits(['update:modelValue'])
const id = useId()
</script>

<template>
  <div class="dk-field">
    <label v-if="label" :for="id" class="dk-field__label">{{ label }}</label>
    <slot>
      <textarea v-if="multiline" :id="id" class="dk-input" :value="modelValue" :placeholder="placeholder" :maxlength="maxlength" @input="emit('update:modelValue', $event.target.value)" />
      <input v-else :id="id" class="dk-input" :type="type" :inputmode="inputmode" :value="modelValue" :placeholder="placeholder" :maxlength="maxlength" @input="emit('update:modelValue', $event.target.value)" />
    </slot>
    <span v-if="error" class="dk-field__error" role="alert">{{ error }}</span>
    <span v-else-if="hint" class="dk-field__hint">{{ hint }}</span>
  </div>
</template>
