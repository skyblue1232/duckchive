<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { FEATURES, GUEST_CAN, MEMBER_CAN } from '../lib/access'

/** 게스트가 회원 전용 화면에 들어왔을 때 화면 대신 보여 주는 안내 */
const props = defineProps({ feature: { type: String, default: 'auth' } })
const route = useRoute()
const router = useRouter()
const f = computed(() => FEATURES[props.feature] || { title: '이 기능', icon: 'lock', why: '로그인이 필요한 기능이에요.' })
const go = (mode) => router.push({ path: '/login', query: { redirect: route.fullPath, ...(mode && { mode }) } })
</script>

<template>
  <div class="page gate">
    <div class="gate__hero">
      <div class="gate__badge"><PxIcon :name="f.icon" :size="28" /><span class="gate__lock"><PxIcon name="lock" :size="14" /></span></div>
      <PxMascot :size="84" mood="wink" bubble="회원이면 바로 쓸 수 있어!" />
    </div>
    <h1 class="dk-title gate__title">{{ f.title }}는<br />회원 전용이에요</h1>
    <p class="dk-ko dk-muted gate__why">{{ f.why }}</p>

    <div class="gate__cmp">
      <PxCard small flat tone="white" class="gate__col">
        <b class="dk-pixel"><PxIcon name="user" :size="13" /> 게스트</b>
        <ul class="dk-small dk-ko"><li v-for="t in GUEST_CAN" :key="t"><PxIcon name="check" :size="10" />{{ t }}</li></ul>
      </PxCard>
      <PxCard small tone="yellow" class="gate__col">
        <b class="dk-pixel"><PxIcon name="star" :size="13" /> 회원</b>
        <ul class="dk-small dk-ko"><li>게스트 기능 전부 +</li><li v-for="t in MEMBER_CAN" :key="t"><PxIcon name="check" :size="10" />{{ t }}</li></ul>
      </PxCard>
    </div>

    <div class="gate__acts">
      <PxButton tone="tomato" size="lg" block @click="go()">로그인</PxButton>
      <PxButton block @click="go('signup')">회원가입 (30초)</PxButton>
      <PxButton tone="ghost" block @click="router.push('/dex')">게스트로 도감 둘러보기</PxButton>
    </div>
  </div>
</template>

<style scoped>
.gate { max-width: 520px; padding-top: calc(var(--dk-safe-top) + 24px); padding-bottom: calc(var(--dk-tabbar-h) + 32px); text-align: center; }
.gate__hero { display: flex; justify-content: center; align-items: flex-end; gap: 12px; }
.gate__badge { position: relative; width: 64px; height: 64px; display: grid; place-items: center; background: var(--dk-lavender); border: 3px solid var(--dk-line); box-shadow: var(--dk-shadow-sm); margin-bottom: 8px; }
.gate__lock { position: absolute; right: -10px; bottom: -10px; width: 28px; height: 28px; display: grid; place-items: center; background: var(--dk-tomato); color: #fff; border: 3px solid var(--dk-line); }
.gate__title { margin: 18px 0 6px; line-height: 1.3; }
.gate__why { margin: 0 auto 18px; max-width: 32ch; }
.gate__cmp { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; text-align: left; }
.gate__col ul { list-style: none; margin: 8px 0 0; padding: 0; display: grid; gap: 5px; }
.gate__col li { display: flex; gap: 5px; align-items: flex-start; line-height: 1.4; }
.gate__col li :deep(.dk-icon) { margin-top: 3px; flex: none; }
.gate__acts { display: grid; gap: 10px; margin-top: 20px; }
@media (max-width: 360px) { .gate__cmp { grid-template-columns: 1fr; } }
</style>
