<template>
  <!-- 리퀴드 글래스 판: 뒤의 그림이 비치고, 가장자리에서는 렌즈처럼 휘어 보인다 -->
  <component
    :is="as"
    ref="panel"
    class="glass"
    :class="{ lens: lensMap, plain }"
    :style="{ '--lens': `url(#${filterId})`, borderRadius: `${radius}px` }"
  >
    <!-- 굴절 필터: lensMap 의 색이 '어느 쪽 픽셀을 끌어올지'를 알려 준다 -->
    <svg
      v-if="lensMap"
      class="filter"
      aria-hidden="true"
    >
      <filter
        :id="filterId"
        filterUnits="userSpaceOnUse"
        color-interpolation-filters="sRGB"
        x="0"
        y="0"
        :width="size.width"
        :height="size.height"
      >
        <feImage
          :href="lensMap"
          x="0"
          y="0"
          :width="size.width"
          :height="size.height"
          preserveAspectRatio="none"
          result="map"
        />
        <feDisplacementMap
          in="SourceGraphic"
          in2="map"
          :scale="bend"
          xChannelSelector="R"
          yChannelSelector="G"
        />
      </filter>
    </svg>
    <slot />
  </component>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, useId } from 'vue'

const props = defineProps({
  as: { type: [String, Object], default: 'div' },   // 태그나 컴포넌트: 'button', RouterLink ... // => 버튼·링크도 유리로 만든다
  plain: Boolean,   // 뒤에 비칠 것이 없는 흰 화면 위인지 // => 유리의 두께를 그늘과 반사광으로 그려 준다
  radius: { type: Number, default: 32 },   // 모서리 둥글기 (px)
})

const EDGE = 26    // 휘어 보이는 가장자리 폭 (px)
const BEND = 90    // 휘는 세기 (px). 클수록 유리가 두꺼워 보인다
// 버튼처럼 낮은 판은 높이에 맞춰 줄인다 // => 그대로 두면 가운데까지 휘어 뒤가 뭉개진다
const EDGE_RATIO = 0.35
const BEND_RATIO = 0.8

const filterId = `lens-${useId()}`
const panel = ref(null)
const size = ref({ width: 0, height: 0 })
const lensMap = ref('')
const bend = computed(() => Math.min(BEND, size.value.height * BEND_RATIO))

// 배경에 SVG 필터를 걸 수 있는 브라우저는 크롬 계열뿐이다 // => 사파리·파이어폭스는 굴절 없이 흐림만 보인다
const canBend = /Chrome\//.test(navigator.userAgent)

// 판 크기를 받아 굴절 지도(이미지 주소)를 돌려준다
// 빨강 = 가로, 초록 = 세로로 얼마나 안쪽을 끌어올지. 128 이면 그대로
const makeLensMap = function (width, height, radius) {
  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  const ctx = canvas.getContext('2d')
  const image = ctx.createImageData(width, height)
  const r = Math.min(radius, width / 2, height / 2)
  const edge = Math.min(EDGE, height * EDGE_RATIO)

  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      // 1. 가장 가까운 모서리 원의 중심에서 본 방향과, 가장자리까지의 거리
      const px = x + 0.5 - width / 2
      const py = y + 0.5 - height / 2
      const qx = Math.abs(px) - (width / 2 - r)
      const qy = Math.abs(py) - (height / 2 - r)
      const corner = qx > 0 && qy > 0
      const length = corner ? Math.hypot(qx, qy) : Math.max(qx, qy)
      const depth = r - length
      let nx = 0
      let ny = 0
      if (corner) {
        nx = qx / length * Math.sign(px)
        ny = qy / length * Math.sign(py)
      } else if (qx > qy) {
        nx = Math.sign(px)
      } else {
        ny = Math.sign(py)
      }
      // 2. 볼록한 유리 단면: 가장자리로 갈수록 급하게 휜다
      const t = Math.min(1, Math.max(0, 1 - depth / edge))
      const pull = 1 - Math.sqrt(1 - t * t)
      const i = (y * width + x) * 4
      image.data[i] = 128 - nx * pull * 127
      image.data[i + 1] = 128 - ny * pull * 127
      image.data[i + 2] = 128
      image.data[i + 3] = 255
    }
  }
  ctx.putImageData(image, 0, 0)
  return canvas.toDataURL()
}

let observer = null

onMounted(() => {
  if (!canBend) return
  // 판 크기가 바뀌면(창 크기, 안내 문구) 지도도 다시 만든다
  const element = panel.value.$el || panel.value   // 컴포넌트(RouterLink)면 그 안의 실제 요소
  observer = new ResizeObserver(() => {
    const width = Math.round(element.offsetWidth)
    const height = Math.round(element.offsetHeight)
    if (!width || !height || (width === size.value.width && height === size.value.height)) return
    size.value = { width, height }
    lensMap.value = makeLensMap(width, height, props.radius)
  })
  observer.observe(element)
})

onBeforeUnmount(() => {
  if (observer) observer.disconnect()
})
</script>

<style scoped>
.glass {
  /* 비치는 풍경의 명암 차이를 줄인다 // => 투명해 보이면서도 진한 띠가 글자를 가리지 않는다
     contrast 가 작을수록 뒤가 고르고 글자가 잘 읽힌다. 줄이면 어두워지므로 brightness 로 되살린다 */
  --calm: contrast(0.35) brightness(1.48) saturate(1.8);
  position: relative;
  background: var(--glass-fill);
  -webkit-backdrop-filter: blur(8px) var(--calm);
  backdrop-filter: blur(8px) var(--calm);
  /* 유리 두께: 위 왼쪽은 빛을 받아 밝고, 아래 오른쪽에는 반사광이 돈다 */
  box-shadow:
    inset 1.5px 1.5px 1px -0.5px var(--glass-rim),
    inset -1.5px -1.5px 1px -0.5px var(--glass-rim),
    inset 0 0 18px 2px var(--glass-glow),
    0 18px 50px var(--glass-shadow);
}

.glass.lens {
  backdrop-filter: var(--lens) blur(4px) var(--calm);
}

/* 흰 화면 위: 위는 밝고 아래로 갈수록 푸른 그늘이 돌며, 안쪽 가장자리에 두께가 보인다 */
.glass.plain {
  background: linear-gradient(180deg, var(--glass-top), var(--glass-bottom));
  box-shadow:
    inset 0 0 0 1px var(--glass-edge),
    inset 0 2px 2px var(--glass-rim),
    inset 0 -3px 5px -1px var(--glass-rim),
    inset 0 -8px 14px -6px var(--glass-depth),
    inset 0 6px 12px -8px var(--glass-depth),
    0 10px 26px -6px var(--glass-shadow);
}

.filter {
  position: absolute;
  width: 0;
  height: 0;
}

/* 느린 기기(gallery/quality.js 가 재서 정한다)에서는 흐림 없이 반투명한 판으로 */
html.slow-device .glass {
  -webkit-backdrop-filter: none;
  backdrop-filter: none;
}

html.slow-device .glass:not(.plain) {
  background: var(--glass-solid);
}

/* 기기에서 투명도 줄이기를 켰으면 거의 불투명한 흰 판으로 */
@media (prefers-reduced-transparency: reduce) {
  .glass,
  .glass.lens {
    background: var(--color-surface);
    -webkit-backdrop-filter: none;
    backdrop-filter: none;
  }
}
</style>
