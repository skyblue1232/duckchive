<script setup>
import { usePxConfirm, usePxToast } from '@duckchive/design'
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../../api/client'
import CourseMiniBox from '../../components/community/CourseMiniBox.vue'

/**
 * 코스 담기 화면 — 코스만 보여 준다.
 *  · 커뮤니티 코스: 글에 붙은 코스 모아 보기 → 여러 개 골라 한 번에 담기
 *  · 담은 코스: 여러 개 골라 한 번에 빼기 / 하나 골라 일정 만들기
 */
const route = useRoute()
const router = useRouter()
const toast = usePxToast()
const confirm = usePxConfirm()
const tab = ref(route.query.tab === 'community' ? 'community' : 'saved')
const saved = ref([])
const community = ref([])
const selected = ref(new Set())
const q = ref('')
const loading = ref(false)
const working = ref(false)
const error = ref('')

const list = computed(() => {
  const src = tab.value === 'saved' ? saved.value : community.value
  const s = q.value.trim().toLowerCase()
  return s ? src.filter((c) => (c.title + c.artist + c.places.join(' ')).toLowerCase().includes(s)) : src
})
const selectable = computed(() => (tab.value === 'saved' ? list.value : list.value.filter((c) => !c.saved)))
const allOn = computed(() => selectable.value.length > 0 && selectable.value.every((c) => selected.value.has(c.id)))

async function load() {
  loading.value = true
  error.value = ''
  try {
    const [s, c] = await Promise.all([api.savedCourses(), api.communityCourses()])
    saved.value = s.courses
    community.value = c.courses
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}
onMounted(load)
watch(tab, () => {
  selected.value = new Set()
  router.replace({ query: { tab: tab.value } })
})

function toggle(c, on) {
  const s = new Set(selected.value)
  on ? s.add(c.id) : s.delete(c.id)
  selected.value = s
}
function toggleAll() {
  selected.value = allOn.value ? new Set() : new Set(selectable.value.map((c) => c.id))
}

async function addSelected() {
  working.value = true
  try {
    const r = await api.addSaved([...selected.value])
    saved.value = r.courses
    const ids = new Set(r.courses.map((c) => c.id))
    community.value = community.value.map((c) => ({ ...c, saved: ids.has(c.id) }))
    toast.ok(`${r.added}개 담았어요${r.skipped ? ` (이미 담은 ${r.skipped}개 제외)` : ''}`)
    selected.value = new Set()
  } catch (e) {
    toast.err(e.message)
  } finally {
    working.value = false
  }
}
async function removeSelected() {
  const n = selected.value.size
  if (!(await confirm({ title: '코스 빼기', message: `고른 코스 ${n}개를 보관함에서 뺄까요? (내 일정은 그대로예요)`, okText: '빼기', danger: true }))) return
  working.value = true
  try {
    const r = await api.removeSaved([...selected.value])
    saved.value = r.courses
    const ids = new Set(r.courses.map((c) => c.id))
    community.value = community.value.map((c) => ({ ...c, saved: ids.has(c.id) }))
    toast.ok(`${r.removed}개 뺐어요`)
    selected.value = new Set()
  } catch (e) {
    toast.err(e.message)
  } finally {
    working.value = false
  }
}
function planOne() {
  const [id] = selected.value
  router.push({ path: `/course/${id}`, query: { add: 1 } })
}
</script>

<template>
  <div class="page saved-page">
    <PxNavBar title="코스 담기" subtitle="코스만 모아 보기" back @back="router.back()" />
    <PxSegmented v-model="tab" block :options="[{ value: 'saved', label: `담은 코스 ${saved.length}` }, { value: 'community', label: '커뮤니티 코스' }]" />
    <div class="saved-tools">
      <input v-model="q" class="dk-input" placeholder="코스·장소 검색" aria-label="코스 검색" />
      <PxCheck :model-value="allOn" label="전체 선택" @update:model-value="toggleAll"><span class="dk-small dk-pixel">전체</span></PxCheck>
    </div>
    <p v-if="error" class="dk-banner dk-banner--danger dk-small">{{ error }}</p>
    <PxSkeleton v-if="loading && !list.length" :height="240" />

    <ul v-else class="saved-list">
      <li v-for="c in list" :key="c.id" :class="{ on: selected.has(c.id), done: tab === 'community' && c.saved }">
        <PxCheck v-if="tab === 'saved' || !c.saved" :model-value="selected.has(c.id)" :label="`${c.title} 선택`" @update:model-value="toggle(c, $event)" />
        <span v-else class="saved-list__done dk-pixel" title="이미 담음"><PxIcon name="check" :size="12" /></span>
        <div class="saved-list__box">
          <CourseMiniBox :course="c" :savable="false" @open="router.push(`/course/${c.id}`)" />
          <div class="saved-list__src dk-small dk-muted dk-ko">
            <template v-if="c.source_post">
              <PxIcon name="chat" :size="10" />
              <router-link :to="`/community/p/${c.source_post.id}`">{{ c.source_post.title || '원본 글' }}</router-link>
            </template>
            <template v-if="tab === 'community'"> · 담은 사람 {{ c.saved_count }} · 글 {{ c.post_count }}</template>
          </div>
        </div>
      </li>
    </ul>
    <PxEmpty v-if="!loading && !list.length" :title="tab === 'saved' ? '아직 담은 코스가 없어요' : '커뮤니티 코스가 없어요'"
      :message="tab === 'saved' ? '커뮤니티 코스 탭에서 마음에 드는 코스를 여러 개 골라 담아 보세요.' : ''">
      <PxButton v-if="tab === 'saved'" tone="yellow" @click="tab = 'community'">커뮤니티 코스 보기</PxButton>
    </PxEmpty>

    <Transition name="dk-fade">
      <div v-if="selected.size" class="select-bar" role="toolbar" aria-label="선택한 코스">
        <span class="dk-pixel">{{ selected.size }}개 선택</span>
        <PxButton tone="ghost" size="sm" @click="selected = new Set()">해제</PxButton>
        <template v-if="tab === 'saved'">
          <PxButton v-if="selected.size === 1" size="sm" icon="calendar" @click="planOne">일정 만들기</PxButton>
          <PxButton tone="danger" size="sm" icon="trash" :loading="working" @click="removeSelected">빼기</PxButton>
        </template>
        <PxButton v-else tone="tomato" size="sm" icon="bookmark" :loading="working" @click="addSelected">담기</PxButton>
      </div>
    </Transition>
  </div>
</template>

<style scoped>
.saved-page { padding-bottom: calc(var(--dk-tabbar-h) + var(--dk-safe-bottom) + 90px); }
.saved-tools { display: flex; gap: 12px; align-items: center; margin: 12px 0; }
.saved-tools .dk-input { min-height: 44px; flex: 1; }
.saved-list { list-style: none; margin: 0; padding: 0; display: grid; gap: 12px; }
.saved-list li { display: flex; gap: 10px; align-items: flex-start; padding: 6px; border: 3px solid transparent; transition: border-color 80ms; }
.saved-list li.on { border-color: var(--dk-tomato); background: var(--dk-paper); }
.saved-list li.done { opacity: .75; }
.saved-list li > .dk-check { margin-top: 10px; }
.saved-list__done { width: 24px; height: 24px; margin-top: 10px; display: grid; place-items: center; flex: none; border: 3px solid var(--dk-line); background: var(--dk-leaf); color: #fff; }
.saved-list__box { flex: 1; min-width: 0; display: grid; gap: 4px; }
.saved-list__src a { color: inherit; }
.select-bar { position: fixed; left: 12px; right: 12px; bottom: calc(var(--dk-tabbar-h) + var(--dk-safe-bottom) + 12px); z-index: 30; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; justify-content: flex-end;
  padding: 10px 12px; background: var(--dk-yellow); border: 3px solid var(--dk-line); box-shadow: var(--dk-shadow); max-width: 616px; margin: 0 auto; }
.select-bar > span { margin-right: auto; }
@media (min-width: 900px) { .select-bar { left: calc(var(--dk-rail-w) + 24px); bottom: 24px; } }
</style>
