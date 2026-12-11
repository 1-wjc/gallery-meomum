<template>
  <!-- 카메라: 방 입구에서 안쪽 벽을 바라본다 -->
  <TresPerspectiveCamera
    ref="cameraRef"
    :position="HOME_POSITION"
    :fov="BASE_FOV"
    :near="0.1"
    :far="50"
  />

  <!-- 조명 2개 (저사양 기준 2~3개, 그림자 없음) -->
  <!-- 반구광: 위는 흰빛, 아래는 바닥에서 반사된 따뜻한 빛 // => 면마다 밝기가 조금씩 달라 입체감이 생긴다 -->
  <TresHemisphereLight :args="['#ffffff', '#d6cfc4', 3.2]" />
  <!-- 방향광: 앞쪽 위에서 안쪽으로 // => 천장 조명처럼 바닥과 안쪽 벽이 조금 더 밝다 -->
  <TresDirectionalLight
    :position="[0, 6, 6]"
    :intensity="1"
  />

  <!-- 방: 바닥, 천장, 벽 3면 (입구 쪽은 열려 있다) -->
  <TresMesh
    :position="[0, 0, ROOM.depthCenter]"
    :rotation="[-Math.PI / 2, 0, 0]"
  >
    <TresPlaneGeometry :args="[ROOM.width, ROOM.depth]" />
    <TresMeshStandardMaterial color="#c9c1b6" />
  </TresMesh>
  <TresMesh
    :position="[0, ROOM.height, ROOM.depthCenter]"
    :rotation="[Math.PI / 2, 0, 0]"
  >
    <TresPlaneGeometry :args="[ROOM.width, ROOM.depth]" />
    <TresMeshStandardMaterial color="#f4f3f0" />
  </TresMesh>
  <TresMesh :position="[0, ROOM.height / 2, ROOM.backZ]">
    <TresPlaneGeometry :args="[ROOM.width, ROOM.height]" />
    <TresMeshStandardMaterial color="#efede9" />
  </TresMesh>
  <TresMesh
    :position="[-ROOM.width / 2, ROOM.height / 2, ROOM.depthCenter]"
    :rotation="[0, Math.PI / 2, 0]"
  >
    <TresPlaneGeometry :args="[ROOM.depth, ROOM.height]" />
    <TresMeshStandardMaterial color="#efede9" />
  </TresMesh>
  <TresMesh
    :position="[ROOM.width / 2, ROOM.height / 2, ROOM.depthCenter]"
    :rotation="[0, -Math.PI / 2, 0]"
  >
    <TresPlaneGeometry :args="[ROOM.depth, ROOM.height]" />
    <TresMeshStandardMaterial color="#efede9" />
  </TresMesh>

  <!-- 작품 액자 5점: 걸리는 순서(position)대로 정해 둔 벽 자리에 건다 -->
  <ArtworkFrame
    v-for="item in placedItems"
    :key="item.artwork.id"
    :artwork="item.artwork"
    :image-url="`${apiUrl}${item.artwork.image_url}`"
    :position="item.slot.position"
    :rotation="item.slot.rotation"
    @select="id => emit('select', id)"
    @loaded="saveFrameSize"
  />
</template>

<script setup>
import { computed, ref } from 'vue'
import { useLoop } from '@tresjs/core'
import { MathUtils, Vector3 } from 'three'
import ArtworkFrame from '@/components/gallery/ArtworkFrame.vue'

// 방 크기 (3D 단위 1 = 약 1m)
const ROOM = {
  width: 8,          // x: -4 ~ 4
  depth: 12,         // z: -5 ~ 7
  height: 3.5,
  backZ: -5,         // 안쪽 벽 위치
  depthCenter: 1,    // 바닥 가운데
}
const ART_HEIGHT = 1.6               // 작품 가운데 높이 (사람 눈높이)
const WALL_GAP = 0.03                // 작품을 벽에서 띄우는 거리 // => 벽과 겹쳐 깜빡이지 않게
const HOME_POSITION = [0, 1.6, 6.5]  // 처음 카메라 위치: 입구에서 양옆 벽 작품까지 다 보이게
const HOME_LOOK = [0, 1.6, ROOM.backZ]
const CAMERA_SPEED = 3               // 클수록 빨리 다가간다

// 시야각(세로, 도) // => 세로로 긴 화면에서는 넓혀서 양옆이 덜 잘리게 한다
const BASE_FOV = 50                  // 가로로 넓은 화면의 시야각
const MAX_FOV = 70                   // 이보다 넓히면 가장자리가 휘어 보인다
const MIN_HALF_HFOV = 36             // 가로 시야를 한쪽으로 최소 이만큼은 확보하려 한다

// 작품 앞에 설 거리 // => 화면 비율과 액자 크기로 계산해 액자 전체가 들어오게 한다
const FOCUS_FILL = 0.75              // 액자가 '가려지지 않은 화면' 가로·세로에서 차지할 최대 비율
const FOCUS_MIN = 1.5                // 너무 가까이 붙지 않게
const FOCUS_MAX = 7                  // 반대편 벽(방 폭 8m)을 넘지 않게
const DEFAULT_FRAME = { width: 2.16, height: 1.76 }   // 크기를 받기 전에 쓰는 최대 액자 크기

// 걸리는 순서(1~5)별 벽 자리 // => 왼쪽 벽 공감 2점 → 오른쪽 벽 전환 2점 → 안쪽 벽 평온 1점
// normal: 벽에서 방 안쪽을 향하는 방향. 카메라는 작품에서 이 방향으로 물러난 곳에 선다
const LEFT_X = -ROOM.width / 2 + WALL_GAP
const RIGHT_X = ROOM.width / 2 - WALL_GAP
const WALL_SLOTS = {
  1: { position: [LEFT_X, ART_HEIGHT, 0], rotation: [0, Math.PI / 2, 0], normal: [1, 0, 0] },
  2: { position: [LEFT_X, ART_HEIGHT, -3], rotation: [0, Math.PI / 2, 0], normal: [1, 0, 0] },
  3: { position: [RIGHT_X, ART_HEIGHT, 0], rotation: [0, -Math.PI / 2, 0], normal: [-1, 0, 0] },
  4: { position: [RIGHT_X, ART_HEIGHT, -3], rotation: [0, -Math.PI / 2, 0], normal: [-1, 0, 0] },
  5: { position: [0, ART_HEIGHT, ROOM.backZ + WALL_GAP], rotation: [0, 0, 0], normal: [0, 0, 1] },
}

const props = defineProps({
  items: Array,         // API 응답의 items [{ position, role, commentary, artwork }]
  focusedId: Number,    // 지금 보고 있는 작품 id. null 이면 전체 보기
  apiUrl: String,       // 이미지 앞에 붙일 백엔드 주소
  // 화면 위 패널·버튼이 가리는 비율 { right, bottom } (0~1) // => 작품을 가려지지 않은 쪽 가운데에 보인다
  coveredArea: {
    type: Object,
    default: () => ({ right: 0, bottom: 0 }),
  },
})
const emit = defineEmits(['select'])

// 작품마다 걸릴 벽 자리를 붙인다 (자리가 없는 순서는 건너뛴다)
const placedItems = computed(() => {
  return props.items
    .filter(item => WALL_SLOTS[item.position])
    .map(item => ({ ...item, slot: WALL_SLOTS[item.position] }))
})

const cameraRef = ref(null)

// 작품 id -> 테두리 포함 액자 크기 { width, height }. 액자가 이미지를 불러오면 채워진다
const frameSizes = new Map()

const saveFrameSize = function ({ id, width, height }) {
  frameSizes.set(id, { width, height })
}

// 카메라가 갈 곳, 바라볼 곳 // => 매 프레임 조금씩 다가가서 부드럽게 움직인다
const targetPosition = new Vector3(...HOME_POSITION)
const targetLook = new Vector3(...HOME_LOOK)
const currentLook = new Vector3(...HOME_LOOK)
// 매 프레임 새로 만들지 않고 다시 쓴다
const normal = new Vector3()             // 벽에서 방 안쪽 방향
const screenRight = new Vector3()        // 작품을 바라볼 때 화면 오른쪽 방향
const WORLD_UP = new Vector3(0, 1, 0)

// 화면 비율(aspect)에 맞는 세로 시야각 // => 세로로 긴 화면일수록 넓히되 MAX_FOV 까지만
const fovForAspect = function (aspect) {
  const needed = 2 * Math.atan(Math.tan(MathUtils.degToRad(MIN_HALF_HFOV)) / aspect)
  return MathUtils.clamp(MathUtils.radToDeg(needed), BASE_FOV, MAX_FOV)
}

// 지금 보는 작품에 맞춰 카메라가 갈 곳과 바라볼 곳을 정한다
const updateTarget = function (camera) {
  const item = placedItems.value.find(placed => placed.artwork.id === props.focusedId)
  if (!item) {
    targetPosition.set(...HOME_POSITION)
    targetLook.set(...HOME_LOOK)
    return
  }
  // 패널이 가리지 않은 부분의 비율
  const { right, bottom } = props.coveredArea
  const openWidth = 1 - right
  const openHeight = 1 - bottom

  // 액자가 '가려지지 않은 화면'의 FOCUS_FILL 안에 들어오는 거리: 세로 기준, 가로 기준 중 더 먼 쪽
  const frame = frameSizes.get(item.artwork.id) || DEFAULT_FRAME
  const tanHalf = Math.tan(MathUtils.degToRad(camera.fov / 2))
  const byHeight = frame.height / 2 / (tanHalf * FOCUS_FILL * openHeight)
  const byWidth = frame.width / 2 / (tanHalf * camera.aspect * FOCUS_FILL * openWidth)
  const distance = MathUtils.clamp(Math.max(byHeight, byWidth), FOCUS_MIN, FOCUS_MAX)

  // 그 거리에서 화면에 보이는 크기(3D 단위)
  const viewHeight = 2 * distance * tanHalf
  const viewWidth = viewHeight * camera.aspect

  // 카메라와 바라보는 점을 함께 오른쪽·아래로 옮긴다 (고개는 돌리지 않는다)
  // => 작품이 화면 왼쪽·위쪽, 즉 패널이 가리지 않은 곳의 가운데에 보인다
  normal.set(...item.slot.normal)
  screenRight.crossVectors(WORLD_UP, normal)   // 벽을 바라볼 때의 오른쪽 = 위 × 안쪽 (안쪽 벽이면 +x)
  targetLook.set(...item.slot.position)
  targetLook.addScaledVector(screenRight, viewWidth * right / 2)
  targetLook.y -= viewHeight * bottom / 2
  targetPosition.copy(targetLook).addScaledVector(normal, distance)
}

const { onBeforeRender } = useLoop()

onBeforeRender(({ delta }) => {
  const camera = cameraRef.value
  if (!camera) return

  // 창 크기가 바뀌면 시야각을 다시 맞춘다
  const fov = fovForAspect(camera.aspect)
  if (Math.abs(camera.fov - fov) > 0.01) {
    camera.fov = fov
    camera.updateProjectionMatrix()
  }

  // 매 프레임 목표를 다시 계산한다 // => 창 크기가 바뀌거나 액자 크기가 늦게 와도 바로 반영된다
  updateTarget(camera)

  // 프레임 간격(delta)을 반영해 기기 속도와 상관없이 같은 빠르기로 움직인다
  const t = 1 - Math.exp(-delta * CAMERA_SPEED)
  camera.position.lerp(targetPosition, t)
  currentLook.lerp(targetLook, t)
  camera.lookAt(currentLook)
})
</script>

<style scoped>
</style>
