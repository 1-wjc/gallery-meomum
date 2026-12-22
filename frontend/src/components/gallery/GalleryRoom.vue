<template>
  <!-- 카메라: 방 입구에서 안쪽 벽을 바라본다 -->
  <TresPerspectiveCamera
    ref="cameraRef"
    :position="HOME_POSITION"
    :fov="BASE_FOV"
    :near="0.1"
    :far="50"
  />

  <!-- 방의 빛과 그림자는 블렌더로 미리 계산해 두었다 (pipeline/blender/gallery_light.py) // => 켜는 조명이 없어 저사양 기기에서도 가볍다 -->
  <!-- 회색 모드이거나 구운 빛을 못 불러왔을 때만 조명 2개(반구광 + 방향광)를 켠다 -->
  <template v-if="lightMaps === null">
    <TresHemisphereLight :args="[LIGHTING.hemisphere.sky, LIGHTING.hemisphere.ground, LIGHTING.hemisphere.intensity]" />
    <TresDirectionalLight
      :position="LIGHTING.directional.position"
      :intensity="LIGHTING.directional.intensity"
    />
  </template>

  <!-- 방 껍데기: 바닥·벽·천장, 걸레받이, 천장 레일 조명, 벤치. 빛을 다 받은 뒤에 그린다 -->
  <RoomShell
    v-if="lightMaps !== undefined"
    :light-maps="lightMaps"
    @ready="emit('ready')"
  />

  <!-- 작품 액자 6점: 걸리는 순서(position)대로 정해 둔 벽 자리에 건다 -->
  <ArtworkFrame
    v-for="item in placedItems"
    :key="item.artwork.id"
    :artwork="item.artwork"
    :focused="hideFocusedCaption && item.artwork.id === focusedId"
    :label-blank="!revealedIds.includes(item.artwork.id)"
    :sharp="zoomed && item.artwork.id === focusedId"
    :image-url="`${apiUrl}${item.artwork.image_url}`"
    :frame-name="frameNames.get(item.artwork.id)"
    :position="item.slot.position"
    :rotation="item.slot.rotation"
    @select="id => emit('select', id)"
    @loaded="size => saveFrameSize(item, size)"
  />
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, provide, ref, shallowRef, watch } from 'vue'
import { useLoop, useTres } from '@tresjs/core'
import { MathUtils, Mesh, MeshBasicMaterial, PlaneGeometry, PMREMGenerator, Scene, Vector2, Vector3 } from 'three'
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js'
import ArtworkFrame from '@/components/gallery/ArtworkFrame.vue'
import { assignFrames } from '@/components/gallery/frames'
import { fullRatio, makeSpeedWatch, movingScale } from '@/components/gallery/quality'
import RoomShell from '@/components/gallery/RoomShell.vue'
import { ART_HEIGHT, BASE_FOV, fovForAspect, HOME_POSITION, ROOM, WALL_SLOTS } from '@/components/gallery/room'
import { loadLightMaps } from '@/components/gallery/textures'
import { LIGHTING, PALETTE } from '@/look'

const HOME_LOOK = [0, ART_HEIGHT, ROOM.backZ]
const CAMERA_SPEED = 3               // 클수록 빨리 다가간다

// 작품 앞에 설 거리 // => 화면 비율과 액자 크기로 계산해 액자 전체가 들어오게 한다
// 작품을 얼마나 크게 볼지는 GalleryView 가 정한다 (props.focusView) // => 해설을 볼 때, 작품만 볼 때, 크게 볼 때가 다르다
const FOCUS_MAX = 7                  // 반대편 벽(방 폭 8m)을 넘지 않게
const DEFAULT_FRAME = { width: 2.2, height: 1.5 }   // 크기를 받기 전에 쓰는 최대 액자 크기 (ArtworkFrame 의 MAX_WIDTH·MAX_HEIGHT)

const props = defineProps({
  items: Array,         // API 응답의 items [{ position, role, commentary, artwork }]
  exhibitionId: Number, // 전시마다 액자 구성을 다르게 고르는 데 쓴다
  focusedId: Number,    // 지금 보고 있는 작품 id. null 이면 전체 보기
  apiUrl: String,       // 이미지 앞에 붙일 백엔드 주소
  gray: Boolean,        // 회색 모드 (?look=gray) // => 방·액자를 회색 무광으로, 환경맵·구운 빛을 끈다
  // 화면 위 패널·버튼이 차지하는 비율 { right, bottom } (0~1)
  // => right: 작품은 화면 가운데에 두고 양옆을 이만큼 비운다 (오른쪽 해설 패널 자리). bottom: 가려지지 않은 위쪽 가운데에 보인다
  coveredArea: {
    type: Object,
    default: () => ({ right: 0, bottom: 0 }),
  },
  // fill: 액자가 '가려지지 않은 화면'에서 차지할 최대 비율, min: 벽에서 가장 가까운 거리(m)
  focusView: {
    type: Object,
    default: () => ({ fill: 0.75, min: 1.5 }),
  },
  revealedIds: {      // 처음 1분을 다 본 작품 id 목록 // => 이 작품들만 캡션 판에 글자가 보인다
    type: Array,
    default: () => [],
  },
  hideFocusedCaption: Boolean,   // 보고 있는 작품의 캡션 판을 숨길지 // => 아래 시트에 가려 유리 뒤로 겹쳐 보인다
  zoomed: Boolean,   // 작품에 더 다가간 중 (v-model) // => 휠·두 손가락으로 다가가면 true, 원래 크기로 돌아오면 false 를 올려 보낸다
})
// ready: 방이 다 준비됨, loaded: 액자 1점이 준비됨, focus-edge: 보는 작품 오른쪽 끝의 화면 위치(px) // => 해설 패널을 바로 옆에 둔다
const emit = defineEmits(['select', 'ready', 'loaded', 'update:zoomed', 'focus-edge'])

// 방 껍데기·액자가 회색 모드인지 알 수 있게 아래로 내려준다 // => 중간 컴포넌트마다 prop 으로 넘기지 않아도 된다
provide('grayLook', props.gray)

// ------------------------------------------------------------
// 빛: 구운 빛 이미지 + 환경맵 2장 (방에 비치는 것, 액자를 밝히는 것)
// ------------------------------------------------------------

const { renderer, scene, invalidate } = useTres()
// three.js 에 들어 있는 '하얀 방' 장면을 한 번만 구워 텍스처로 만든다 // => 사진 파일(HDR)을 받지 않아도 된다
const pmrem = new PMREMGenerator(renderer)
const roomEnvironment = new RoomEnvironment()
const envMap = pmrem.fromScene(roomEnvironment, 0.04).texture
provide('frameEnvironment', envMap)   // 액자는 늘 이 빛을 받는다 // => 조각과 금박의 굴곡이 살아난다

// 구운 빛. undefined: 불러오는 중, null: 회색 모드·실패
const lightMaps = shallowRef(undefined)
let roomEnvMap = null   // 바닥·벤치에 비칠 방

// 구운 빛을 입힌 단순한 상자 방을 가운데에서 찍어 환경맵으로 만든다 // => 어두운 방인데 바닥에 하얀 방이 비치지 않게
const makeRoomEnvironment = function (maps) {
  const room = new Scene()
  const { width, depth, height, backZ, depthCenter } = ROOM
  const faces = [
    ['floor', [width, depth], [0, 0, depthCenter], [-Math.PI / 2, 0, 0], PALETTE.wood],
    ['ceiling', [width, depth], [0, height, depthCenter], [Math.PI / 2, 0, 0], PALETTE.ceiling],
    ['back', [width, height], [0, height / 2, backZ], [0, 0, 0], PALETTE.wall],
    ['left', [depth, height], [-width / 2, height / 2, depthCenter], [0, Math.PI / 2, 0], PALETTE.wall],
    ['right', [depth, height], [width / 2, height / 2, depthCenter], [0, -Math.PI / 2, 0], PALETTE.wall],
  ]
  for (const [name, size, position, rotation, color] of faces) {
    const face = new Mesh(new PlaneGeometry(...size), new MeshBasicMaterial({ map: maps[name], color }))
    face.position.set(...position)
    face.rotation.set(...rotation)
    room.add(face)
  }
  const texture = pmrem.fromScene(room, 0, 0.1, 50, { position: new Vector3(0, 0.5, 0) }).texture
  for (const face of room.children) {
    face.geometry.dispose()
    face.material.dispose()
  }
  return texture
}

const lightLoading = props.gray ? Promise.resolve(null) : loadLightMaps(renderer)
let left = false   // 다 불러오기 전에 화면을 떠났는지
lightLoading.then(maps => {
  if (left) {
    if (maps) Object.values(maps).forEach(texture => texture.dispose())
    return
  }
  if (maps) {
    roomEnvMap = makeRoomEnvironment(maps)
    scene.value.environment = roomEnvMap
    scene.value.environmentIntensity = LIGHTING.reflection
  } else if (!props.gray) {
    scene.value.environment = envMap   // 회색 모드는 반사 없이
    scene.value.environmentIntensity = LIGHTING.environment
  }
  lightMaps.value = maps
  invalidate()
})

onBeforeUnmount(() => {
  // 화면을 떠날 때 그래픽 메모리를 돌려준다
  left = true
  scene.value.environment = null
  envMap.dispose()
  if (roomEnvMap) roomEnvMap.dispose()
  if (lightMaps.value) Object.values(lightMaps.value).forEach(texture => texture.dispose())
  roomEnvironment.dispose()
  pmrem.dispose()
})

// 작품마다 걸릴 벽 자리를 붙인다 (자리가 없는 순서는 건너뛴다)
const placedItems = computed(() => {
  return props.items
    .filter(item => WALL_SLOTS[item.position])
    .map(item => ({ ...item, slot: WALL_SLOTS[item.position] }))
})

// 작품마다 걸 액자 (한 전시 안에서 겹치지 않는다)
const frameNames = computed(() => assignFrames(placedItems.value, props.exhibitionId))

const cameraRef = ref(null)

// 작품 id -> 테두리 포함 액자 크기 { width, height }. 액자가 이미지를 불러오면 채워진다
const frameSizes = new Map()

// size 가 null 이면 이미지를 받지 못한 작품이다
const saveFrameSize = function (item, size) {
  if (size) frameSizes.set(item.artwork.id, size)
  emit('loaded', { position: item.position, size })
}

// 카메라가 갈 곳, 바라볼 곳 // => 매 프레임 조금씩 다가가서 부드럽게 움직인다
const targetPosition = new Vector3(...HOME_POSITION)
const targetLook = new Vector3(...HOME_LOOK)
const currentLook = new Vector3(...HOME_LOOK)
// 화면을 오른쪽·아래로 미는 비율 (화면 크기 기준) // => 작품이 패널이 가리지 않은 왼쪽·위쪽에 보인다
const targetShift = new Vector2()
const currentShift = new Vector2()
const normal = new Vector3()             // 벽에서 방 안쪽 방향 // => 매 프레임 새로 만들지 않고 다시 쓴다
const across = new Vector3()             // 벽을 따라 오른쪽 방향 (작품을 바라볼 때)
const UP = new Vector3(0, 1, 0)

// ------------------------------------------------------------
// 크게 보기에서 더 다가가기 // => 휠·두 손가락으로 최대 3배, 끌어서 그림 위를 옮겨 본다
// ------------------------------------------------------------

const ZOOM_MAX = 3           // 서버 이미지가 1024~2048px 라 이보다 키우면 흐려진다
const ZOOM_MIN_DISTANCE = 0.15   // 그림에 이만큼(m)보다 가까이 가지 않는다
const WHEEL_SPEED = 0.0015   // 휠 한 칸(약 100)에 약 15%
const DRAG_SPEED = 14        // 끌거나 확대하는 동안의 카메라 빠르기 // => 손가락을 바로 따라오게 (평소 CAMERA_SPEED 는 천천히 다가간다)

const zoom = { scale: 1, pan: new Vector2() }   // pan: 작품 가운데에서 벽을 따라 옮긴 거리(m) (오른쪽, 위)
const pointers = new Map()   // 화면을 누르고 있는 손가락·마우스 { id: { x, y } }
let pinchStart = null        // 두 손가락을 댄 순간 { gap, scale }
let focusDistance = 1        // 지금 작품까지의 거리 // => 끈 거리(px)를 벽 위 거리(m)로 바꾼다
let lastInputAt = 0          // 마지막으로 끌거나 확대한 시각

const DOUBLE_SCALE = 1.6   // 더블클릭으로 다가갈 배율

const resetZoom = function () {
  zoom.scale = 1
  zoom.pan.set(0, 0)
  pointers.clear()
  pinchStart = null
}

// 작품을 옮기면 처음 크기로
watch(() => props.focusedId, resetZoom)

// 밖에서 확대를 끄면(작게 보기·Esc) 처음 크기로, 켜면(더블클릭) 한 번에 다가간다
watch(() => props.zoomed, zoomed => {
  if (!zoomed) resetZoom()
  else if (zoom.scale === 1) setZoom(DOUBLE_SCALE)
  invalidate()
})

const setZoom = function (scale) {
  zoom.scale = MathUtils.clamp(scale, 1, ZOOM_MAX)
  lastInputAt = performance.now()
  // 다가갔는지를 화면에 알린다 // => 다가가면 버튼을 치우고, 원래 크기로 돌아오면 다시 보인다
  const zoomed = zoom.scale > 1
  if (zoomed !== props.zoomed) emit('update:zoomed', zoomed)
}

const pointerGap = function () {
  const [a, b] = [...pointers.values()]
  return Math.hypot(a.x - b.x, a.y - b.y)
}

// 작품 앞에서만 휠·두 손가락으로 다가간다 (전체 보기에서는 아무 일도 하지 않는다)
const handleWheel = function (event) {
  if (props.focusedId === null || props.focusedId === undefined) return
  event.preventDefault()   // 페이지 확대·스크롤 대신 작품을 확대한다
  setZoom(zoom.scale * Math.exp(-event.deltaY * WHEEL_SPEED))
}

const handlePointerDown = function (event) {
  if (props.focusedId === null || props.focusedId === undefined) return
  pointers.set(event.pointerId, { x: event.clientX, y: event.clientY })
  if (pointers.size === 2) pinchStart = { gap: pointerGap(), scale: zoom.scale }
}

const handlePointerMove = function (event) {
  const before = pointers.get(event.pointerId)
  if (!before) return
  const now = { x: event.clientX, y: event.clientY }
  pointers.set(event.pointerId, now)
  if (pointers.size === 2 && pinchStart) {
    setZoom(pinchStart.scale * pointerGap() / pinchStart.gap)
  } else if (pointers.size === 1 && zoom.scale > 1) {
    // 그림을 손으로 미는 것처럼: 오른쪽으로 끌면 그림이 오른쪽으로 -> 보는 곳은 왼쪽으로
    const camera = cameraRef.value
    const metersPerPixel = 2 * Math.tan(MathUtils.degToRad(camera.fov / 2)) * focusDistance / renderer.domElement.clientHeight
    zoom.pan.x -= (now.x - before.x) * metersPerPixel
    zoom.pan.y += (now.y - before.y) * metersPerPixel
    lastInputAt = performance.now()
  }
}

const handlePointerUp = function (event) {
  pointers.delete(event.pointerId)
  if (pointers.size < 2) pinchStart = null
}

onMounted(() => {
  const canvas = renderer.domElement
  canvas.style.touchAction = 'none'   // 두 손가락·끌기를 브라우저 확대·스크롤이 가져가지 않게
  canvas.addEventListener('wheel', handleWheel, { passive: false })
  canvas.addEventListener('pointerdown', handlePointerDown)
  window.addEventListener('pointermove', handlePointerMove)
  window.addEventListener('pointerup', handlePointerUp)
  window.addEventListener('pointercancel', handlePointerUp)
})

onBeforeUnmount(() => {
  const canvas = renderer.domElement
  canvas.removeEventListener('wheel', handleWheel)
  canvas.removeEventListener('pointerdown', handlePointerDown)
  window.removeEventListener('pointermove', handlePointerMove)
  window.removeEventListener('pointerup', handlePointerUp)
  window.removeEventListener('pointercancel', handlePointerUp)
})

// 지금 보는 작품에 맞춰 카메라가 갈 곳과 바라볼 곳을 정한다
// 양옆을 비우고도 화면 폭의 이만큼이 남아야 작품을 가운데에 둔다 // => 1920px 에서 0.35, 1440px 이하는 왼쪽으로 옮긴다
const CENTER_MIN_OPEN = 0.3
const LEFT_MARGIN = 0.04   // 작품을 왼쪽으로 옮길 때 화면 왼쪽 끝과 띄울 거리 (화면 폭 대비, 1280px 에서 약 50px)

const updateTarget = function (camera) {
  const item = placedItems.value.find(placed => placed.artwork.id === props.focusedId)
  if (!item) {
    targetPosition.set(...HOME_POSITION)
    targetLook.set(...HOME_LOOK)
    targetShift.set(0, 0)
    return
  }
  // 패널이 가리지 않은 부분의 비율
  const { right, bottom } = props.coveredArea
  // 넓은 화면: 작품은 가운데 그대로, 양옆에 패널 자리를 비운다
  // 좁은 화면(노트북): 양옆을 비우면 작품이 너무 작아져 오른쪽만 비우고 작품을 왼쪽 빈자리 가운데로 옮긴다
  const centered = 1 - 2 * right >= CENTER_MIN_OPEN
  const openWidth = centered ? 1 - 2 * right : Math.max(1 - right - LEFT_MARGIN, 0.2)
  const shiftX = centered ? 0 : (right - LEFT_MARGIN) / 2   // 화면 폭 대비. 작품이 이만큼 왼쪽으로 간다
  const openHeight = 1 - bottom

  // 액자가 '가려지지 않은 화면'의 fill 안에 들어오는 거리: 세로 기준, 가로 기준 중 더 먼 쪽
  const frame = frameSizes.get(item.artwork.id) || DEFAULT_FRAME
  const tanHalf = Math.tan(MathUtils.degToRad(camera.fov / 2))
  const { fill, min } = props.focusView
  const byHeight = frame.height / 2 / (tanHalf * fill * openHeight)
  const fillWidth = right > 0 ? 1 : fill   // 패널 자리에 이미 사이 간격이 들어 있다
  const byWidth = frame.width / 2 / (tanHalf * camera.aspect * fillWidth * openWidth)
  const fitDistance = MathUtils.clamp(Math.max(byHeight, byWidth), min, FOCUS_MAX)
  // 크게 보기에서 더 다가간 만큼 가까이. 옮겨 볼 수 있는 범위는 더 다가간 만큼만 // => 그림 밖 벽으로 나가지 않게
  emitFocusEdge(frame.width / 2 / (fitDistance * tanHalf * camera.aspect), shiftX)
  const scale = zoom.scale
  const distance = Math.max(fitDistance / scale, ZOOM_MIN_DISTANCE)
  const reach = 1 - 1 / scale
  zoom.pan.x = MathUtils.clamp(zoom.pan.x, -frame.width / 2 * reach, frame.width / 2 * reach)
  zoom.pan.y = MathUtils.clamp(zoom.pan.y, -frame.height / 2 * reach, frame.height / 2 * reach)
  focusDistance = distance

  // 카메라는 작품 정면, 눈높이에 그대로 두고 화면만 민다
  // => 카메라를 내리면 휴대폰에서는 벤치보다 낮아져 벤치가 작품을 가린다
  normal.set(...item.slot.normal)
  across.crossVectors(UP, normal)
  targetLook.set(...item.slot.position).addScaledVector(across, zoom.pan.x).addScaledVector(UP, zoom.pan.y)
  targetPosition.copy(targetLook).addScaledVector(normal, distance)
  targetShift.set(shiftX, bottom / 2)
}

// 작품 오른쪽 끝의 화면 위치를 알린다 (화면 반폭 대비 비율 -> px). 1px 넘게 바뀔 때만
let lastEdge = 0
const emitFocusEdge = function (halfRatio, shiftX) {
  const width = renderer.domElement.clientWidth
  const edge = width / 2 * (1 + halfRatio) - width * shiftX
  if (Math.abs(edge - lastEdge) < 1) return
  lastEdge = edge
  emit('focus-edge', edge)
}

// 렌즈만 옮기듯 화면을 민다. 방향은 그대로라 벽과 액자가 기울어지지 않는다
const applyShift = function (camera) {
  const { aspect } = camera
  camera.setViewOffset(aspect, 1, currentShift.x * aspect, currentShift.y, aspect, 1)
}

const { onBeforeRender } = useLoop()

const SETTLED = 0.001   // 갈 곳까지 이만큼(m) 남으면 다 온 것으로 본다
const speed = makeSpeedWatch()
let wasMoving = false
let lastAspect = 0
let hasLooked = false   // 처음 한 번은 움직이지 않아도 바라보는 방향을 정한다

// 그리는 해상도를 바꾼다 // => 바꾸면 화면이 지워지므로 반드시 바로 뒤에 다시 그린다 (invalidate)
const setScale = function (scale) {
  const ratio = fullRatio() * scale
  if (Math.abs(renderer.getPixelRatio() - ratio) > 0.01) renderer.setPixelRatio(ratio)
}

// 매 프레임 불리지만, invalidate 를 부른 때만 실제로 그린다 (GalleryCanvas 의 on-demand)
onBeforeRender(({ delta }) => {
  const camera = cameraRef.value
  if (!camera) return

  // 창 크기가 바뀌면 시야각과 화면을 민 정도를 다시 맞춘다
  const fov = fovForAspect(camera.aspect)
  if (Math.abs(camera.fov - fov) > 0.01 || Math.abs(camera.aspect - lastAspect) > 0.001) {
    camera.fov = fov
    lastAspect = camera.aspect
    applyShift(camera)
    invalidate()
  }

  // 매 프레임 목표를 다시 계산한다 // => 창 크기가 바뀌거나 액자 크기가 늦게 와도 바로 반영된다
  updateTarget(camera)
  const isMoving = camera.position.distanceTo(targetPosition) > SETTLED
    || currentLook.distanceTo(targetLook) > SETTLED
    || currentShift.distanceTo(targetShift) > SETTLED

  if (isMoving) {
    // 느린 기기에서는 움직이는 동안만 해상도를 낮춘다
    if (wasMoving) speed.add(delta)
    else speed.reset()
    setScale(movingScale())
    // 프레임 간격(delta)을 반영해 기기 속도와 상관없이 같은 빠르기로 움직인다
    const fast = performance.now() - lastInputAt < 500   // 끌거나 확대하는 중이면 바로 따라온다
    const t = 1 - Math.exp(-delta * (fast ? DRAG_SPEED : CAMERA_SPEED))
    camera.position.lerp(targetPosition, t)
    currentLook.lerp(targetLook, t)
    currentShift.lerp(targetShift, t)
  } else if (wasMoving || !hasLooked) {
    // 다 왔으면 원래 해상도로 선명하게 한 번 그리고 쉰다
    setScale(1)
    camera.position.copy(targetPosition)
    currentLook.copy(targetLook)
    currentShift.copy(targetShift)
    hasLooked = true
  } else {
    return
  }
  wasMoving = isMoving
  camera.lookAt(currentLook)
  applyShift(camera)
  invalidate()
})
</script>

<style scoped>
</style>
