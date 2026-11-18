<script setup>
import { CATEGORIES } from '@duckchive/config'
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import CourseCard from '../components/CourseCard.vue'
import { useLibraryStore } from '../stores/library'

const route = useRoute()
const router = useRouter()
const lib = useLibraryStore()
const cat = ref(route.query.cat || '')
const sub = ref(route.query.sub || '')
const current = computed(() => CATEGORIES.find((c) => c.id === cat.value))
const q = ref('')
let t

async function load() {
  await lib.loadCourses({ category: cat.value, sub: sub.value, q: q.value })
  router.replace({ query: { ...(cat.value && { cat: cat.value }), ...(sub.value && { sub: sub.value }) } })
}
onMounted(() => {
  load()
  lib.loadPlans()
})
watch(cat, () => {
  sub.value = ''
  load()
})
watch(sub, load)
watch(q, () => { clearTimeout(t); t = setTimeout(load, 250) })

// MY 도감: 카테고리 뱃지 8칸 (기획서) — 완주한 카테고리부터 채움
const SLOT_ICONS = ['heart', 'star', 'cat', 'apple', 'note', 'film', 'dog', 'cup']
const earned = computed(() => Object.values(lib.badges).filter((b) => b.completed > 0).length + lib.completedPlans.length)
const slots = computed(() => SLOT_ICONS.map((ic, i) => ({ ic, on: i < Math.min(8, earned.value) })))
</script>

<template>
  <PxNavBar title="도감" subtitle="누군가 만든 코스를 그대로 가져와 쓰고, 내 방식으로 고쳐요.">
    <template #end><PxButton ghost tone="ghost" icon-only label="코스 만들기" icon="plus" @click="router.push('/create')" /></template>
  </PxNavBar>
  <div class="page">
    <section>
      <div class="section__head"><span class="dk-label">MY 도감 · {{ Math.min(8, earned) }}/8</span></div>
      <div class="slot-grid">
        <div v-for="(s, i) in slots" :key="i" class="slot" :class="{ 'slot--empty': !s.on }"><PxIcon v-if="s.on" :name="s.ic" :size="38" /><span v-else>?</span></div>
      </div>
    </section>

    <section class="section">
      <PxField v-model="q" placeholder="최애, 코스 이름으로 찾기" type="search" />
      <div class="cat-tabs" role="tablist" aria-label="덕질 카테고리">
        <button role="tab" class="cat-tab" :class="{ on: !cat }" :aria-selected="!cat" @click="cat = ''"><PxIcon name="book" :size="18" /><span>전체</span></button>
        <button v-for="c in CATEGORIES" :key="c.id" role="tab" class="cat-tab" :class="[`dk-tone-${c.tone}`, { on: cat === c.id }]" :aria-selected="cat === c.id" @click="cat = c.id">
          <PxIcon :name="c.icon" :size="18" /><span>{{ c.label }}</span>
        </button>
      </div>
      <Transition name="dk-fade" mode="out-in">
        <div v-if="current" :key="current.id" class="sub-row">
          <p class="dk-small dk-muted dk-ko" style="margin: 0 0 8px">{{ current.desc }}</p>
          <div class="pill-scroll">
            <PxChip small clickable :active="!sub" @click="sub = ''">{{ current.label }} 전체</PxChip>
            <PxChip v-for="s in current.subs" :key="s.id" small clickable :active="sub === s.id" :tone="current.tone" @click="sub = s.id"><PxIcon :name="s.icon" :size="11" />{{ s.label }}</PxChip>
          </div>
        </div>
      </Transition>
    </section>

    <section class="section">
      <div v-if="lib.loading.courses && !lib.courses.length" class="grid-2"><PxSkeleton :height="140" /><PxSkeleton :height="140" /></div>
      <div v-else-if="lib.courses.length" class="grid-2"><CourseCard v-for="c in lib.courses" :key="c.id" :course="c" @open="router.push(`/course/${c.id}`)" /></div>
      <PxEmpty v-else title="맞는 코스가 아직 없어요" message="도감에 없으면 내가 만들면 돼요." mood="wink">
        <PxButton tone="yellow" icon="plus" @click="router.push('/create')">코스 만들기</PxButton>
      </PxEmpty>
      <p v-if="lib.error" class="dk-banner dk-banner--danger dk-small" style="margin-top: 12px">{{ lib.error }}</p>
    </section>
  </div>
</template>

<style scoped>
.cat-tabs { display: grid; grid-template-columns: repeat(5, 1fr); gap: 6px; margin-top: 12px; }
.cat-tab { display: flex; flex-direction: column; align-items: center; gap: 4px; padding: 10px 2px 8px; background: var(--tone, var(--dk-paper)); border: 3px solid var(--dk-line); color: var(--dk-ink); font-family: var(--dk-font-pixel); font-size: 13px; cursor: pointer; transition: transform 80ms var(--dk-step), box-shadow 80ms; }
.cat-tab.on { box-shadow: var(--dk-shadow-sm); transform: translate(-2px, -2px); outline: 3px solid var(--dk-ink); outline-offset: -7px; }
.cat-tab:not(.on) { opacity: .8; }
.sub-row { margin-top: 12px; }
</style>
