<template>
  <!-- 전시실 뼈대: 3D 전시실의 처음 화면과 똑같은 자리에 단색 면으로 그린다 -->
  <!-- 전시를 만드는 동안(입장 화면)과 3D 를 불러오는 동안(전시실) 이어서 보인다 -->
  <!-- 해가 지듯 서서히 어두워지고, 다 되면 방이 드러난 뒤 작품 조명이 하나씩 켜지며 그림이 채워진다 -->
  <div
    ref="root"
    class="skeleton"
    :class="{ revealing: isClearing, quick }"
    :style="beat"
    role="status"
    aria-live="polite"
  >
    <!-- 아직 켜지지 않은 작품 조명: 3D 벽의 밝은 자리를 가린다. 방 뼈대 뒤에 있어 방이 드러날 때 함께 보인다 -->
    <svg
      class="layer"
      :viewBox="viewBox"
      aria-hidden="true"
    >
      <polygon
        v-for="(slot, index) in slots"
        :key="slot.order"
        class="slot shade"
        :points="slot.shade"
        :fill="SKELETON.shade"
        :style="{ '--index': index }"
      />
    </svg>

    <svg
      class="layer room"
      :viewBox="viewBox"
      aria-hidden="true"
    >
      <polygon
        v-for="shape in roomShapes"
        :key="shape.name"
        class="tone fill"
        :points="shape.points"
        :style="tone(shape.fill)"
      />
      <polyline
        v-for="line in roomLines"
        :key="line.name"
        class="tone line"
        :points="line.points"
        :stroke-width="line.width"
        :style="tone(line.stroke)"
      />
    </svg>

    <!-- 액자 6점과 캡션 자리: 걸리는 순서대로 차례로 깜빡이고, 차례로 그림에 자리를 내준다 -->
    <svg
      class="layer"
      :viewBox="viewBox"
      aria-hidden="true"
    >
      <g
        v-for="(slot, index) in slots"
        :key="slot.order"
        class="slot"
        :style="{ '--index': index }"
      >
        <!-- 바탕은 그대로 두고 위에 덮은 색만 깜빡인다 // => 걷히는 동안 차례가 안 된 액자의 그림이 비치지 않는다 -->
        <g
          class="tone fill"
          :style="tone(SKELETON.frame)"
        >
          <polygon :points="slot.frame" />
          <polygon :points="slot.label" />
        </g>
        <g class="pulse">
          <g
            class="tone fill"
            :style="tone(SKELETON.frameDim)"
          >
            <polygon :points="slot.frame" />
            <polygon :points="slot.label" />
          </g>
        </g>
      </g>
    </svg>

    <p
      class="message"
      :style="tone(SKELETON.text)"
    >
      {{ message || MESSAGES[messageIndex] }}
    </p>
  </div>
</template>

<script>
// 어두워지기 시작한 시각. 입장 화면과 전시실의 뼈대가 함께 쓴다 // => 화면이 넘어가도 어두워지던 정도가 이어진다
let duskStartedAt = null
</script>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { ART_HEIGHT, fovForAspect, HOME_POSITION, RAIL, ROOM, WAINSCOT_HEIGHT, WALL_SLOTS } from '@/components/gallery/room'
import { SKELETON } from '@/look'

const props = defineProps({
  message: String,      // 정해진 문구. 없으면 전시 생성 단계 문구가 차례로 나온다
  frameSizes: {         // 걸리는 순서 -> 실제 액자 크기 { width, height }. 이미지를 받는 대로 채워진다
    type: Object,
    default: () => ({}),
  },
  dusk: Boolean,        // 밝은 색에서 시작해 어두워진다 (입장 화면) // => 전시실 주소로 바로 들어오면 처음부터 어둡다
  revealing: Boolean,   // 준비가 끝나 걷히는 중
  quick: Boolean,       // 한 번에 빨리 걷기 // => 작품 상세에서 보던 작품으로 돌아올 때
})
const emit = defineEmits(['revealed'])

const PULSE_MS = 1800        // 액자 자리가 한 번 깜빡이는 시간
const DUSK_MS = 6000         // 다 어두워지기까지 걸리는 시간 // => 전시를 만드는 데 10초쯤 걸리므로 그 안에 끝난다
const startedAt = performance.now()
if (props.dusk) duskStartedAt = startedAt
const duskPassed = duskStartedAt === null ? DUSK_MS : Math.min(startedAt - duskStartedAt, DUSK_MS)
const beat = {
  '--dusk': `${DUSK_MS}ms`,
  '--dusk-delay': `${-duskPassed}ms`,
  '--phase': `${-startedAt % PULSE_MS}ms`,
  '--pulse': `${PULSE_MS}ms`,
}   // 새로 그려져도 같은 박자에서 이어진다
const REVEAL_MS = 2900       // 걷히는 데 걸리는 시간 (아래 CSS 의 전환 시간 합)
const QUICK_MS = 400
const RESIZE_MS = 500        // 액자 자리가 실제 크기로 바뀌는 시간
const DEFAULT_SIZE = { width: 1.05, height: 1.3 }   // 어떤 작품이 걸릴지 모를 때의 액자 크기 (m)
const CORNICE_BOTTOM = ROOM.height - 0.42           // 천장 몰딩 아래 끝 (pipeline/blender/cornice.py)
const LABEL = { gap: 0.14, width: 0.26, height: 0.13, y: ART_HEIGHT - 0.3 }   // 캡션 판 자리 (ArtworkFrame.vue)
const SHADE = { width: 2.95, height: 2.95, y: 1.6 }   // 작품 조명 하나가 밝히는 벽의 크기와 가운데 높이 (m)

// ------------------------------------------------------------
// 원근: 3D 카메라와 같은 계산으로 방의 점 (x, y, z) 을 화면 픽셀로 옮긴다
// => 3D 와 정확히 겹쳐서, 뼈대가 걷힐 때 선과 액자가 제자리에 있다. 3D 라이브러리를 받기 전에도 그릴 수 있다
// ------------------------------------------------------------

const root = ref(null)
const tone = ([bright, dark]) => ({ '--bright': bright, '--dark': dark })
const screen = ref({ width: window.innerWidth, height: window.innerHeight })
const viewBox = computed(() => `0 0 ${screen.value.width} ${screen.value.height}`)

const NEAR_Z = HOME_POSITION[2] - 0.2   // 카메라 바로 앞 // => 카메라 뒤쪽 점은 화면에 옮길 수 없어 여기서 자른다

const project = function ([x, y, z]) {
  const { width, height } = screen.value
  const focal = height / 2 / Math.tan(fovForAspect(width / height) * Math.PI / 360)
  const distance = HOME_POSITION[2] - Math.min(z, NEAR_Z)
  const px = width / 2 + (x - HOME_POSITION[0]) / distance * focal
  const py = height / 2 - (y - HOME_POSITION[1]) / distance * focal
  return `${px.toFixed(1)},${py.toFixed(1)}`
}
const toPoints = points => points.map(project).join(' ')

const SIDE = ROOM.width / 2

// 벽 3면: 벽을 따라 잰 위치(along)와 높이를 방 좌표로 바꾼다
const WALLS = {
  left: { from: ROOM.frontZ, to: ROOM.backZ, at: (along, y) => [-SIDE, y, along] },
  back: { from: -SIDE, to: SIDE, at: (along, y) => [along, y, ROOM.backZ] },
  right: { from: ROOM.backZ, to: ROOM.frontZ, at: (along, y) => [SIDE, y, along] },
}

// 벽 위의 사각형 네 꼭짓점
const onWall = function (wall, from, to, bottom, top) {
  const { at } = WALLS[wall]
  return toPoints([at(from, bottom), at(to, bottom), at(to, top), at(from, top)])
}

const roomShapes = computed(() => {
  const { backZ, frontZ, height } = ROOM
  const shapes = [
    { name: 'ceiling', fill: SKELETON.ceiling, points: toPoints([[-SIDE, height, frontZ], [SIDE, height, frontZ], [SIDE, height, backZ], [-SIDE, height, backZ]]) },
    { name: 'floor', fill: SKELETON.floor, points: toPoints([[-SIDE, 0, frontZ], [SIDE, 0, frontZ], [SIDE, 0, backZ], [-SIDE, 0, backZ]]) },
  ]
  for (const [name, { from, to }] of Object.entries(WALLS)) {
    shapes.push({ name, fill: name === 'back' ? SKELETON.back : SKELETON.side, points: onWall(name, from, to, 0, height) })
    shapes.push({ name: `${name}-cornice`, fill: SKELETON.trim, points: onWall(name, from, to, CORNICE_BOTTOM, height) })
    shapes.push({ name: `${name}-wainscot`, fill: SKELETON.trim, points: onWall(name, from, to, 0, WAINSCOT_HEIGHT) })
  }
  return [...shapes, ...benchShapes()]
})

// 벤치: 앞다리 → 상판 앞면 → 윗면 (크기는 RoomShell.vue 의 BENCH 와 같다)
const benchShapes = function () {
  const [half, near, far, top, under] = [0.275, 2.2, -0.2, 0.46, 0.375]
  const legZ = 1.89
  const leg = [[0.24, 0], [0.24, 0.05], [0.1, 0.14], [0.09, 0.2], [0.1, 0.26], [0.23, 0.35], [0.23, under]]
  const legPoints = [...leg.map(([x, y]) => [x, y, legZ]), ...leg.reverse().map(([x, y]) => [-x, y, legZ])]
  return [
    { name: 'bench-leg', fill: SKELETON.benchDark, points: toPoints(legPoints) },
    { name: 'bench-front', fill: SKELETON.benchDark, points: toPoints([[-half, under, near], [half, under, near], [half, top, near], [-half, top, near]]) },
    { name: 'bench-top', fill: SKELETON.bench, points: toPoints([[-half, top, near], [half, top, near], [half, top, far], [-half, top, far]]) },
  ]
}

// 천장 레일
const roomLines = computed(() => {
  const y = ROOM.height - RAIL.size / 2
  const points = [[-RAIL.x, y, RAIL.frontZ], [-RAIL.x, y, RAIL.backZ], [RAIL.x, y, RAIL.backZ], [RAIL.x, y, RAIL.frontZ]]
  return [{ name: 'rail', stroke: SKELETON.bench, width: 4, points: toPoints(points) }]
})

// ------------------------------------------------------------
// 액자 자리: 기본 크기로 시작해, 이미지를 받으면 실제 크기로 부드럽게 바뀐다
// ------------------------------------------------------------

const sizes = ref(Object.fromEntries(Object.keys(WALL_SLOTS).map(order => [order, { ...DEFAULT_SIZE }])))
const resizing = new Map()   // 걸리는 순서 -> { from, to, start }
let frameId = null

const stepResize = function (now) {
  for (const [order, { from, to, start }] of resizing) {
    const t = Math.min(Math.max(now - start, 0) / RESIZE_MS, 1)
    const eased = 1 - (1 - t) ** 3
    sizes.value[order] = {
      width: from.width + (to.width - from.width) * eased,
      height: from.height + (to.height - from.height) * eased,
    }
    if (t === 1) resizing.delete(order)
  }
  frameId = resizing.size ? requestAnimationFrame(stepResize) : null
}

const known = new Set()
watch(() => props.frameSizes, actual => {
  for (const [order, size] of Object.entries(actual)) {
    if (known.has(order) || !sizes.value[order]) continue
    known.add(order)
    resizing.set(order, { from: sizes.value[order], to: size, start: performance.now() })
  }
  if (resizing.size && frameId === null) frameId = requestAnimationFrame(stepResize)
}, { deep: true, immediate: true })

const slots = computed(() => Object.entries(WALL_SLOTS).map(([order, { position, normal }]) => {
  const [x, y, z] = position
  const { width, height } = sizes.value[order]
  // 작품을 마주 보고 섰을 때의 오른쪽으로 along 만큼, 높이 up 인 점
  const point = (along, up) => [x + along * normal[2], up, z - along * normal[0]]
  const rect = (from, to, bottom, top) => toPoints([point(from, bottom), point(to, bottom), point(to, top), point(from, top)])
  const labelFrom = width / 2 + LABEL.gap
  // 조명이 비추는 벽: 벽 아래 판넬 위로 둥근 모양
  const shade = []
  for (let angle = 0; angle < Math.PI * 2; angle += Math.PI / 16) {
    shade.push(point(Math.cos(angle) * SHADE.width / 2, Math.max(SHADE.y + Math.sin(angle) * SHADE.height / 2, WAINSCOT_HEIGHT)))
  }
  return {
    order,
    shade: toPoints(shade),
    frame: rect(-width / 2, width / 2, y - height / 2, y + height / 2),
    label: rect(labelFrom, labelFrom + LABEL.width, LABEL.y - LABEL.height / 2, LABEL.y + LABEL.height / 2),
  }
}))

// ------------------------------------------------------------
// 진행 문구: 실제 생성 순서(마음 해석 → 검색 → 정렬 → 해설·제목)를 따른다
// ------------------------------------------------------------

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
let revealId = null
let observer = null

// 준비가 끝나면 걷는다. 아직 어두워지는 중이면 다 어두워질 때까지 기다린다 // => 밝은 화면에서 어두운 방으로 뚝 넘어가지 않게
const isClearing = ref(false)
watch(() => props.revealing, revealing => {
  if (!revealing) return
  const rest = Math.max(0, DUSK_MS - duskPassed - (performance.now() - startedAt))
  revealId = setTimeout(() => {
    isClearing.value = true
    duskStartedAt = null   // 다음에 전시실로 바로 들어오면 처음부터 어둡게
    revealId = setTimeout(() => emit('revealed'), props.quick ? QUICK_MS : REVEAL_MS)
  }, rest)
}, { immediate: true })

onMounted(() => {
  timerId = setInterval(() => {
    // 마지막 문구에서 멈춘다 // => 처음으로 되돌아가면 진행이 거꾸로 가는 것처럼 보인다
    messageIndex.value = Math.min(messageIndex.value + 1, MESSAGES.length - 1)
  }, MESSAGE_MS)
  observer = new ResizeObserver(([entry]) => {
    const { width, height } = entry.contentRect
    if (width && height) screen.value = { width, height }
  })
  observer.observe(root.value)
})

onBeforeUnmount(() => {
  clearInterval(timerId)
  clearTimeout(revealId)
  cancelAnimationFrame(frameId)
  observer.disconnect()
})
</script>

<style scoped>
.skeleton {
  position: fixed;
  inset: 0;
  overflow: hidden;
  font-family: var(--font-family-entrance);
}

.layer {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
}

/* 해 지기: 면마다 밝은 색 → 어두운 색. 시작 시각을 음수 지연으로 넣어, 화면이 바뀌어도 이어진다 */
.tone {
  animation: dusk var(--dusk) ease-in-out var(--dusk-delay) both;
}

.fill {
  fill: currentColor;
}

.line {
  fill: none;
  stroke: currentColor;
}

@keyframes dusk {
  from {
    color: var(--bright);
  }

  to {
    color: var(--dark);
  }
}

/* 글자는 바탕이 중간보다 조금 어두워졌을 때 한 번에 바꾼다 => 서서히 바꾸면 바탕과 같은 밝기가 되어 안 보이는 때가 생긴다 */
@keyframes dusk-text {
  0%,
  54% {
    color: var(--bright);
  }

  56%,
  100% {
    color: var(--dark);
  }
}

/* --phase: 입장 화면에서 전시실로 넘어와 새로 그려져도 깜빡임이 끊기지 않게 같은 박자에 맞춘다 */
.pulse {
  animation: pulse var(--pulse) ease-in-out infinite;
  animation-delay: calc(var(--phase) + var(--index) * 0.2s);
}

@keyframes pulse {
  0%,
  100% {
    opacity: 0;
  }

  50% {
    opacity: 1;
  }
}

.message {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 40px;
  margin: 0;
  text-align: center;
  animation: dusk-text var(--dusk) linear var(--dusk-delay) both;
}

/* 켜지기 전 벽은 가장자리를 흐려 둘레 벽과 이어지게 한다 */
.shade {
  filter: blur(1.6vmin);
}

/* 걷히기: 방이 먼저 드러나고, 이어서 1번부터 차례로 조명이 켜지며 액자가 채워진다 */
.revealing {
  pointer-events: none;
}

.revealing .room {
  opacity: 0;
  transition: opacity 1s ease;
}

.revealing .message {
  opacity: 0;
  transition: opacity 0.3s ease;
}

.revealing .slot {
  opacity: 0;
  transition: opacity 0.6s ease calc(0.95s + var(--index) * 0.26s);
}

.revealing .pulse {
  animation-play-state: paused;
}

.quick .room,
.quick .message,
.quick .slot {
  transition: opacity 0.35s ease;
}

/* 움직임을 줄여 달라고 설정한 사용자에게는 깜빡이지 않는다 */
@media (prefers-reduced-motion: reduce) {
  .pulse {
    animation: none;
    opacity: 0;
  }
}
</style>
