<template>
  <div class="timer">
    <div
      class="bar"
      role="progressbar"
      :aria-valuenow="elapsed"
      aria-valuemin="0"
      :aria-valuemax="seconds"
      aria-label="머문 시간"
    >
      <div
        class="fill"
        :style="{ width: `${progress * 100}%` }"
      />
    </div>
    <p class="label">
      <template v-if="isDone">
        {{ minutes }}분 동안 머물렀어요
      </template>
      <template v-else>
        {{ remainingText }} 남음
      </template>
    </p>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

const TICK_MS = 250   // 화면을 다시 그리는 간격 // => 1초보다 짧게 해서 숫자가 늦게 바뀌는 느낌이 없게

const props = defineProps({
  seconds: {
    type: Number,
    default: 180,     // 3분 머물기
  },
})

const elapsed = ref(0)   // 지난 시간(초)
let startedAt = 0
let timerId = null

const isDone = computed(() => elapsed.value >= props.seconds)
const progress = computed(() => Math.min(elapsed.value / props.seconds, 1))
const minutes = computed(() => Math.round(props.seconds / 60))

// 남은 시간 '2:05' 형식
const remainingText = computed(() => {
  const left = Math.max(props.seconds - Math.floor(elapsed.value), 0)
  const mm = Math.floor(left / 60)
  const ss = String(left % 60).padStart(2, '0')
  return `${mm}:${ss}`
})

// 시작 시각과의 차이로 센다 // => setInterval 은 탭이 가려지면 느려지지만, 시각 차이는 정확하다
const tick = function () {
  elapsed.value = (Date.now() - startedAt) / 1000
  if (isDone.value) {
    clearInterval(timerId)
    timerId = null
  }
}

onMounted(() => {
  startedAt = Date.now()
  timerId = setInterval(tick, TICK_MS)
})

onBeforeUnmount(() => {
  // 다른 작품으로 옮기거나 화면을 떠나면 타이머를 멈춘다
  if (timerId) clearInterval(timerId)
})
</script>

<style scoped>
.timer {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.bar {
  height: 2px;
  background: var(--color-line);
  border-radius: 1px;
  overflow: hidden;
}

.fill {
  height: 100%;
  background: var(--color-text);
  transition: width 0.25s linear;
}

.label {
  margin: 0;
  font-size: 13px;
  color: var(--color-sub);
  font-variant-numeric: tabular-nums;   /* 숫자 폭을 같게 // => 초가 바뀔 때 글자가 흔들리지 않게 */
}
</style>
