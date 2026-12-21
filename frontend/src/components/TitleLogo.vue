<template>
  <svg
    class="logo"
    :class="{ write }"
    viewBox="20 -985 4900 2100"
    role="img"
    aria-label="갤러리 머묾"
  >
    <defs>
      <!-- 붙어 있는 옆 획이 먼저 드러나지 않게 막는 경계 -->
      <clipPath
        v-for="stroke in CLIPPED"
        :id="`${maskId}-clip-${stroke.order}`"
        :key="stroke.order"
      >
        <path :d="stroke.clip" />
      </clipPath>

      <!-- 마스크의 흰 선이 붓이 지나간 자리 // => 선이 길어지는 만큼 글자가 드러난다 -->
      <mask
        v-for="(strokes, index) in BRUSH"
        :id="`${maskId}-${index}`"
        :key="index"
        maskUnits="userSpaceOnUse"
        x="-100"
        y="-900"
        width="1200"
        height="1400"
      >
        <path
          v-for="stroke in strokes"
          :key="stroke.order"
          class="brush"
          :d="stroke.d"
          :stroke-width="stroke.width"
          :style="{
            animationDelay: `${stroke.start * PACE}s`,
            animationDuration: `${stroke.time * PACE}s`,
            animationTimingFunction: brushSpeed(stroke.turns),
          }"
          :clip-path="stroke.clip ? `url(#${maskId}-clip-${stroke.order})` : null"
          pathLength="1"
        />
      </mask>
    </defs>

    <!-- translate(가로 세로): 세로가 클수록 아래로, scale: 글자 크기 -->
    <g transform="scale(0.8)">
      <path
        class="gallery"
        :d="GALLERY"
      />
    </g>
    <g transform="translate(3160 390) scale(1.75)">
      <path
        v-for="(shape, index) in MEOMUM"
        :key="index"
        :d="shape"
        :mask="`url(#${maskId}-${index})`"
      />
    </g>
  </svg>
</template>

<script setup>
import { useId } from 'vue'
import { GALLERY, MEOMUM } from './titleShapes'

// write: 붓으로 쓰는 움직임을 보일지. false 면 다 쓴 글자를 바로 보인다
defineProps({
  write: { type: Boolean, default: true },
})

const maskId = useId()

// 전체 빠르기: 1.2 면 20% 느리게, 0.8 이면 20% 빠르게
const PACE = 1

// '머묾'을 쓰는 순서대로 적은 붓길
// shape: 드러낼 글자 조각(MEOMUM 번호), width: 붓 굵기, time: 긋는 시간(초), rest: 긋기 전에 붓을 떼고 쉬는 시간(초),
// turns: 붓이 꺾이는 곳 (획 길이를 1로 볼 때의 위치). 꺾는 곳에서는 느려진다. 없으면 한 번에 긋는 획,
// clip: 이 획이 넘지 못하는 경계 (옆 획과 가까운 곳에만)
const STROKES = [
  // 머 (첫 획의 rest 1.4: '갤러리'가 거의 다 드러날 때까지 기다린다)
  { shape: 0, width: 130, time: 0.14, rest: 1.4, d: 'M62 -560C58 -500 72 -420 112 -340', clip: 'M0 -650H108V-500L135 -470V-300H0Z' },
  { shape: 0, width: 110, time: 0.42, rest: 0.1, turns: [0.42], d: 'M125 -498C165 -520 205 -525 245 -510C235 -440 210 -400 165 -360' },
  { shape: 1, width: 110, time: 0.11, rest: 0.12, d: 'M285 -465C330 -460 370 -480 425 -495', clip: 'M240 -506H423V-420H240Z' },
  { shape: 1, width: 150, time: 0.36, rest: 0.14, d: 'M462 -735C440 -640 455 -500 474 -350C490 -120 470 60 400 240C375 300 372 340 375 385' },
  // 묾
  { shape: 2, width: 120, time: 0.13, rest: 0.28, d: 'M695 -715C680 -660 680 -600 690 -540', clip: 'M600 -780H732V-697L742 -640L733 -590L722 -555V-490H600Z' },
  { shape: 2, width: 100, time: 0.5, rest: 0.08, turns: [0.25, 0.71], d: 'M745 -670C780 -685 810 -690 830 -685C825 -610 800 -580 750 -555C790 -555 820 -560 850 -563' },
  { shape: 3, width: 130, time: 0.2, rest: 0.12, d: 'M585 -405C660 -430 740 -490 940 -475' },
  { shape: 3, width: 90, time: 0.1, rest: 0.08, d: 'M785 -455C790 -400 780 -350 762 -330', clip: 'M700 -520H900V-300L757 -311L741 -345H700Z' },
  { shape: 3, width: 110, time: 0.9, rest: 0.1, turns: [0.18, 0.42, 0.51, 0.7], d: 'M600 -300C650 -320 700 -315 735 -305C730 -240 660 -200 650 -150C680 -145 700 -145 695 -120C670 -70 610 -50 600 -10C660 -10 720 -70 795 -115' },
  { shape: 4, width: 120, time: 0.13, rest: 0.12, d: 'M810 -330C815 -260 820 -190 838 -115', clip: 'M740 -400H853V-275L869 -240V-60H740Z' },
  { shape: 4, width: 110, time: 0.46, rest: 0.08, turns: [0.33, 0.7], d: 'M870 -270C910 -290 945 -285 945 -250C940 -210 900 -190 905 -150C940 -140 965 -150 980 -180' },
]

// 꺾이는 곳을 받아 획 안에서의 빠르기를 CSS linear() 로 돌려준다
// => 붓을 댈 때, 꺾을 때, 뗄 때는 느리고 그 사이는 빠르다
const brushSpeed = function (turns = []) {
  const STEPS = 32
  const slowSpots = [{ at: 0, slow: 0.7 }, ...turns.map(at => ({ at, slow: 0.8 })), { at: 1, slow: 0.55 }]
  const times = [0]
  for (let i = 0; i < STEPS; i++) {
    const position = (i + 0.5) / STEPS
    const slow = Math.max(...slowSpots.map(spot => spot.slow * Math.exp(-(((position - spot.at) / 0.08) ** 2))))
    times.push(times[i] + 1 / (1 - slow))   // 느린 곳일수록 시간이 오래 걸린다
  }
  const points = times.map((time, i) => `${(i / STEPS).toFixed(3)} ${(time / times[STEPS] * 100).toFixed(1)}%`)
  return `linear(${points.join(', ')})`
}

// 앞 획이 끝나고 쉰 다음에 시작한다 -> 획마다 시작 시각을 더해 가며, 글자 조각별로 묶는다
let clock = 0
const BRUSH = MEOMUM.map(() => [])
STROKES.forEach((stroke, order) => {
  const start = clock + stroke.rest
  clock = start + stroke.time
  BRUSH[stroke.shape].push({ ...stroke, order, start: Number(start.toFixed(2)) })
})
const CLIPPED = BRUSH.flat().filter(stroke => stroke.clip)
</script>

<style scoped>
.logo {
  display: block;
  width: 100%;
  height: auto;
  fill: currentColor;
}

.brush {
  fill: none;
  stroke: #fff;   /* 색이 아니라 마스크 값: 흰색 = 보인다 */
  stroke-linecap: round;
  stroke-linejoin: round;
}

/* backwards: 끝난 뒤에는 효과를 남기지 않는다 // => both 로 두면 글자 가장자리가 흐리게 남는다 */
.write .gallery {
  animation: appear 1.6s ease-in-out backwards;
}

/* 획마다 빠르기는 brushSpeed 가 정한다. 여기 cubic-bezier 는 linear() 를 모르는 오래된 브라우저용
   길이를 1로 맞춘 선(pathLength)을 뒤로 밀어 숨겼다가 제자리로 당긴다 */
.write .brush {
  stroke-dasharray: 1 2;
  animation: draw cubic-bezier(0.45, 0.05, 0.35, 1) backwards;
}

@keyframes appear {
  from { opacity: 0; }
}

@keyframes draw {
  from { stroke-dashoffset: 1.05; }
  to { stroke-dashoffset: 0; }
}

/* 기기에서 움직임 줄이기를 켰으면 다 쓴 글자를 바로 보인다 */
@media (prefers-reduced-motion: reduce) {
  .write .gallery,
  .write .brush {
    animation: none;
    stroke-dasharray: none;
  }
}
</style>
