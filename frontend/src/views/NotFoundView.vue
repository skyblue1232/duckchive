<script setup>
import { useRouter } from 'vue-router'

const router = useRouter()
</script>

<template>
  <div class="page">
    <PxEmpty title="길을 잃었어요" message="없는 페이지예요. 홈으로 돌아가요." mood="wink"><PxButton tone="yellow" @click="router.replace('/')">홈으로</PxButton></PxEmpty>
  </div>
</template>
