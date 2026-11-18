<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import ShowCardSheet from '../components/ShowCardSheet.vue'

const router = useRouter()
const sheet = ref(false)
const card = ref(null)
const PHRASES = [
  { ko: '여기에서 사진을 찍어도 되나요?', en: 'May I take photos here?', ja: 'ここで写真を撮ってもいいですか？', zh: '可以在这里拍照吗？' },
  { ko: '여기에서 영상을 찍어도 되나요?', en: 'May I record a video here?', ja: 'ここで動画を撮ってもいいですか？', zh: '可以在这里拍视频吗？' },
  { ko: '특전은 아직 남아 있나요?', en: 'Are there still any bonus items left?', ja: '特典はまだ残っていますか？', zh: '特典还有剩余吗？' },
  { ko: '대기 줄은 여기가 맞나요?', en: 'Is this the line?', ja: 'ここが待機列ですか？', zh: '这里是排队的地方吗？' },
  { ko: '방명록에 글을 써도 되나요?', en: 'May I write in the guestbook?', ja: 'ゲストブックに書いてもいいですか？', zh: '可以在留言本上留言吗？' },
  { ko: '컵홀더를 받을 수 있나요?', en: 'Can I get a cup sleeve?', ja: 'カップホルダーをもらえますか？', zh: '可以领杯套吗？' },
  { ko: '이 주소로 가고 싶어요.', en: 'I would like to go to this address.', ja: 'この住所に行きたいです。', zh: '我想去这个地址。' },
  { ko: '카드로 결제할 수 있나요?', en: 'Can I pay by card?', ja: 'カードで支払えますか？', zh: '可以刷卡吗？' },
]
function open(p) {
  card.value = p
  sheet.value = true
}
</script>

<template>
  <PxNavBar title="보여주기 카드" subtitle="화면만 보여 주면 돼요. 영어 먼저, 이후 일본어·중국어." back @back="router.back()" />
  <div class="page dk-stack">
    <PxCard v-for="p in PHRASES" :key="p.ko" press tone="mint" small @click="open(p)">
      <div class="dk-pixel dk-ko" style="font-size: 17px">{{ p.ko }}</div>
      <div class="dk-small dk-muted">{{ p.en }}</div>
    </PxCard>
    <p class="dk-small dk-muted dk-ko">한국어 이름과 주소는 항상 함께 보여 줘요. 해외 팬도 같은 코스를 그대로 쓸 수 있어요.</p>
  </div>
  <ShowCardSheet v-model="sheet" :card="card" />
</template>
