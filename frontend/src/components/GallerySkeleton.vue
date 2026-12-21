<template>
  <div
    class="skeleton"
    role="status"
    aria-live="polite"
  >
    <!-- 전시실 모양: 입구에서 본 방 (3D 전시실 처음 화면과 같은 구도) -->
    <svg
      class="room"
      viewBox="0 0 320 200"
      aria-hidden="true"
    >
      <!-- 방 윤곽: 안쪽 벽 사각형과 네 모서리로 뻗는 선 -->
      <rect
        class="line"
        x="100"
        y="62"
        width="120"
        height="76"
      />
      <line
        v-for="edge in ROOM_EDGES"
        :key="edge.join()"
        class="line"
        :x1="edge[0]"
        :y1="edge[1]"
        :x2="edge[2]"
        :y2="edge[3]"
      />

      <!-- 액자 6점 자리: 걸리는 순서대로 차례로 깜빡인다 (왼쪽 2 → 안쪽 2 → 오른쪽 2) -->
      <polygon
        v-for="(points, index) in FRAME_SHAPES"
        :key="points"
        class="frame"
        :points="points"
        :style="{ animationDelay: `${index * 0.3}s` }"
      />
    </svg>

    <p class="message">
      {{ MESSAGES[messageIndex] }}
    </p>
  </div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'

// 방 모서리 선 [x1, y1, x2, y2]: 화면 네 귀퉁이에서 안쪽 벽(100,62 ~ 220,138) 모서리로
const ROOM_EDGES = [
  [0, 0, 100, 62],
  [320, 0, 220, 62],
  [0, 200, 100, 138],
  [320, 200, 220, 138],
]

// 액자 자리 (SVG polygon 꼭짓점): 옆 벽은 원근 때문에 사다리꼴, 안쪽 벽은 직사각형
const FRAME_SHAPES = [
  '22,62 62,74 62,122 22,134',        // 1 왼쪽 벽 앞
  '72,77 90,82 90,114 72,119',        // 2 왼쪽 벽 안
  '118,88 150,88 150,112 118,112',    // 3 안쪽 벽 왼쪽
  '170,88 202,88 202,112 170,112',    // 4 안쪽 벽 오른쪽
  '248,77 230,82 230,114 248,119',    // 5 오른쪽 벽 안
  '298,62 258,74 258,122 298,134',    // 6 오른쪽 벽 앞
]

// 진행 문구: 실제 생성 순서(마음 해석 → 검색 → 정렬 → 해설·제목)를 따른다
const MESSAGES = [
  '마음을 읽고 있어요',
  '어울리는 작품을 찾고 있어요',
  '작품을 걸 순서를 정하고 있어요',
  '작품 해설을 쓰고 있어요',
  '전시실 문을 열고 있어요',
]
const MESSAGE_MS = 4000   // 문구를 바꾸는 간격 // => 생성 목표 20초 동안 5개가 한 번씩 지나간다

const messageIndex = ref(0)
let timerId = null

onMounted(() => {
  timerId = setInterval(() => {
    // 마지막 문구에서 멈춘다 // => 처음으로 되돌아가면 진행이 거꾸로 가는 것처럼 보인다
    messageIndex.value = Math.min(messageIndex.value + 1, MESSAGES.length - 1)
  }, MESSAGE_MS)
})

onBeforeUnmount(() => {
  clearInterval(timerId)
})
</script>

<style scoped>
.skeleton {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 32px;
  width: 100%;
}

.room {
  width: min(100%, 480px);
  height: auto;
}

.line {
  fill: none;
  stroke: var(--color-line);
  stroke-width: 1.5;
}

.frame {
  fill: var(--color-line);
  animation: shimmer 1.6s ease-in-out infinite;
}

@keyframes shimmer {
  0%,
  100% {
    opacity: 0.4;
  }

  50% {
    opacity: 1;
  }
}

.message {
  margin: 0;
  color: var(--color-sub);
}

/* 움직임을 줄여 달라고 설정한 사용자에게는 깜빡이지 않는다 */
@media (prefers-reduced-motion: reduce) {
  .frame {
    animation: none;
    opacity: 0.7;
  }
}
</style>
