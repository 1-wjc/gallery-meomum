<template>
  <!-- 액자 1점. 이미지와 액자 모델을 다 불러온 뒤에 그린다 -->
  <!-- 앞에서부터: 테두리 → 작품 → 매트 → 벽에 붙은 그림자, 옆에 캡션 판. 둘레 벽의 빛은 RoomShell 의 구운 빛에 들어 있다 -->
  <!-- 족자·두루마리는 테두리·매트 없이 작품만 벽에 붙여 건다 -->
  <TresGroup
    v-if="texture && frame !== undefined"
    :position="position"
    :rotation="rotation"
  >
    <!-- 테두리: 블렌더로 만든 액자를 작품 크기에 맞게 조립한 것 -->
    <TresMesh
      v-if="frame"
      :geometry="ringGeometry"
      :material="frame.material"
      v-on="pointerHandlers"
    />

    <!-- 모델을 못 불러왔을 때·회색 모드의 테두리: 가운데가 뚫린 사각 고리를 앞으로 뽑고 모서리를 깎았다 // => 비스듬히 보면 안쪽 경사면이 보인다 -->
    <TresMesh
      v-else-if="!scroll"
      :geometry="ringGeometry"
      :position="[0, 0, ringBevel]"
      v-on="pointerHandlers"
    >
      <TresMeshStandardMaterial v-bind="ringMaterial" />
    </TresMesh>

    <!-- 매트: 그림 둘레 흰 종이 (유화는 없다) -->
    <TresMesh
      v-if="style.mat > 0"
      :position="[0, 0, MAT_Z]"
      v-on="pointerHandlers"
    >
      <TresPlaneGeometry :args="[inner.width, inner.height]" />
      <TresMeshStandardMaterial v-bind="matMaterial" />
    </TresMesh>

    <!-- 작품: 조명 계산 없이 원래 색 그대로 // => 색이 정확하고 저사양 기기에서 가볍다 -->
    <TresMesh
      :position="[0, 0, pictureZ]"
      v-on="pointerHandlers"
    >
      <TresPlaneGeometry :args="[size.width, size.height]" />
      <TresMeshBasicMaterial
        :map="sharpTexture || texture"
        :tone-mapped="false"
      />
    </TresMesh>

    <!-- 벽에 드리운 부드러운 그림자 // => 그림자 계산 없이 액자가 벽에서 떠 있는 느낌을 준다 -->
    <TresMesh
      v-if="!gray"
      :position="[0, -shadowDrop, WALL_Z + 0.002]"
      :render-order="1"
    >
      <TresPlaneGeometry :args="[outer.width * SHADOW_SCALE, outer.height * SHADOW_SCALE]" />
      <TresMeshBasicMaterial
        :map="shadowTexture"
        :color="PALETTE.shadow"
        :opacity="SHADOW_OPACITY"
        :transparent="true"
        :depth-write="false"
      />
    </TresMesh>

    <!-- 캡션 판: 액자 오른쪽, 눈높이보다 조금 아래. 이 작품의 해설 패널이 떠 있으면 숨긴다 // => 같은 내용이 유리 뒤로 겹쳐 보이지 않게 -->
    <!-- 처음 1분을 다 보기 전에는 글자 없는 빈 판 (labelBlank) -->
    <TresGroup
      :visible="!focused"
      :position="[outer.width / 2 + LABEL_GAP + LABEL_SIZE.width / 2, LABEL_Y, WALL_Z]"
    >
      <TresMesh :position="[0, 0, LABEL_DEPTH / 2]">
        <TresBoxGeometry :args="[LABEL_SIZE.width, LABEL_SIZE.height, LABEL_DEPTH]" />
        <TresMeshStandardMaterial
          v-bind="{ color: MATERIALS.paper.color, roughness: MATERIALS.paper.roughness, ...frameLight }"
        />
      </TresMesh>
      <TresMesh :position="[0, 0, LABEL_DEPTH + 0.001]">
        <TresPlaneGeometry :args="[LABEL_SIZE.width, LABEL_SIZE.height]" />
        <TresMeshBasicMaterial
          :map="labelBlank ? blankLabelTexture : labelTexture"
          :color="gray ? '#ffffff' : MATERIALS.paper.shade"
          :tone-mapped="false"
        />
      </TresMesh>
    </TresGroup>
  </TresGroup>
</template>

<script setup>
import { computed, inject, onMounted, onBeforeUnmount, shallowRef, watch } from 'vue'
import { useTres } from '@tresjs/core'
import { ExtrudeGeometry, Path, Shape, SRGBColorSpace, Texture, TextureLoader } from 'three'
import { buildFrame, disposeFrame, fitScale, loadFrame } from '@/components/gallery/frames'
import { fitImage } from '@/components/gallery/quality'
import { WALL_GAP } from '@/components/gallery/room'
import { LABEL_GAP, LABEL_SIZE, makeLabel, makeSoftShadow } from '@/components/gallery/textures'
import { FRAMES, frameFor, GRAYBOX, grayMaterial, isScroll, LIGHTING, MATERIALS, PALETTE, PAPER_FRAME_SCALE } from '@/look'

// 액자 바깥(테두리까지)의 최대 크기 (3D 단위, 약 m)
// => 가운데 높이 1.6m 기준으로 아래 끝이 0.85m 이상 -> 웨인스코팅(0.8m, room.js)에 걸리지 않는다
const MAX_WIDTH = 2.2
const MAX_HEIGHT = 1.5
const RABBET = 0.006         // 테두리가 그림·매트 가장자리를 덮는 폭 // => 실제 액자처럼 가장자리가 테두리 밑으로 들어간다

// 앞뒤 위치 (액자 뒷면 = 0, 벽은 WALL_GAP 만큼 뒤)
const WALL_Z = -WALL_GAP
const MAT_Z = 0.004
const PICTURE_Z = 0.006
const SCROLL_Z = WALL_Z + 0.008   // 족자는 벽에 거의 붙인다 (벽과 겹쳐 깜빡이지 않을 만큼만 띄운다)

// 벽 그림자
const SHADOW_DROP = 0.09     // 조명이 수직에서 30도로 내려오므로, 벽에서 5cm 나온 액자의 그림자는 5 ÷ tan 30° ≒ 9cm 처진다
const SHADOW_BLUR = 6         // 그림자 가장자리의 흐림 (128px 텍스처 기준)
const SHADOW_SCALE = 128 / (128 - SHADOW_BLUR * 3)   // 텍스처의 흐린 여백만큼 키운다 // => 그림자 크기가 액자와 같아진다
const SHADOW_OPACITY = 0.6
const SCROLL_SHADOW_DROP = 0.015   // 벽에 붙은 족자는 그림자가 거의 처지지 않는다

// 캡션 판
const LABEL_Y = -0.3         // 작품 가운데보다 30cm 아래 (바닥에서 약 1.3m)
const LABEL_DEPTH = 0.006

const props = defineProps({
  artwork: Object,     // API 응답의 artwork { id, title, artist_name, year, classification, ... }
  imageUrl: String,    // 서버 주소까지 붙인 이미지 주소
  frameName: String,   // 블렌더 액자 이름 (look.js 의 FRAME_MODELS)
  focused: Boolean,    // 캡션 판을 숨길지 (이 작품의 해설 패널이 떠 있다)
  labelBlank: Boolean, // 캡션 판을 글자 없이 보일지 (처음 1분을 아직 다 보지 않았다)
  sharp: Boolean,      // 원본 크기 이미지로 보일지 (크게 보기에서 다가갈 때) // => 평소에는 기기에 맞게 줄인 이미지
  position: Array,     // [x, y, z] 액자 가운데
  rotation: Array,     // [x, y, z] 벽을 따라 돌린 각도 (라디안)
})
const emit = defineEmits(['select', 'loaded'])

const { renderer } = useTres()

// 족자·두루마리는 액자 없이 건다
const scroll = isScroll(props.artwork)
const pictureZ = scroll ? SCROLL_Z : PICTURE_Z
const shadowDrop = scroll ? SCROLL_SHADOW_DROP : SHADOW_DROP

// 분류에 맞는 액자 (유화·소묘·판화·사진, 족자는 테두리 0)
const style = computed(() => scroll ? FRAMES.Scroll : frameFor(props.artwork.classification))

// 회색 모드 (?look=gray) // => 테두리·매트를 회색 무광으로, 벽 그림자를 끈다. 작품 그림과 캡션은 그대로
const gray = inject('grayLook', false)

// 액자·매트·캡션을 밝히는 환경맵 (GalleryRoom 이 내려준다)
const frameLight = gray ? {} : { envMap: inject('frameEnvironment', null), envMapIntensity: LIGHTING.frame }

const ringMaterial = computed(() => {
  if (gray) return grayMaterial(GRAYBOX.object)
  const { color, metalness, roughness } = style.value
  return { color, metalness, roughness, ...frameLight }
})

const { color: matColor, roughness: matRoughness, glow: matGlow } = MATERIALS.mat
const matMaterial = gray
  ? grayMaterial(GRAYBOX.mat)
  : { color: PALETTE.shadow, roughness: matRoughness, emissive: matColor, emissiveIntensity: matGlow, envMapIntensity: 0 }   // 벽마다 밝기가 달라지지 않게 환경맵은 받지 않는다

// 텍스처는 크고 바뀔 일이 없어 shallowRef 로 둔다 // => Vue 가 안쪽까지 감시하지 않아 가볍다
const texture = shallowRef(null)
const sharpTexture = shallowRef(null)   // 크게 볼 때만 쓰는 원본 크기 텍스처
let originalImage = null                // 줄이기 전 이미지 (서버 이미지 1024~2048px)
// 블렌더 액자. undefined: 불러오는 중, null: 실패·회색 모드 -> 단순한 테두리
const frame = shallowRef(undefined)
// canvas 로 그리는 텍스처 (작품마다 하나씩, 작아서 부담이 없다)
const shadowTexture = makeSoftShadow(SHADOW_BLUR)
const labelTexture = makeLabel(props.artwork)
const blankLabelTexture = makeLabel(null)

// 테두리 폭이 border 일 때의 그림 크기: 이미지 비율을 지키면서, 매트·테두리까지 더한 바깥 크기가 최대 가로·세로 안에 들어가게 줄인다
const pictureSize = function (border) {
  const edge = (style.value.mat + border) * 2   // 그림 바깥에 붙는 매트·테두리 폭 (양쪽)
  const room = { width: MAX_WIDTH - edge, height: MAX_HEIGHT - edge }
  if (!texture.value) return room
  const { width, height } = texture.value.image
  const scale = Math.min(room.width / width, room.height / height)
  return { width: width * scale, height: height * scale }
}

// 블렌더 액자의 단면 배율 // => 아주 길쭉한 작품은 짧은 변에 모서리 장식이 들어가게 액자를 더 가늘게 한다
const frameScale = computed(() => {
  if (!frame.value) return 1
  const { parts } = frame.value
  const base = style.value.mat > 0 ? PAPER_FRAME_SCALE : 1
  const { width, height } = pictureSize(parts.width * base)
  return Math.min(base, fitScale(parts, Math.min(width, height) + style.value.mat * 2))
})

// 테두리 폭
const border = computed(() => frame.value ? frame.value.parts.width * frameScale.value : style.value.border)
const size = computed(() => pictureSize(border.value))

// 매트까지 포함한 크기 (테두리 안쪽)
const inner = computed(() => ({
  width: size.value.width + style.value.mat * 2,
  height: size.value.height + style.value.mat * 2,
}))

// 테두리까지 포함한 바깥 크기
const outer = computed(() => ({
  width: inner.value.width + border.value * 2,
  height: inner.value.height + border.value * 2,
}))

// 모서리를 깎는 크기 // => 얇은 테두리는 덜 깎아야 모양이 무너지지 않는다
const ringBevel = computed(() => Math.min(style.value.border * 0.3, 0.012))

// 테두리 고리 모양 (바깥 사각형 - 안쪽 구멍)
// => bevel 은 모양을 바깥으로 bevel 만큼 키우고 앞뒤로도 bevel 만큼 두껍게 한다. 그만큼 미리 줄여서 그린다
const ringGeometry = computed(() => {
  if (frame.value) return buildFrame(frame.value.parts, outer.value.width, outer.value.height, frameScale.value)

  const bevel = ringBevel.value
  const halfOuterW = outer.value.width / 2 - bevel
  const halfOuterH = outer.value.height / 2 - bevel
  const halfHoleW = inner.value.width / 2 - RABBET + bevel
  const halfHoleH = inner.value.height / 2 - RABBET + bevel

  const shape = new Shape()
  shape.moveTo(-halfOuterW, -halfOuterH)
  shape.lineTo(halfOuterW, -halfOuterH)
  shape.lineTo(halfOuterW, halfOuterH)
  shape.lineTo(-halfOuterW, halfOuterH)
  shape.closePath()

  const hole = new Path()
  hole.moveTo(-halfHoleW, -halfHoleH)
  hole.lineTo(-halfHoleW, halfHoleH)
  hole.lineTo(halfHoleW, halfHoleH)
  hole.lineTo(halfHoleW, -halfHoleH)
  hole.closePath()
  shape.holes.push(hole)

  return new ExtrudeGeometry(shape, {
    depth: Math.max(style.value.depth - bevel * 2, 0.001),
    bevelEnabled: true,
    bevelThickness: bevel,
    bevelSize: bevel,
    bevelSegments: 2,   // 2단으로 깎아 둥근 느낌만 낸다 // => 많이 나누면 정점이 늘어 무거워진다
  })
})

// 이미지를 불러와 크기가 정해지면 고리를 새로 만든다 -> 이전 고리는 그래픽 메모리에서 지운다
watch(ringGeometry, (current, previous) => {
  if (previous) previous.dispose()
})

const select = function () {
  emit('select', props.artwork.id)
}

const setCursor = function (cursor) {
  document.body.style.cursor = cursor
}

// 테두리·매트·작품 어디를 눌러도 같은 작품을 고른다
const pointerHandlers = {
  click: select,
  pointerenter: () => setCursor('pointer'),
  pointerleave: () => setCursor('auto'),
}

let left = false   // 다 불러오기 전에 화면을 떠났는지

onMounted(async () => {
  // 이미지와 액자 모델을 함께 받는다 // => 단순한 테두리가 보였다가 바뀌며 깜빡이지 않는다
  const [image, model] = await Promise.all([
    new TextureLoader().loadAsync(props.imageUrl).catch(() => null),
    gray || scroll ? null : loadFrame(props.frameName),
  ])
  if (left || !image) {
    if (image) image.dispose()
    if (model) disposeFrame(model)
    if (!left) emit('loaded', null)   // 못 받은 작품을 기다리지 않게 알린다
    return
  }
  originalImage = image.image
  image.image = fitImage(image.image)   // 기기 화면에 맞는 크기로
  image.colorSpace = SRGBColorSpace   // 사진 색이 바래 보이지 않게 한다
  if (model) Object.assign(model.material, frameLight)
  renderer.initTexture(image)   // 뼈대가 보이는 동안 미리 올린다 // => 화면 밖에 걸린 작품으로 처음 갈 때 멈칫하지 않게
  frame.value = model
  texture.value = image
  // 테두리까지 포함한 액자 크기를 부모에게 알린다 // => 카메라가 액자 전체가 화면에 들어오는 거리를 계산한다
  emit('loaded', { width: outer.value.width, height: outer.value.height })
})

// 크게 볼 때만 원본 크기 텍스처를 그래픽 메모리에 올린다 // => 평소에는 줄인 이미지로 메모리를 아낀다 (5.2)
watch(() => props.sharp && texture.value, isSharp => {
  if (isSharp && !sharpTexture.value && originalImage !== texture.value.image) {
    const sharp = new Texture(originalImage)
    sharp.colorSpace = SRGBColorSpace
    sharp.needsUpdate = true
    sharpTexture.value = sharp
  } else if (!isSharp && sharpTexture.value) {
    sharpTexture.value.dispose()
    sharpTexture.value = null
  }
})

onBeforeUnmount(() => {
  left = true
  if (sharpTexture.value) sharpTexture.value.dispose()
  setCursor('auto')
  // 화면을 떠날 때 그래픽 메모리를 돌려준다 // => 저사양 기기에서 쌓이지 않게
  if (texture.value) texture.value.dispose()
  shadowTexture.dispose()
  labelTexture.dispose()
  blankLabelTexture.dispose()
  ringGeometry.value.dispose()
  if (frame.value) disposeFrame(frame.value)
})
</script>

<style scoped>
</style>
