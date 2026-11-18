<script setup>
import { BOARDS } from '@duckchive/config'
import { computed } from 'vue'
import { timeAgo } from '../../lib/format'
import PostSummaryBox from './PostSummaryBox.vue'

const props = defineProps({ post: { type: Object, required: true }, showBoard: Boolean, rank: { type: Number, default: 0 } })
const emit = defineEmits(['open', 'open-course'])
const board = computed(() => BOARDS[props.post.board_id] || BOARDS.free)
</script>

<template>
  <article class="pli" @click="emit('open', post)">
    <div v-if="rank" class="pli__rank dk-pixel" :class="`pli__rank--${Math.min(rank, 4)}`">{{ rank }}</div>
    <div class="pli__main">
      <div class="pli__top dk-small">
        <PxChip v-if="showBoard" small :tone="board.tone"><PxIcon :name="board.icon" :size="11" />{{ board.label }}</PxChip>
        <span v-if="post.hot" class="pli__hot dk-pixel"><PxIcon name="fire" :size="11" />HOT</span>
        <span class="dk-muted">{{ timeAgo(post.created_at) }}</span>
      </div>
      <h3 class="pli__title dk-ko">{{ post.title }}</h3>
      <p class="pli__body dk-ko dk-small">{{ post.body }}</p>
      <PostSummaryBox :post="post" compact @open-course="emit('open-course', $event)" />
      <div class="pli__meta dk-small">
        <span class="pli__author"><PxAvatar :name="post.author.nickname" :anonymous="post.author.anonymous" :size="18" />{{ post.author.nickname }}</span>
        <span class="pli__stats">
          <span :class="{ on: post.me.liked }"><PxIcon name="heart" mono :size="11" />{{ post.counts.likes }}</span>
          <span><PxIcon name="chat" :size="11" />{{ post.counts.comments }}</span>
          <span :class="{ on: post.me.saved }"><PxIcon name="bookmark" :size="11" />{{ post.counts.saves }}</span>
          <span class="pli__score dk-pixel" title="점수">{{ post.score }}점</span>
        </span>
      </div>
    </div>
  </article>
</template>

<style scoped>
.pli { display: flex; gap: 10px; padding: 14px 16px; background: var(--dk-paper); cursor: pointer; transition: background 80ms; }
.pli:hover { background: var(--dk-cream); }
.pli + .pli { border-top: 2px dashed var(--dk-line); }
.pli__main { flex: 1; min-width: 0; display: grid; gap: 6px; }
.pli__top { display: flex; align-items: center; gap: 8px; }
.pli__hot { display: inline-flex; gap: 2px; align-items: center; color: var(--dk-tomato); font-size: 11px; }
.pli__title { margin: 0; font-size: 16px; font-weight: 700; line-height: 1.35; }
.pli__body { margin: 0; color: var(--dk-ink-soft); display: -webkit-box; -webkit-line-clamp: 2; line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.pli__meta { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-top: 2px; }
.pli__author { display: inline-flex; align-items: center; gap: 6px; min-width: 0; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }
.pli__stats { display: inline-flex; gap: 10px; color: var(--dk-ink-soft); white-space: nowrap; }
.pli__stats > span { display: inline-flex; gap: 3px; align-items: center; }
.pli__stats .on { color: var(--dk-ink); font-weight: 700; }
.pli__score { color: var(--dk-ink); }
.pli__rank { flex: none; width: 32px; height: 32px; display: grid; place-items: center; border: 3px solid var(--dk-line); background: var(--dk-paper); font-size: 15px; }
.pli__rank--1 { background: var(--dk-star); box-shadow: var(--dk-shadow-sm); }
.pli__rank--2 { background: #e4e4ee; }
.pli__rank--3 { background: #f3c79a; }
</style>
