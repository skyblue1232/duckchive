<script setup>
import { BRAND } from '@duckchive/config'
import { usePxToast } from '@duckchive/design'
import { computed, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { devMode } from '../../lib/devmode'
import { useAuthStore } from '../../stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const toast = usePxToast()
const mode = ref(route.query.mode === 'signup' ? 'signup' : 'login')
const f = reactive({ username: '', password: '', password2: '', nickname: '' })
const busy = ref(false)
const error = ref('')

const errs = computed(() => {
  if (mode.value === 'login') return {}
  return {
    username: f.username && !/^[a-z0-9_]{4,20}$/.test(f.username) ? '영문 소문자·숫자·_ 4~20자' : '',
    password: f.password && f.password.length < 8 ? '8자 이상' : '',
    password2: f.password2 && f.password2 !== f.password ? '비밀번호가 달라요' : '',
    nickname: f.nickname && f.nickname.length > 12 ? '12자 이하' : '',
  }
})
const valid = computed(() => (mode.value === 'login' ? f.username && f.password
  : f.username && f.password && f.nickname && f.password === f.password2 && !Object.values(errs.value).some(Boolean)))

async function submit() {
  if (!valid.value) return
  busy.value = true
  error.value = ''
  try {
    if (mode.value === 'login') await auth.login(f.username, f.password)
    else await auth.signup(f.username, f.password, f.nickname)
    toast.ok(`${auth.user.nickname}님, 반가워요!`)
    router.replace(typeof route.query.redirect === 'string' && route.query.redirect.startsWith('/') ? route.query.redirect : '/community')
  } catch (e) {
    error.value = e.message
  } finally {
    busy.value = false
  }
}
function demo() {
  Object.assign(f, { username: 'tomaduck', password: 'duckduck' })
  mode.value = 'login'
  submit()
}
</script>

<template>
  <div class="page auth">
    <PxNavBar title="" :large="false" back @back="router.back()" />
    <div class="auth__hero">
      <PxMascot :size="96" mood="wink" :bubble="mode === 'login' ? '다시 왔구나!' : '같이 덕질하자!'" />
      <h1 class="logo" style="font-size: 34px; margin-top: 12px">{{ BRAND.name }}</h1>
      <p class="dk-small dk-muted dk-ko" style="margin: 4px 0 0">로그인하면 글·댓글·코스 담기·쪽지를 쓸 수 있어요</p>
    </div>
    <PxSegmented v-model="mode" block :options="[{ value: 'login', label: '로그인' }, { value: 'signup', label: '회원가입' }]" />
    <form class="dk-card dk-card--pad auth__form" @submit.prevent="submit">
      <PxField v-model="f.username" label="아이디" :error="errs.username" placeholder="영문 소문자·숫자·_" maxlength="20" autocomplete="username" @update:model-value="f.username = $event.toLowerCase()" />
      <PxField v-if="mode === 'signup'" v-model="f.nickname" label="닉네임" :error="errs.nickname" maxlength="12" placeholder="커뮤니티에 보일 이름" />
      <PxField v-model="f.password" label="비밀번호" type="password" :error="errs.password" maxlength="72" :autocomplete="mode === 'login' ? 'current-password' : 'new-password'" />
      <PxField v-if="mode === 'signup'" v-model="f.password2" label="비밀번호 확인" type="password" :error="errs.password2" maxlength="72" autocomplete="new-password" />
      <p v-if="error" class="dk-banner dk-banner--danger dk-small" role="alert">{{ error }}</p>
      <PxButton type="submit" tone="tomato" block size="lg" :loading="busy" :disabled="!valid">{{ mode === 'login' ? '로그인' : '가입하고 시작하기' }}</PxButton>
    </form>
    <PxCard v-if="devMode" dashed small class="auth__demo">
      <div class="dk-small dk-ko">[개발자] 시연 계정 · <span class="dk-kbd">tomaduck</span> / <span class="dk-kbd">duckduck</span></div>
      <PxButton size="sm" @click="demo">시연 계정으로 로그인</PxButton>
    </PxCard>
  </div>
</template>

<style scoped>
.auth { max-width: 440px; }
.auth__hero { text-align: center; margin: 0 0 18px; display: flex; flex-direction: column; align-items: center; }
.auth__form { display: grid; gap: 12px; margin-top: 14px; }
.auth__demo { margin-top: 16px; display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
</style>
