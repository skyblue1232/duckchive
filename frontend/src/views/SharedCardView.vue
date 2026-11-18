<script setup>
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api/client'
import AddPlanSheet from '../components/AddPlanSheet.vue'
import SungdeokCard from '../components/SungdeokCard.vue'

const route = useRoute()
const router = useRouter()
const card = ref(null)
const course = ref(null)
const error = ref('')
const sheet = ref(false)

onMounted(async () => {
  try {
    card.value = await api.card(route.params.slug)
    course.value = await api.course(card.value.course_id)
  } catch (e) {
    error.value = e.message
  }
})
</script>

<template>
  <PxNavBar title="성덕기" back :large="false" @back="router.push('/')" />
  <div class="page dk-stack" style="padding-top: 8px">
    <PxEmpty v-if="error" title="카드를 찾을 수 없어요" :message="error"><PxButton @click="router.push('/dex')">도감 구경하기</PxButton></PxEmpty>
    <PxSkeleton v-else-if="!card" :height="260" />
    <template v-else>
      <SungdeokCard :title="card.course_title" :progress="card.progress" :date="card.completed_at" :sample="card.sample" :creator="card.creator.name" />
      <section>
        <div class="section__head"><h2 class="dk-subtitle">공개한 인증</h2></div>
        <div class="dk-rows">
          <div v-for="m in card.missions" :key="m.id" class="mission-row">
            <span class="mission-no" :class="{ 'mission-no--done': m.done }"><PxIcon v-if="m.done" name="check" :size="14" /><template v-else>·</template></span>
            <div class="dk-grow dk-ko"><div class="dk-row-item__title">{{ m.title }}</div>
              <div v-if="m.note" class="dk-small">“{{ m.note }}”</div>
              <img v-if="m.photo" :src="m.photo" alt="공개된 인증 사진" class="proof" />
              <div v-else-if="m.done" class="dk-small dk-muted">인증은 비공개예요</div></div>
          </div>
        </div>
      </section>
      <div class="sticky-cta"><PxButton block size="lg" tone="tomato" :disabled="!course" @click="sheet = true">나도 도전</PxButton></div>
      <AddPlanSheet v-model="sheet" :course="course" />
    </template>
  </div>
</template>

<style scoped>
.proof { margin-top: 6px; border: 3px solid var(--dk-line); width: 100%; max-height: 220px; object-fit: cover; }
</style>
