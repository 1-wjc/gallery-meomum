<template>
  <!-- 카메라: 방 입구에서 안쪽 벽을 바라본다 -->
  <TresPerspectiveCamera
    ref="cameraRef"
    :position="HOME_POSITION"
    :fov="50"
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
  />
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useLoop } from '@tresjs/core'
import { Vector3 } from 'three'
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
const FOCUS_DISTANCE = 2.2           // 작품 앞에 설 때 작품과의 거리
const CAMERA_SPEED = 3               // 클수록 빨리 다가간다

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
})
const emit = defineEmits(['select'])

// 작품마다 걸릴 벽 자리를 붙인다 (자리가 없는 순서는 건너뛴다)
const placedItems = computed(() => {
  return props.items
    .filter(item => WALL_SLOTS[item.position])
    .map(item => ({ ...item, slot: WALL_SLOTS[item.position] }))
})

const cameraRef = ref(null)

// 카메라가 갈 곳, 바라볼 곳 // => 매 프레임 조금씩 다가가서 부드럽게 움직인다
const targetPosition = new Vector3(...HOME_POSITION)
const targetLook = new Vector3(...HOME_LOOK)
const currentLook = new Vector3(...HOME_LOOK)

watch(() => props.focusedId, id => {
  const item = placedItems.value.find(placed => placed.artwork.id === id)
  if (!item) {
    targetPosition.set(...HOME_POSITION)
    targetLook.set(...HOME_LOOK)
    return
  }
  // 작품 위치에서 방 안쪽 방향(normal)으로 FOCUS_DISTANCE 만큼 물러난 곳에 선다
  const artworkPosition = new Vector3(...item.slot.position)
  const normal = new Vector3(...item.slot.normal)
  targetPosition.copy(artworkPosition).addScaledVector(normal, FOCUS_DISTANCE)
  targetLook.copy(artworkPosition)
})

const { onBeforeRender } = useLoop()

onBeforeRender(({ delta }) => {
  const camera = cameraRef.value
  if (!camera) return
  // 프레임 간격(delta)을 반영해 기기 속도와 상관없이 같은 빠르기로 움직인다
  const t = 1 - Math.exp(-delta * CAMERA_SPEED)
  camera.position.lerp(targetPosition, t)
  currentLook.lerp(targetLook, t)
  camera.lookAt(currentLook)
})
</script>

<style scoped>
</style>
