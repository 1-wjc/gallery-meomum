<template>
  <!-- 방 껍데기: 바닥·천장·벽 3면(입구 쪽은 열려 있다), 걸레받이·웨인스코팅, 천장 레일 조명, 벤치 -->

  <!-- 바닥: 밝은 오크 헤링본 // => 흑백 판자 무늬 × look.js 색 + 노멀(판자 틈) + 거칠기, 벽 쪽 가장자리는 살짝 어둡게 -->
  <!-- 텍스처를 다 받은 뒤에 그린다 // => 재질에 텍스처가 나중에 붙으면 셰이더를 다시 만들어야 해서 처음부터 붙여 둔다 -->
  <!-- 회색 모드는 텍스처가 없으니 기다리지 않는다 -->
  <TresMesh
    v-if="gray || maps"
    :position="[0, 0, ROOM.depthCenter]"
    :rotation="[-Math.PI / 2, 0, 0]"
  >
    <TresPlaneGeometry :args="[ROOM.width, ROOM.depth]" />
    <TresMeshStandardMaterial v-bind="floorMaterial" />
  </TresMesh>

  <!-- 천장 -->
  <TresMesh
    :position="[0, ROOM.height, ROOM.depthCenter]"
    :rotation="[Math.PI / 2, 0, 0]"
  >
    <TresPlaneGeometry :args="[ROOM.width, ROOM.depth]" />
    <TresMeshStandardMaterial v-bind="ceilingMaterial" />
  </TresMesh>

  <!-- 벽 3면: 무광 회벽 // => 콘크리트 노멀맵(plaster_normal)을 아주 약하게 써서 손으로 바른 듯한 결만 남긴다 -->
  <!-- 벽 아래 판넬(웨인스코팅)과 천장 쪽 몰딩(코니스), 블렌더 모델 // => 못 불러오면 걸레받이·천장 띠만 남는다 -->
  <primitive
    v-for="(trimModel, index) in wallTrims"
    :key="index"
    :object="trimModel"
  />
  <template v-if="gray || maps">
    <TresMesh
      v-for="wall in WALLS"
      :key="wall.name"
      :position="wall.position"
      :rotation="wall.rotation"
    >
      <TresPlaneGeometry :args="[wall.width, ROOM.height]" />
      <TresMeshStandardMaterial v-bind="wallMaterial(wall)" />
    </TresMesh>
  </template>

  <!-- 걸레받이(바닥 쪽)와 천장 쪽 띠 // => 면과 면이 만나는 선이 또렷해져 방이 단단해 보인다 -->
  <TresMesh
    v-for="trim in trims"
    :key="trim.name"
    :position="trim.position"
  >
    <TresBoxGeometry :args="trim.size" />
    <TresMeshStandardMaterial
      :color="gray ? GRAYBOX.trim : trim.color"
      :roughness="MATERIALS.trim.roughness"
    />
  </TresMesh>

  <!-- 천장 레일: 양옆 세로 2줄 + 안쪽 가로 1줄 -->
  <TresMesh
    v-for="rail in rails"
    :key="rail.name"
    :position="rail.position"
  >
    <TresBoxGeometry :args="rail.size" />
    <TresMeshStandardMaterial v-bind="fixtureMaterial" />
  </TresMesh>

  <!-- 레일 조명 머리: 작품마다 하나씩 작품 쪽을 겨눈다 (빛은 내지 않는 모형. 빛은 액자의 빛 웅덩이가 맡는다) -->
  <TresGroup
    v-for="head in heads"
    :key="head.name"
  >
    <!-- 레일에서 내려오는 짧은 막대 -->
    <TresMesh :position="head.stem">
      <TresBoxGeometry :args="[0.015, HEAD_DROP, 0.015]" />
      <TresMeshStandardMaterial :color="fixtureMaterial.color" />
    </TresMesh>
    <!-- 머리: 그룹의 +z 가 작품을 향한다 -->
    <TresGroup
      :position="head.position"
      :rotation="head.rotation"
    >
      <TresMesh :rotation="[Math.PI / 2, 0, 0]">
        <TresCylinderGeometry :args="[0.055, 0.045, 0.17, 16]" />
        <TresMeshStandardMaterial v-bind="fixtureMaterial" />
      </TresMesh>
      <!-- 렌즈: 스스로 빛나는 원판 -->
      <TresMesh
        v-if="!gray"
        :position="[0, 0, 0.086]"
      >
        <TresCircleGeometry :args="[0.042, 16]" />
        <TresMeshBasicMaterial
          :color="PALETTE.warmLight"
          :tone-mapped="false"
        />
      </TresMesh>
    </TresGroup>
  </TresGroup>

  <!-- 벤치: 방 가운데, 양쪽 벽을 함께 볼 수 있게 길게 놓는다 // => '머묾'의 자리 -->
  <TresGroup :position="BENCH.position">
    <!-- 블렌더로 만든 벤치 (pipeline/blender/bench.py) -->
    <primitive
      v-if="benchModel"
      :object="benchModel"
    />
    <!-- 모델을 못 불러오면 상자로 대신 그린다 -->
    <template v-else-if="benchModel === null">
      <TresMesh :position="[0, BENCH.height - BENCH.top / 2, 0]">
        <TresBoxGeometry :args="[BENCH.width, BENCH.top, BENCH.length]" />
        <TresMeshStandardMaterial v-bind="woodMaterial" />
      </TresMesh>
      <TresMesh
        v-for="z in BENCH.legZ"
        :key="z"
        :position="[0, (BENCH.height - BENCH.top) / 2, z]"
      >
        <TresBoxGeometry :args="[BENCH.width - 0.06, BENCH.height - BENCH.top, 0.04]" />
        <TresMeshStandardMaterial v-bind="fixtureMaterial" />
      </TresMesh>
    </template>
    <!-- 바닥에 드리운 부드러운 그림자 -->
    <TresMesh
      v-if="!gray"
      :position="[0, 0.004, 0]"
      :rotation="[-Math.PI / 2, 0, 0]"
      :render-order="1"
    >
      <TresPlaneGeometry :args="[BENCH.width + 0.5, BENCH.length + 0.5]" />
      <TresMeshBasicMaterial
        :map="benchShadow"
        :color="PALETTE.shadow"
        :opacity="0.4"
        :transparent="true"
        :depth-write="false"
      />
    </TresMesh>
  </TresGroup>
</template>

<script setup>
import { computed, inject, onBeforeUnmount, shallowRef } from 'vue'
import { useTres } from '@tresjs/core'
import { Group, Object3D } from 'three'
import { ART_HEIGHT, ROOM, WALL_SLOTS } from '@/components/gallery/room'
import { disposeModel, loadModel } from '@/components/gallery/models'
import { loadRoomMaps, loadWood, makeEdgeShade, makeSoftShadow, tiledFloor, tiledPlaster } from '@/components/gallery/textures'
import { GRAYBOX, grayMaterial, MATERIALS, PALETTE } from '@/look'

// 걸레받이·천장 띠 크기
const TRIM_HEIGHT = 0.08
const TRIM_DEPTH = 0.012
const GAP_HEIGHT = 0.03

// 천장 레일
const RAIL_X = 2.6               // 레일이 지나는 x (양옆 벽에서 1.4m 안쪽)
const RAIL_BACK_Z = -3.9         // 안쪽 가로 레일 위치
const RAIL_FRONT_Z = 6           // 레일이 끝나는 곳 (입구 쪽)
const RAIL_SIZE = 0.035
const HEAD_DROP = 0.14           // 레일에서 조명 머리까지 내려온 길이

// 벤치 (방 가운데에서 입구 쪽, 길이 방향이 z) // => 크기는 pipeline/blender/bench.py 와 맞춘다
const BENCH = {
  position: [0, 0, 1],
  width: 0.55,
  length: 2.4,
  height: 0.46,
  top: 0.06,
  legZ: [-0.85, 0.85],
}
const BENCH_MODEL_URL = '/models/bench.glb'   // 같은 크기로 블렌더에서 만든 모델

const { renderer } = useTres()

// 회색 모드 (?look=gray, GalleryRoom 이 내려준다) // => 텍스처·그늘·렌즈·그림자를 끄고 모두 회색 무광으로
const gray = inject('grayLook', false)

// ------------------------------------------------------------
// 텍스처
// ------------------------------------------------------------

// 면마다 어느 가장자리에 그늘이 지는지 // => 벽·바닥·천장이 맞닿는 쪽만 어둡게, 열린 입구 쪽은 그대로
// (평면을 돌려 놓았기 때문에 canvas 의 위·아래·왼쪽·오른쪽이 방의 어느 쪽인지는 면마다 다르다)
const shades = {
  floor: makeEdgeShade({ top: 0.55, left: 0.5, right: 0.5 }, 0.07),        // 위 = 안쪽 벽
  ceiling: makeEdgeShade({ bottom: 0.3, left: 0.3, right: 0.3 }, 0.06),    // 아래 = 안쪽 벽
  back: makeEdgeShade({ bottom: 0.55, top: 0.3, left: 0.35, right: 0.35 }, 0.1),
  left: makeEdgeShade({ bottom: 0.55, top: 0.3, right: 0.35 }, 0.1),        // 오른쪽 = 안쪽 벽과 만나는 모서리
  right: makeEdgeShade({ bottom: 0.55, top: 0.3, left: 0.35 }, 0.1),        // 왼쪽 = 안쪽 벽과 만나는 모서리
}

const WALLS = [
  {
    name: 'back',
    width: ROOM.width,
    position: [0, ROOM.height / 2, ROOM.backZ],
    rotation: [0, 0, 0],
    shade: shades.back,
  },
  {
    name: 'left',
    width: ROOM.depth,
    position: [-ROOM.width / 2, ROOM.height / 2, ROOM.depthCenter],
    rotation: [0, Math.PI / 2, 0],
    shade: shades.left,
  },
  {
    name: 'right',
    width: ROOM.depth,
    position: [ROOM.width / 2, ROOM.height / 2, ROOM.depthCenter],
    rotation: [0, -Math.PI / 2, 0],
    shade: shades.right,
  },
]

// 바닥 헤링본·벽 회벽 결 텍스처 (불러오기 전에는 null)
const maps = shallowRef(null)
let roomMaps = null

// 회색 모드는 텍스처를 받지 않는다
const loading = gray ? Promise.resolve(null) : loadRoomMaps(renderer)
loading.then(loaded => {
  if (!loaded) return
  roomMaps = loaded
  // 면 크기에 맞게 반복 횟수를 정한 복사본 // => 바닥 8×12m, 벽 8·12×3.5m
  const walls = {}
  for (const wall of WALLS) walls[wall.name] = tiledPlaster(loaded.plaster.normal, wall.width, ROOM.height)
  const { floor } = loaded
  maps.value = {
    floor: {
      color: tiledFloor(floor.color, ROOM.width, ROOM.depth),
      normal: tiledFloor(floor.normal, ROOM.width, ROOM.depth),
      roughness: tiledFloor(floor.roughness, ROOM.width, ROOM.depth),
    },
    walls,
  }
})

const benchShadow = makeSoftShadow()

// ------------------------------------------------------------
// 재질 (보통 / 회색 모드)
// ------------------------------------------------------------

const floorMaterial = computed(() => {
  if (gray) return grayMaterial(GRAYBOX.floor)
  const { floor } = maps.value
  const { color, roughness, normalScale } = MATERIALS.floor
  return {
    map: floor.color,
    normalMap: floor.normal,
    normalScale: [normalScale, normalScale],
    roughnessMap: floor.roughness,
    roughness,
    aoMap: shades.floor,
    color,
  }
})

const ceilingMaterial = gray
  ? grayMaterial(GRAYBOX.ceiling)
  : { ...MATERIALS.ceiling, aoMap: shades.ceiling }

const wallMaterial = function (wall) {
  if (gray) return grayMaterial(GRAYBOX.wall)
  const { color, roughness, normalScale } = MATERIALS.wall
  return {
    color,
    roughness,
    normalMap: maps.value.walls[wall.name],
    normalScale: [normalScale, normalScale],
    aoMap: wall.shade,
  }
}

const fixtureMaterial = gray ? grayMaterial(GRAYBOX.object) : MATERIALS.fixture
const woodMaterial = gray ? grayMaterial(GRAYBOX.object) : MATERIALS.wood

// ------------------------------------------------------------
// 벽 장식 모델 (블렌더): 웨인스코팅 (pipeline/blender/wainscot.py), 코니스 (cornice.py)
// ------------------------------------------------------------

// 모델마다 벽 길이별 한 줄(옆 벽 12m `_long`, 안쪽 벽 8m `_short`)이 들어 있다
const WALL_TRIM_MODELS = [
  { url: '/models/wainscot.glb', name: 'wainscot' },
  { url: '/models/cornice.glb', name: 'cornice' },
]
const trimMaterial = gray
  ? grayMaterial(GRAYBOX.trim)
  : { color: PALETTE.trim, roughness: MATERIALS.trim.roughness }
const wallTrims = shallowRef([])
const wallTrimModels = []

// 한 줄을 벽 3면에 복사해 건다 // => 줄 안쪽 면(+z)이 방을 향하게 벽과 같은 위치·각도로 돌린다
const hangOnWalls = function (model, name) {
  const group = new Group()
  for (const wall of WALLS) {
    const strip = model.getObjectByName(`${name}_${wall.width === ROOM.depth ? 'long' : 'short'}`)
    const copy = strip.clone()   // 모양·재질은 함께 쓰고 위치만 따로 // => 그래픽 메모리는 한 벌
    copy.position.set(wall.position[0], 0, wall.position[2])
    copy.rotation.set(...wall.rotation)
    group.add(copy)
  }
  return group
}

for (const { url, name } of WALL_TRIM_MODELS) {
  loadModel(url, { trim: trimMaterial }).then(model => {
    if (!model) return
    wallTrimModels.push(model)
    wallTrims.value = [...wallTrims.value, hangOnWalls(model, name)]
  })
}

// ------------------------------------------------------------
// 벤치 모델 (블렌더)
// ------------------------------------------------------------

// undefined: 불러오는 중, null: 실패 -> 상자 벤치 // => 상자가 보였다가 바뀌며 깜빡이지 않게 기다린다
const benchModel = shallowRef(undefined)
let wood = null   // 나뭇결 텍스처 (회색 모드는 받지 않는다)

// 나뭇결을 입힌 재질 // => 색 지도는 흑백 결 무늬라 look.js 의 wood 색과 곱해진다
const grainedWood = function (maps) {
  return {
    ...woodMaterial,
    map: maps.color,
    normalMap: maps.normal,
    roughnessMap: maps.roughness,
    roughness: 1,   // 거칠기 지도 값을 그대로 쓴다 (평균 약 0.55, 칠한 원목의 은은한 광택)
  }
}

const woodLoading = gray ? Promise.resolve(null) : loadWood(renderer)
woodLoading
  .then(maps => {
    wood = maps
    return loadModel(BENCH_MODEL_URL, { wood: maps ? grainedWood(maps) : woodMaterial })
  })
  .catch(() => loadModel(BENCH_MODEL_URL, { wood: woodMaterial }))   // 텍스처만 실패하면 단색 원목
  .then(model => {
    benchModel.value = model
  })

// ------------------------------------------------------------
// 걸레받이·천장 띠
// ------------------------------------------------------------

// 벽 3면을 따라 바닥 쪽(걸레받이)과 천장 쪽(띠)에 얇은 상자를 두른다
const trims = []
const edges = [
  { name: 'back', size: [ROOM.width, TRIM_DEPTH], at: (y, d) => [0, y, ROOM.backZ + d / 2] },
  { name: 'left', size: [TRIM_DEPTH, ROOM.depth], at: (y, d) => [-ROOM.width / 2 + d / 2, y, ROOM.depthCenter] },
  { name: 'right', size: [TRIM_DEPTH, ROOM.depth], at: (y, d) => [ROOM.width / 2 - d / 2, y, ROOM.depthCenter] },
]
for (const edge of edges) {
  const [sizeX, sizeZ] = edge.size
  trims.push({
    name: `${edge.name}-base`,
    size: [sizeX, TRIM_HEIGHT, sizeZ],
    position: edge.at(TRIM_HEIGHT / 2, TRIM_DEPTH),
    color: PALETTE.trim,
  })
  trims.push({
    name: `${edge.name}-gap`,
    size: [sizeX, GAP_HEIGHT, sizeZ],
    position: edge.at(ROOM.height - GAP_HEIGHT / 2, TRIM_DEPTH),
    color: PALETTE.gap,
  })
}

// ------------------------------------------------------------
// 천장 레일과 조명 머리
// ------------------------------------------------------------

const RAIL_Y = ROOM.height - RAIL_SIZE / 2
const sideRailLength = RAIL_FRONT_Z - RAIL_BACK_Z
const rails = [
  { name: 'left', size: [RAIL_SIZE, RAIL_SIZE, sideRailLength], position: [-RAIL_X, RAIL_Y, (RAIL_FRONT_Z + RAIL_BACK_Z) / 2] },
  { name: 'right', size: [RAIL_SIZE, RAIL_SIZE, sideRailLength], position: [RAIL_X, RAIL_Y, (RAIL_FRONT_Z + RAIL_BACK_Z) / 2] },
  { name: 'back', size: [RAIL_X * 2, RAIL_SIZE, RAIL_SIZE], position: [0, RAIL_Y, RAIL_BACK_Z] },
]

// 작품 자리마다 레일 위 어디에 조명을 달지: 옆 벽 작품은 가까운 세로 레일, 안쪽 벽 작품은 가로 레일 가운데
const mountFor = function (slot) {
  const [x, , z] = slot.position
  if (slot.normal[0] === 1) return [-RAIL_X, z]
  if (slot.normal[0] === -1) return [RAIL_X, z]
  return [x, RAIL_BACK_Z]
}

// 머리가 작품 가운데를 보도록 돌리는 각도 // => Object3D.lookAt 은 +z 를 목표 쪽으로 돌린다
const aim = new Object3D()
const heads = Object.entries(WALL_SLOTS).map(([order, slot]) => {
  const [mountX, mountZ] = mountFor(slot)
  const headY = ROOM.height - RAIL_SIZE - HEAD_DROP
  aim.position.set(mountX, headY, mountZ)
  aim.lookAt(slot.position[0], ART_HEIGHT, slot.position[2])
  return {
    name: order,
    stem: [mountX, ROOM.height - RAIL_SIZE - HEAD_DROP / 2, mountZ],
    position: [mountX, headY, mountZ],
    rotation: [aim.rotation.x, aim.rotation.y, aim.rotation.z],
  }
})

onBeforeUnmount(() => {
  // 화면을 떠날 때 그래픽 메모리를 돌려준다
  const textures = [...Object.values(shades), benchShadow]
  if (roomMaps) textures.push(...Object.values(roomMaps.floor), roomMaps.plaster.normal)
  if (maps.value) textures.push(...Object.values(maps.value.floor), ...Object.values(maps.value.walls))
  if (wood) textures.push(...Object.values(wood))
  for (const texture of textures) texture.dispose()
  disposeModel(benchModel.value)
  for (const model of wallTrimModels) disposeModel(model)   // 복사본은 모양·재질을 함께 쓰므로 원본만 돌려주면 된다
})
</script>

<style scoped>
</style>
