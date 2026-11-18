<script setup>
import ChallengeBox from './ChallengeBox.vue'
import CourseMiniBox from './CourseMiniBox.vue'
import DukkuBox from './DukkuBox.vue'
import PlaceBox from './PlaceBox.vue'

/** 게시글 타입에 맞는 요약 박스. challenge·place(투어)·dukku 박스 + 첨부 코스 박스 */
defineProps({ post: { type: Object, required: true }, compact: Boolean, busyCourse: { type: String, default: '' } })
const emit = defineEmits(['open-course', 'toggle-course'])
</script>

<template>
  <div v-if="post.type !== 'free' || post.courses.length" class="psbox">
    <ChallengeBox v-if="post.type === 'challenge'" :payload="post.payload" :counts="post.counts" :status="post.me.joined" :compact="compact" />
    <PlaceBox v-else-if="post.type === 'place'" :payload="post.payload" :compact="compact" />
    <DukkuBox v-else-if="post.type === 'dukku'" :payload="post.payload" :compact="compact" />
    <template v-if="post.courses.length">
      <div v-if="compact" class="psbox__courses">
        <CourseMiniBox :course="post.courses[0]" compact :savable="false" @open="emit('open-course', $event)" />
        <span v-if="post.courses.length > 1" class="dk-small dk-pixel dk-muted">+ 코스 {{ post.courses.length - 1 }}개 더</span>
      </div>
      <div v-else class="psbox__courses">
        <CourseMiniBox v-for="c in post.courses" :key="c.id" :course="c" :busy="busyCourse === c.id"
          @open="emit('open-course', $event)" @toggle-save="emit('toggle-course', $event)" />
      </div>
    </template>
  </div>
</template>

<style scoped>
.psbox { display: grid; gap: 8px; }
.psbox__courses { display: grid; gap: 8px; }
</style>
