<script setup>
defineProps({
  tone: { type: String, default: 'white' },
  active: Boolean,
  small: Boolean,
  dashed: Boolean,
  clickable: Boolean,
})
</script>

<template>
  <component
    :is="clickable ? 'button' : 'span'"
    class="dk-chip"
    :class="[`dk-tone-${tone}`, active && 'dk-chip--active', small && 'dk-chip--sm', dashed && 'dk-chip--dashed']"
    :type="clickable ? 'button' : undefined"
    :aria-pressed="clickable ? active : undefined"
  >
    <slot />
  </component>
</template>
