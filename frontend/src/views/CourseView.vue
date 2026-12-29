<script setup>
import { MISSION_KINDS, categoryOf } from '@duckchive/config'
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api/client'
import AddPlanSheet from '../components/AddPlanSheet.vue'
import AskTomaButton from '../components/AskTomaButton.vue'
import CategoryChip from '../components/CategoryChip.vue'
import CourseRoute from '../components/CourseRoute.vue'
import { useChatStore } from '../stores/chat'

const route = useRoute()
const router = useRouter()
const chat = useChatStore()
const course = ref(null)
const error = ref('')
const sheet = ref(route.query.add === '1')
const cat = computed(() => categoryOf(course.value?.category))
const total = computed(() => course.value?.missions.reduce((s, m) => s + m.dwell_min, 0) || 0)

async function load() {
  try {
    course.value = await api.course(route.params.id)
  } catch (e) {
    error.value = e.message
  }
}
onMounted(load)

function ask() {
  chat.open({ context: { course_id: course.value.id, label: course.value.title } })
  router.push('/chat')
}
</script>

<template>
  <PxNavBar :title="course?.title || '코스'" back :large="false" @back="router.back()" />
  <div class="page" style="padding-top: 8px">
    <PxEmpty v-if="error" title="코스를 못 찾았어요" :message="error" />
    <PxSkeleton v-else-if="!course" :height="220" />
    <template v-else>
      <PxCard tone="white">
        <div class="meta-row">
          <CategoryChip :course="course" :tone="cat.tone" />
        </div>
        <h1 class="dk-title" style="margin: 8px 0 6px">{{ course.title }}</h1>
        <p class="dk-ko" style="margin: 0 0 10px">{{ course.summary }}</p>
        <dl class="kv">
          <dt>만든 사람</dt><dd>{{ course.creator.name }} · {{ course.creator.badge }}</dd>
          <dt>최애</dt><dd>{{ course.artist || '-' }}</dd>
          <dt>소요</dt><dd>미션 {{ course.missions.length }}개 · 머무는 시간 {{ total }}분</dd>
          <dt>도전</dt><dd>{{ course.challengers }}명</dd>
          <template v-if="course.event_period"><dt>행사 기간</dt><dd>{{ course.event_period.start }} ~ {{ course.event_period.end }}</dd></template>
        </dl>
      </PxCard>

      <section class="section">
        <div class="section__head"><h2 class="dk-subtitle">미션 순서</h2></div>
        <div class="dk-rows">
          <div v-for="m in course.missions" :key="m.id" class="mission-row">
            <span class="mission-no">{{ m.order }}</span>
            <div class="dk-grow dk-ko">
              <div class="dk-row-item__title"><PxIcon :name="MISSION_KINDS[m.kind]?.icon || 'pin'" :size="14" /> {{ m.title }}</div>
              <div class="dk-small dk-muted">{{ m.place_name }}{{ m.address ? ` · ${m.address}` : '' }} · {{ m.dwell_min }}분</div>
              <div class="mission-rel dk-small">
                <PxChip small tone="mint"><PxIcon name="check" :size="9" />{{ m.relation.text }}</PxChip>
                <span class="dk-muted">{{ m.relation.source }} · 확인 <span class="nowrap">{{ m.relation.checked_at }}</span></span>
              </div>
              <div v-if="m.alt" class="dk-small dk-muted" style="margin-top: 2px">대체: {{ m.alt.title }}</div>
            </div>
          </div>
        </div>
        <p class="dk-small dk-muted dk-ko" style="margin: 8px 0 0">최애와 장소·아이템의 관계는 확인된 것만, 출처와 함께 보여 줘요.</p>
      </section>

      <section class="section"><CourseRoute :course-id="course.id" /></section>

      <div class="sticky-cta">
        <AskTomaButton :course-id="course.id" :label="course.title" text="토마에게 묻기" />
        <PxButton class="dk-grow" tone="tomato" size="lg" @click="sheet = true">나도 도전</PxButton>
      </div>
      <AddPlanSheet v-model="sheet" :course="course" />
    </template>
  </div>
</template>
