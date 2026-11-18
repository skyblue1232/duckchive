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
const q = ref('')
let t

async function load() {
  await lib.loadCourses({ category: cat.value, q: q.value })
}
onMounted(() => {
  load()
  lib.loadPlans()
})
watch(cat, load)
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
      <div class="pill-scroll" style="margin-top: 10px">
        <PxChip clickable :active="!cat" @click="cat = ''">전체</PxChip>
        <PxChip v-for="c in CATEGORIES" :key="c.id" clickable :active="cat === c.id" :tone="c.tone" @click="cat = c.id"><PxIcon :name="c.icon" :size="13" />{{ c.label }}</PxChip>
      </div>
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
