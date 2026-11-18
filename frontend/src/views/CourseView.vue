<script setup>
import { CATEGORIES, MISSION_KINDS } from '@duckchive/config'
import { usePxToast } from '@duckchive/design'
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api/client'
import AddPlanSheet from '../components/AddPlanSheet.vue'
import { useChatStore } from '../stores/chat'

const route = useRoute()
const router = useRouter()
const toast = usePxToast()
const chat = useChatStore()
const course = ref(null)
const error = ref('')
const sheet = ref(false)
const cat = computed(() => CATEGORIES.find((c) => c.id === course.value?.category) || CATEGORIES[0])
const total = computed(() => course.value?.missions.reduce((s, m) => s + m.dwell_min, 0) || 0)

async function load() {
  try {
    course.value = await api.course(route.params.id)
  } catch (e) {
    error.value = e.message
  }
}
onMounted(load)

async function react(kind) {
  try {
    course.value = await api.react(course.value.id, kind)
  } catch (e) {
    toast.err(e.message)
  }
}
function ask() {
  chat.setContext({ course_id: course.value.id, label: course.value.title })
  router.push('/chat')
}
</script>

<template>
  <PxNavBar :title="course?.title || '코스'" back :large="false" @back="router.back()" />
  <div class="page" style="padding-top: 8px">
    <PxEmpty v-if="error" title="코스를 못 찾았어요" :message="error" />
    <PxSkeleton v-else-if="!course" :height="220" />
    <template v-else>
      <PxCard :tone="cat.tone">
        <div class="meta-row">
          <PxChip small tone="white"><PxIcon :name="cat.icon" :size="12" />{{ course.category_label }}</PxChip>
          <span v-if="course.sample" class="sample-tag">예시 데이터</span>
        </div>
        <h1 class="dk-title" style="margin: 8px 0 6px">{{ course.title }}</h1>
        <p class="dk-ko" style="margin: 0 0 10px">{{ course.summary }}</p>
        <dl class="kv">
          <dt>만든 사람</dt><dd>{{ course.creator.name }} · {{ course.creator.badge }}</dd>
          <dt>최애</dt><dd>{{ course.artist || '-' }}</dd>
          <dt>소요</dt><dd>미션 {{ course.missions.length }}개 · 머무는 시간 {{ total }}분</dd>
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
              <div class="dk-small" style="margin-top: 4px">
                <PxChip small tone="mint"><PxIcon name="check" :size="9" />{{ m.relation.text }}</PxChip>
                <span class="dk-muted"> {{ m.relation.source }} · 확인 {{ m.relation.checked_at }}</span>
              </div>
              <div v-if="m.alt" class="dk-small dk-muted" style="margin-top: 2px">대체: {{ m.alt.title }}</div>
            </div>
          </div>
        </div>
        <p class="dk-small dk-muted dk-ko" style="margin: 8px 0 0">최애와 장소·아이템의 관계는 확인된 것만, 출처와 함께 보여 줘요.</p>
      </section>

      <section class="section">
        <div class="section__head"><h2 class="dk-subtitle">반응</h2></div>
        <div class="meta-row">
          <PxChip clickable :active="course.my_reactions.includes('want')" tone="pink" @click="react('want')"><PxIcon name="heart" :size="12" />나도 해보고 싶어요 {{ course.reactions.want }}</PxChip>
          <PxChip clickable :active="course.my_reactions.includes('helpful')" tone="mint" @click="react('helpful')"><PxIcon name="check" :size="11" />도움 됐어요 {{ course.reactions.helpful }}</PxChip>
        </div>
        <p class="dk-small dk-muted dk-ko" style="margin: 6px 0 0">반응은 인기일 뿐, 성덕 인정과는 따로예요. 끝까지 해내면 바로 성덕이에요.</p>
      </section>

      <div class="sticky-cta">
        <PxButton tone="white" icon="chat" @click="ask">토마에게 묻기</PxButton>
        <PxButton class="dk-grow" tone="tomato" size="lg" @click="sheet = true">나도 도전</PxButton>
      </div>
      <AddPlanSheet v-model="sheet" :course="course" />
    </template>
  </div>
</template>
