<template>
  <!-- 방 껍데기: 바닥·천장·벽 3면(입구 쪽은 열려 있다), 걸레받이, 천장 레일 조명, 벤치 -->

  <!-- 바닥: 연마 콘크리트 // => 사진 텍스처 + 노멀(요철) + 거칠기, 벽 쪽 가장자리는 살짝 어둡게 -->
  <!-- 텍스처를 다 받은 뒤에 그린다 // => 재질에 텍스처가 나중에 붙으면 셰이더를 다시 만들어야 해서 처음부터 붙여 둔다 -->
  <TresMesh
    v-if="maps"
    :position="[0, 0, ROOM.depthCenter]"
    :rotation="[-Math.PI / 2, 0, 0]"
  >
    <TresPlaneGeometry :args="[ROOM.width, ROOM.depth]" />
    <TresMeshStandardMaterial
      :map="maps.floor.color"
      :normal-map="maps.floor.normal"
      :normal-scale="[0.6, 0.6]"
      :roughness-map="maps.floor.roughness"
      :roughness="0.85"
      :ao-map="shades.floor"
      :color="FLOOR_TINT"
    />
  </TresMesh>

  <!-- 천장 -->
  <TresMesh
    :position="[0, ROOM.height, ROOM.depthCenter]"
    :rotation="[Math.PI / 2, 0, 0]"
  >
    <TresPlaneGeometry :args="[ROOM.width, ROOM.depth]" />
    <TresMeshStandardMaterial
      :color="CEILING_COLOR"
      :roughness="1"
      :ao-map="shades.ceiling"
    />
  </TresMesh>

  <!-- 벽 3면: 무광 회벽 // => 콘크리트 노멀맵을 아주 약하게 써서 손으로 바른 듯한 결만 남긴다 -->
  <template v-if="maps">
    <TresMesh
      v-for="wall in WALLS"
      :key="wall.name"
      :position="wall.position"
      :rotation="wall.rotation"
    >
      <TresPlaneGeometry :args="[wall.width, ROOM.height]" />
      <TresMeshStandardMaterial
        :color="WALL_COLOR"
        :roughness="0.95"
        :normal-map="maps.walls[wall.name]"
        :normal-scale="[WALL_NORMAL, WALL_NORMAL]"
        :ao-map="wall.shade"
      />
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
      :color="trim.color"
      :roughness="0.8"
    />
  </TresMesh>

  <!-- 천장 레일: 양옆 세로 2줄 + 안쪽 가로 1줄 -->
  <TresMesh
    v-for="rail in rails"
    :key="rail.name"
    :position="rail.position"
  >
    <TresBoxGeometry :args="rail.size" />
    <TresMeshStandardMaterial
      :color="FIXTURE_COLOR"
      :roughness="0.5"
      :metalness="0.4"
    />
  </TresMesh>

  <!-- 레일 조명 머리: 작품마다 하나씩 작품 쪽을 겨눈다 (빛은 내지 않는 모형. 빛은 액자의 빛 웅덩이가 맡는다) -->
  <TresGroup
    v-for="head in heads"
    :key="head.name"
  >
    <!-- 레일에서 내려오는 짧은 막대 -->
    <TresMesh :position="head.stem">
      <TresBoxGeometry :args="[0.015, HEAD_DROP, 0.015]" />
      <TresMeshStandardMaterial :color="FIXTURE_COLOR" />
    </TresMesh>
    <!-- 머리: 그룹의 +z 가 작품을 향한다 -->
    <TresGroup
      :position="head.position"
      :rotation="head.rotation"
    >
      <TresMesh :rotation="[Math.PI / 2, 0, 0]">
        <TresCylinderGeometry :args="[0.055, 0.045, 0.17, 16]" />
        <TresMeshStandardMaterial
          :color="FIXTURE_COLOR"
          :roughness="0.5"
          :metalness="0.4"
        />
      </TresMesh>
      <!-- 렌즈: 스스로 빛나는 원판 -->
      <TresMesh :position="[0, 0, 0.086]">
        <TresCircleGeometry :args="[0.042, 16]" />
        <TresMeshBasicMaterial
          color="#fff4e0"
          :tone-mapped="false"
        />
      </TresMesh>
    </TresGroup>
  </TresGroup>

  <!-- 벤치: 방 가운데, 양쪽 벽을 함께 볼 수 있게 길게 놓는다 // => '머묾'의 자리 -->
  <TresGroup :position="BENCH.position">
    <TresMesh :position="[0, BENCH.height - BENCH.top / 2, 0]">
      <TresBoxGeometry :args="[BENCH.width, BENCH.top, BENCH.length]" />
      <TresMeshStandardMaterial
        color="#8f7358"
        :roughness="0.6"
      />
    </TresMesh>
    <TresMesh
      v-for="z in BENCH.legZ"
      :key="z"
      :position="[0, (BENCH.height - BENCH.top) / 2, z]"
    >
      <TresBoxGeometry :args="[BENCH.width - 0.06, BENCH.height - BENCH.top, 0.04]" />
      <TresMeshStandardMaterial
        :color="FIXTURE_COLOR"
        :roughness="0.5"
        :metalness="0.4"
      />
    </TresMesh>
    <!-- 바닥에 드리운 부드러운 그림자 -->
    <TresMesh
      :position="[0, 0.004, 0]"
      :rotation="[-Math.PI / 2, 0, 0]"
      :render-order="1"
    >
      <TresPlaneGeometry :args="[BENCH.width + 0.5, BENCH.length + 0.5]" />
      <TresMeshBasicMaterial
        :map="benchShadow"
        color="#000000"
        :opacity="0.4"
        :transparent="true"
        :depth-write="false"
      />
    </TresMesh>
  </TresGroup>
</template>

<script setup>
import { onBeforeUnmount, shallowRef } from 'vue'
import { useTres } from '@tresjs/core'
import { Object3D } from 'three'
import { ART_HEIGHT, ROOM, WALL_SLOTS } from '@/components/gallery/room'
import { loadConcrete, makeEdgeShade, makeSoftShadow, tiled } from '@/components/gallery/textures'

// 색 // => 따뜻한 흰 벽, 그보다 조금 밝은 천장, 짙은 회색 금속 조명기구
const WALL_COLOR = '#efede9'
const CEILING_COLOR = '#f4f3f0'
const FLOOR_TINT = '#ece7e0'     // 콘크리트 사진에 곱하는 색 // => 차가운 회색을 벽과 어울리게 조금 따뜻하게
const TRIM_COLOR = '#d6d1c9'     // 걸레받이: 벽보다 한 톤 어둡게
const GAP_COLOR = '#a9a49c'      // 천장과 벽 사이 띠: 그림자 틈처럼 어둡게
const FIXTURE_COLOR = '#2b2b2d'
const WALL_NORMAL = 0.25         // 벽 요철 세기 // => 크면 콘크리트처럼 거칠어 보인다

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

// 벤치 (방 가운데, 길이 방향이 z)
const BENCH = {
  position: [0, 0, -1.5],
  width: 0.5,
  length: 1.8,
  height: 0.45,
  top: 0.05,
  legZ: [-0.75, 0.75],
}

const { renderer } = useTres()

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

// 콘크리트 텍스처 (불러오기 전에는 null)
const maps = shallowRef(null)
let concrete = null

loadConcrete(renderer).then(loaded => {
  concrete = loaded
  // 면 크기에 맞게 반복 횟수를 정한 복사본 // => 바닥 8×12m, 벽 8·12×3.5m
  const walls = {}
  for (const wall of WALLS) walls[wall.name] = tiled(loaded.normal, wall.width, ROOM.height)
  maps.value = {
    floor: {
      color: tiled(loaded.color, ROOM.width, ROOM.depth),
      normal: tiled(loaded.normal, ROOM.width, ROOM.depth),
      roughness: tiled(loaded.roughness, ROOM.width, ROOM.depth),
    },
    walls,
  }
})

const benchShadow = makeSoftShadow()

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
    color: TRIM_COLOR,
  })
  trims.push({
    name: `${edge.name}-gap`,
    size: [sizeX, GAP_HEIGHT, sizeZ],
    position: edge.at(ROOM.height - GAP_HEIGHT / 2, TRIM_DEPTH),
    color: GAP_COLOR,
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
  if (concrete) textures.push(...Object.values(concrete))
  if (maps.value) textures.push(...Object.values(maps.value.floor), ...Object.values(maps.value.walls))
  for (const texture of textures) texture.dispose()
})
</script>

<style scoped>
</style>
