<script setup>
defineProps({
  tone: { type: String, default: 'white' },
  as: { type: String, default: 'div' },
  pad: { type: Boolean, default: true },
  press: Boolean,
  flat: Boolean,
  small: Boolean,
  dashed: Boolean,
})
</script>

<template>
  <component
    :is="press && as === 'div' ? 'button' : as"
    class="dk-card"
    :class="[`dk-tone-${tone}`, pad && 'dk-card--pad', press && 'dk-card--press', flat && 'dk-card--flat', small && 'dk-card--sm', dashed && 'dk-card--dashed']"
    :type="press && as === 'div' ? 'button' : undefined"
  >
    <slot />
  </component>
</template>
