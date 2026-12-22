<template>
  <!-- 숫자를 모르면 아무것도 보이지 않는다 // => 없어도 감상에 지장이 없는 정보라 에러를 알리지 않는다 -->
  <!-- quiet: 숫자는 숨기고 신호만 보낸다 // => 작품만 보는 동안에도 '지금 이 작품 앞'에 함께 센다 -->
  <span
    v-if="viewers !== null && !quiet"
    class="viewers"
    aria-live="off"
  >
    지금 이 작품 앞 {{ viewers }}명
  </span>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useVisitStore } from '@/stores/visits'

const BEAT_MS = 5000   // 신호를 보내고 인원을 다시 묻는 간격 (API 명세 ③④)

const props = defineProps({
  exhibitionId: Number,
  artworkId: Number,
  quiet: Boolean,
})

const store = useVisitStore()
const viewers = ref(null)   // 지금 이 작품 앞에 있는 사람 수. 모르면 null
let timerId = null
let isActive = false        // 화면에 있는 동안만 true // => 떠난 뒤 늦게 온 응답이 다음 신호를 예약하지 않게

// 신호를 보내고, 인원을 묻고, 5초 뒤 다시 한다
// => setInterval 대신 응답이 온 뒤 예약한다. 서버가 느려도 요청이 쌓이지 않는다
const beat = function () {
  // 다른 탭을 보고 있으면 작품 앞에 있는 것이 아니다 // => 신호를 쉬면 30초 뒤 인원에서 빠진다
  if (document.hidden) {
    timerId = setTimeout(beat, BEAT_MS)
    return
  }
  // 신호를 먼저 보내야 인원에 내가 들어간다
  store.sendHeartbeat(props.exhibitionId, props.artworkId)
    .then(() => store.getViewers(props.artworkId))
    .then(count => {
      viewers.value = count
      return true
    })
    .catch(err => {
      viewers.value = null
      // 404(없는 전시·작품)는 다시 물어도 같으니 멈춘다. 그 밖의 실패는 다음 차례에 다시 해 본다
      return !(err.response && err.response.status === 404)
    })
    .then(shouldContinue => {
      if (isActive && shouldContinue) timerId = setTimeout(beat, BEAT_MS)
    })
}

onMounted(() => {
  isActive = true
  beat()
})

onBeforeUnmount(() => {
  // 다른 작품으로 옮기거나 화면을 떠나면 신호를 멈춘다
  isActive = false
  clearTimeout(timerId)
})
</script>

<style scoped>
.viewers {
  font-variant-numeric: tabular-nums;
}
</style>
