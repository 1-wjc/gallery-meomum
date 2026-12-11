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
  <TresAmbientLight :intensity="1.4" />
  <TresDirectionalLight
    :position="[2, 5, 4]"
    :intensity="1.6"
  />

  <!-- 방: 바닥, 천장, 벽 3면 -->
  <TresMesh
    :position="[0, 0, ROOM.depthCenter]"
    :rotation="[-Math.PI / 2, 0, 0]"
  >
    <TresPlaneGeometry :args="[ROOM.width, ROOM.depth]" />
    <TresMeshStandardMaterial color="#d9d4cc" />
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
    <TresMeshStandardMaterial color="#f4f3f0" />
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

  <!-- 작품 액자들 -->
  <ArtworkFrame
    v-for="artwork in artworks"
    :key="artwork.id"
    :artwork="artwork"
    @select="id => emit('select', id)"
  />
</template>

<script setup>
import { ref, watch } from 'vue'
import { useLoop } from '@tresjs/core'
import { Vector3 } from 'three'
import ArtworkFrame from '@/components/gallery/ArtworkFrame.vue'

// 방 크기 (3D 단위 1 = 약 1m)
const ROOM = {
  width: 8,
  depth: 10,
  height: 3.5,
  backZ: -4,         // 안쪽 벽 위치
  depthCenter: 1,    // 바닥 가운데 (-4 ~ 6)
}
const HOME_POSITION = [0, 1.6, 5]   // 처음 카메라 위치 (사람 눈높이 1.6m)
const HOME_LOOK = [0, 1.6, ROOM.backZ]
const FOCUS_DISTANCE = 2.2           // 작품 앞에 설 때 작품과의 거리
const CAMERA_SPEED = 3               // 클수록 빨리 다가간다

const props = defineProps({
  artworks: Array,      // [{ id, title, imageUrl, position }]
  focusedId: Number,    // 지금 보고 있는 작품 id. null 이면 전체 보기
})
const emit = defineEmits(['select'])

const cameraRef = ref(null)

// 카메라가 갈 곳, 바라볼 곳 // => 매 프레임 조금씩 다가가서 부드럽게 움직인다
const targetPosition = new Vector3(...HOME_POSITION)
const targetLook = new Vector3(...HOME_LOOK)
const currentLook = new Vector3(...HOME_LOOK)

watch(() => props.focusedId, id => {
  const artwork = props.artworks.find(item => item.id === id)
  if (!artwork) {
    targetPosition.set(...HOME_POSITION)
    targetLook.set(...HOME_LOOK)
    return
  }
  const [x, y, z] = artwork.position
  targetPosition.set(x, y, z + FOCUS_DISTANCE)   // 작품 정면, 같은 높이
  targetLook.set(x, y, z)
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
