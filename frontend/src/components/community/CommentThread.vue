<script setup>
import { timeAgo } from '../../lib/format'

/** 에타식 댓글: 익명 번호 · 글쓴이 표시 · 답글 들여쓰기 · 삭제된 댓글 자리 유지 */
defineProps({ comments: { type: Array, required: true }, replyTo: { type: Number, default: 0 }, fresh: { type: Object, default: () => ({}) } })
const emit = defineEmits(['reply', 'delete', 'message'])
</script>

<template>
  <ol class="cmts" aria-label="댓글">
    <li v-for="c in comments" :key="c.id" class="cmt" :class="{ 'cmt--target': replyTo === c.id, 'cmt--fresh': fresh[c.id] }">
      <div class="cmt__row">
        <PxAvatar :name="c.author.nickname" :anonymous="c.author.anonymous || c.deleted" :size="28" />
        <div class="cmt__main">
          <div class="cmt__head dk-small">
            <b :class="{ 'cmt__pa': c.author.is_post_author }">{{ c.deleted ? '(삭제)' : c.author.nickname }}</b>
            <span class="dk-muted">{{ timeAgo(c.created_at) }}</span>
            <span class="cmt__acts">
              <button v-if="!c.deleted" class="cmt__btn" @click="emit('reply', c)"><PxIcon name="reply" :size="11" />답글</button>
              <button v-if="!c.deleted && c.author.id && !c.author.is_me" class="cmt__btn" @click="emit('message', c.author)"><PxIcon name="mail" :size="11" />쪽지</button>
              <button v-if="c.author.is_me && !c.deleted" class="cmt__btn" @click="emit('delete', c)"><PxIcon name="trash" :size="11" />삭제</button>
            </span>
          </div>
          <p class="cmt__body dk-ko" :class="{ 'dk-muted': c.deleted }">{{ c.body }}</p>
        </div>
      </div>
      <ol v-if="c.replies?.length" class="cmts cmts--replies">
        <li v-for="r in c.replies" :key="r.id" class="cmt cmt--reply" :class="{ 'cmt--fresh': fresh[r.id] }">
          <div class="cmt__row">
            <span class="cmt__elbow" aria-hidden="true">└</span>
            <PxAvatar :name="r.author.nickname" :anonymous="r.author.anonymous || r.deleted" :size="24" />
            <div class="cmt__main">
              <div class="cmt__head dk-small">
                <b :class="{ 'cmt__pa': r.author.is_post_author }">{{ r.deleted ? '(삭제)' : r.author.nickname }}</b>
                <span class="dk-muted">{{ timeAgo(r.created_at) }}</span>
                <span class="cmt__acts">
                  <button v-if="r.author.is_me && !r.deleted" class="cmt__btn" @click="emit('delete', r)"><PxIcon name="trash" :size="11" />삭제</button>
                </span>
              </div>
              <p class="cmt__body dk-ko" :class="{ 'dk-muted': r.deleted }">{{ r.body }}</p>
            </div>
          </div>
        </li>
      </ol>
    </li>
  </ol>
</template>

<style scoped>
.cmts { list-style: none; margin: 0; padding: 0; }
.cmt { padding: 12px 0; }
.cmt + .cmt { border-top: 2px dashed var(--dk-line); }
.cmt--target { background: var(--dk-yellow); margin: 0 -12px; padding: 12px; }
.cmt--fresh { animation: fresh 1.4s steps(6) 1; }
@keyframes fresh { from { background: var(--dk-mint); } to { background: transparent; } }
.cmt__row { display: flex; gap: 10px; align-items: flex-start; }
.cmt__main { flex: 1; min-width: 0; }
.cmt__head { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.cmt__pa { color: var(--dk-info); }
.cmt__acts { margin-left: auto; display: inline-flex; gap: 4px; }
.cmt__btn { display: inline-flex; gap: 3px; align-items: center; background: var(--dk-paper); border: 2px solid var(--dk-line); padding: 1px 6px; font-size: 11px; cursor: pointer; color: var(--dk-ink); font-family: var(--dk-font-pixel); }
.cmt__btn:active { transform: translate(1px, 1px); }
.cmt__body { margin: 4px 0 0; white-space: pre-wrap; word-break: break-word; }
.cmts--replies { margin: 8px 0 0 18px; padding: 4px 10px; background: var(--dk-cream); border-left: 3px solid var(--dk-line); }
.cmt--reply { padding: 8px 0; }
.cmt__elbow { font-family: var(--dk-font-mono); color: var(--dk-ink-mute); }
</style>
