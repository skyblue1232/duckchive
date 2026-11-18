<script setup>
defineProps({ height: { type: [Number, String], default: 80 } })
</script>

<template>
  <div class="dk-skeleton" :style="{ height: typeof height === 'number' ? height + 'px' : height }" aria-hidden="true" />
</template>
