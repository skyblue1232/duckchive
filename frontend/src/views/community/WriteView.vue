<script setup>
import { BOARDS, CATEGORIES, WORK_TYPES } from '@duckchive/config'
import { usePxToast } from '@duckchive/design'
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../../api/client'
import PostSummaryBox from '../../components/community/PostSummaryBox.vue'
import { courseMini as toMini } from '../../lib/community'

const route = useRoute()
const router = useRouter()
const toast = usePxToast()
const editId = route.query.edit ? Number(route.query.edit) : null

const form = reactive({ board_id: route.query.board && BOARDS[route.query.board] ? route.query.board : 'course', title: '', body: '', anonymous: false, course_ids: [] })
const challenge = reactive({ goal: '', place: '', rules: ['', '', ''], difficulty: 2, period: '', reward: '' })
const place = reactive({ work: '', work_type: 'drama', scene: '', place_name: '', address: '', tip: '' })
const allCourses = ref([])
const picker = ref(false)
const pickQ = ref('')
const saving = ref(false)
const error = ref('')

const type = computed(() => ({ course: 'course', challenge: 'challenge', pilgrim: 'place', free: 'free' })[form.board_id])
const picked = computed(() => form.course_ids.map((id) => allCourses.value.find((c) => c.id === id)).filter(Boolean))
const filtered = computed(() => {
  const q = pickQ.value.trim().toLowerCase()
  return q ? allCourses.value.filter((c) => (c.title + c.artist).toLowerCase().includes(q)) : allCourses.value
})
const payload = computed(() => (type.value === 'challenge' ? { ...challenge, rules: challenge.rules.filter((r) => r.trim()) } : type.value === 'place' ? { ...place } : {}))
/** 미리보기: 서버와 같은 모양으로 만들어 PostSummaryBox 에 그대로 넣는다 */
const preview = computed(() => ({
  type: type.value,
  payload: type.value === 'place' ? { ...place, work_type_label: WORK_TYPES.find((w) => w.value === place.work_type)?.label } : payload.value,
  counts: { likes: 0, saves: 0, comments: 0, joins: 0, done: 0 }, me: { joined: null },
  courses: picked.value.map((c) => ({ ...toMini(c), saved: false })),
}))
const valid = computed(() => form.title.trim() && form.body.trim() && (type.value !== 'course' || form.course_ids.length)
  && (type.value !== 'challenge' || challenge.goal.trim()) && (type.value !== 'place' || (place.work.trim() && place.place_name.trim())))

onMounted(async () => {
  try {
    allCourses.value = (await api.courses()).courses
    if (editId) {
      const { post } = await api.getPost(editId)
      if (!post.author.is_me) throw new Error('내가 쓴 글만 고칠 수 있어요.')
      Object.assign(form, { board_id: post.board_id, title: post.title, body: post.body, anonymous: post.author.anonymous, course_ids: post.courses.map((c) => c.id) })
      if (post.type === 'challenge') Object.assign(challenge, { ...post.payload, rules: [...post.payload.rules, '', '', ''].slice(0, Math.max(3, post.payload.rules.length)) })
      if (post.type === 'place') Object.assign(place, post.payload)
    }
  } catch (e) {
    error.value = e.message
  }
})

function toggle(id) {
  const i = form.course_ids.indexOf(id)
  if (i >= 0) form.course_ids.splice(i, 1)
  else if (form.course_ids.length >= 5) toast.info('코스는 5개까지 붙일 수 있어요')
  else form.course_ids.push(id)
}

async function submit() {
  if (!valid.value) return
  saving.value = true
  error.value = ''
  try {
    const body = { title: form.title, body: form.body, payload: payload.value, course_ids: form.course_ids }
    const post = editId ? await api.patchPost(editId, body) : await api.createPost({ ...body, board_id: form.board_id, anonymous: form.anonymous })
    toast.ok(editId ? '글을 고쳤어요' : '글을 올렸어요!')
    router.replace(`/community/p/${post.id}`)
  } catch (e) {
    error.value = e.message
  } finally {
    saving.value = false
  }
}
const catOf = (c) => CATEGORIES.find((x) => x.id === c.category) || CATEGORIES[0]
</script>

<template>
  <div class="page write">
    <PxNavBar :title="editId ? '글 고치기' : '글쓰기'" :large="false" back @back="router.back()">
      <template #end><PxButton tone="tomato" size="sm" :disabled="!valid" :loading="saving" @click="submit">{{ editId ? '저장' : '올리기' }}</PxButton></template>
    </PxNavBar>

    <div class="dk-stack">
      <div v-if="!editId" class="board-pick" role="radiogroup" aria-label="게시판">
        <PxChip v-for="(b, id) in BOARDS" :key="id" clickable :active="form.board_id === id" :tone="b.tone" role="radio" :aria-checked="form.board_id === id" @click="form.board_id = id">
          <PxIcon :name="b.icon" :size="13" />{{ b.label }}
        </PxChip>
      </div>

      <PxField v-model="form.title" label="제목" maxlength="60" placeholder="한 줄로 자랑해 주세요" />
      <PxField v-model="form.body" label="내용" multiline maxlength="3000" placeholder="후기·팁·주의할 점을 적어 주세요" />

      <!-- 타입별 요약 박스 입력 -->
      <fieldset v-if="type === 'challenge'" class="box-form dk-card dk-card--flat dk-tone-mint">
        <legend class="dk-pixel"><PxIcon name="mountain" :size="13" /> 챌린지 박스</legend>
        <PxField v-model="challenge.goal" label="목표" maxlength="60" placeholder="예: 정상 가서 라면 먹기" />
        <div class="grid-2"><PxField v-model="challenge.place" label="장소" placeholder="예: 북한산 백운대" /><PxField v-model="challenge.period" label="기간" placeholder="예: 11.20 ~ 11.30" /></div>
        <div class="dk-field">
          <span class="dk-field__label dk-pixel">난이도</span>
          <PxSegmented v-model="challenge.difficulty" :options="[{ value: 1, label: '★ 쉬움' }, { value: 2, label: '★★ 보통' }, { value: 3, label: '★★★ 어려움' }]" />
        </div>
        <div class="dk-field">
          <span class="dk-field__label dk-pixel">인증 규칙 (최대 5개)</span>
          <input v-for="(_, i) in challenge.rules" :key="i" v-model="challenge.rules[i]" class="dk-input" maxlength="40" :placeholder="`규칙 ${i + 1}`" :aria-label="`규칙 ${i + 1}`" />
          <PxButton v-if="challenge.rules.length < 5" size="sm" icon="plus" @click="challenge.rules.push('')">규칙 추가</PxButton>
        </div>
        <PxField v-model="challenge.reward" label="완료 보상(칭호)" placeholder="예: 정상라면 칭호" />
      </fieldset>

      <fieldset v-if="type === 'place'" class="box-form dk-card dk-card--flat dk-tone-pink">
        <legend class="dk-pixel"><PxIcon name="film" :size="13" /> 장면 박스</legend>
        <div class="dk-field"><span class="dk-field__label dk-pixel">작품 종류</span><PxSegmented v-model="place.work_type" :options="WORK_TYPES" /></div>
        <PxField v-model="place.work" label="작품 이름" placeholder="예: 여름의 끝" />
        <PxField v-model="place.scene" label="장면" placeholder="예: 2화 계단 고백 장면" />
        <div class="grid-2"><PxField v-model="place.place_name" label="장소 이름" /><PxField v-model="place.address" label="주소(선택)" /></div>
        <PxField v-model="place.tip" label="방문 팁" placeholder="예: 오전 10시 전이 한산" />
      </fieldset>

      <!-- 코스 첨부 (코스 자랑은 필수, 나머지는 선택) -->
      <section class="box-form dk-card dk-card--flat dk-tone-yellow">
        <div class="section__head" style="margin: 0">
          <b class="dk-pixel"><PxIcon name="pin" :size="13" /> 코스 붙이기 {{ type === 'course' ? '(필수)' : '(선택)' }}</b>
          <PxButton size="sm" icon="plus" @click="picker = true">코스 고르기 {{ form.course_ids.length }}/5</PxButton>
        </div>
        <p v-if="!picked.length" class="dk-small dk-muted dk-ko" style="margin: 0">도감 코스나 내가 만든 코스를 붙이면 읽는 사람이 바로 '코스 담기' 할 수 있어요. <router-link to="/create">새 코스 만들기 ›</router-link></p>
      </section>

      <div v-if="type !== 'free' || picked.length">
        <div class="dk-label" style="margin-bottom: 6px">미리보기</div>
        <PostSummaryBox :post="preview" />
      </div>

      <PxToggle v-if="!editId" v-model="form.anonymous" label="익명으로 올리기 (랭킹 점수에는 들어가지 않아요)" />
      <p v-if="error" class="dk-banner dk-banner--danger dk-small">{{ error }}</p>
      <PxButton tone="tomato" block size="lg" :disabled="!valid" :loading="saving" @click="submit">{{ editId ? '저장하기' : '올리기' }}</PxButton>
    </div>

    <PxSheet v-model="picker" title="붙일 코스 고르기">
      <input v-model="pickQ" class="dk-input" placeholder="코스·아티스트 검색" aria-label="코스 검색" style="margin-bottom: 10px" />
      <ul class="pick-list">
        <li v-for="c in filtered" :key="c.id">
          <PxCheck :model-value="form.course_ids.includes(c.id)" :label="c.title" @update:model-value="toggle(c.id)">
            <span class="pick-item">
              <PxChip small :tone="catOf(c).tone">{{ c.category_label }}</PxChip>
              <span class="dk-ko">{{ c.title }}</span>
              <span class="dk-small dk-muted">미션 {{ c.missions.length }} · {{ c.creator.name }}</span>
            </span>
          </PxCheck>
        </li>
      </ul>
      <template #footer><PxButton tone="ink" block @click="picker = false">{{ form.course_ids.length }}개 붙이기</PxButton></template>
    </PxSheet>
  </div>
</template>

<style scoped>
.write { padding-bottom: calc(var(--dk-tabbar-h) + var(--dk-safe-bottom) + 24px); }
.board-pick { display: flex; flex-wrap: wrap; gap: 8px; }
.box-form { display: grid; gap: 12px; border: 3px solid var(--dk-line); padding: 14px; margin: 0; background: var(--tone, var(--dk-paper)); }
.box-form legend { padding: 0 6px; background: var(--dk-paper); border: 2px solid var(--dk-line); }
.pick-list { list-style: none; margin: 0; padding: 0; display: grid; gap: 4px; }
.pick-list li { padding: 8px 0; border-bottom: 2px dashed var(--dk-line); }
.pick-item { display: grid; gap: 2px; text-align: left; }
</style>
