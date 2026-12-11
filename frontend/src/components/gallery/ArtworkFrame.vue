<template>
  <!-- 액자 1점: 뒤판(나무 테두리) + 앞면(작품 이미지). 이미지를 다 불러온 뒤에 그린다 -->
  <TresGroup
    v-if="texture"
    :position="position"
    :rotation="rotation"
  >
    <TresMesh
      @click="select"
      @pointerenter="setCursor('pointer')"
      @pointerleave="setCursor('auto')"
    >
      <TresBoxGeometry :args="[size.width + FRAME_BORDER * 2, size.height + FRAME_BORDER * 2, FRAME_DEPTH]" />
      <TresMeshStandardMaterial color="#3b3027" />
    </TresMesh>
    <TresMesh
      :position="[0, 0, FRAME_DEPTH / 2 + 0.001]"
      @click="select"
      @pointerenter="setCursor('pointer')"
      @pointerleave="setCursor('auto')"
    >
      <TresPlaneGeometry :args="[size.width, size.height]" />
      <!-- 작품은 조명 계산 없이 원래 색 그대로 // => 색이 정확하고 저사양 기기에서 가볍다 -->
      <TresMeshBasicMaterial
        :map="texture"
        :tone-mapped="false"
      />
    </TresMesh>
  </TresGroup>
</template>

<script setup>
import { computed, onMounted, onBeforeUnmount, shallowRef } from 'vue'
import { SRGBColorSpace, TextureLoader } from 'three'

const MAX_WIDTH = 2          // 작품 그림의 최대 가로 (3D 단위, 약 2m)
const MAX_HEIGHT = 1.6       // 작품 그림의 최대 세로 // => 세로로 긴 작품이 천장에 닿지 않게
const FRAME_BORDER = 0.08    // 테두리 두께
const FRAME_DEPTH = 0.06     // 액자 두께 (벽에서 튀어나온 정도)

const props = defineProps({
  artwork: Object,     // API 응답의 artwork { id, title, artist_name, ... }
  imageUrl: String,    // 서버 주소까지 붙인 이미지 주소
  position: Array,     // [x, y, z] 액자 가운데
  rotation: Array,     // [x, y, z] 벽을 따라 돌린 각도 (라디안)
})
const emit = defineEmits(['select', 'loaded'])

// 텍스처는 크고 바뀔 일이 없어 shallowRef 로 둔다 // => Vue 가 안쪽까지 감시하지 않아 가볍다
const texture = shallowRef(null)

// 이미지 비율을 지키면서 최대 가로·세로 안에 들어가게 줄인다
const size = computed(() => {
  if (!texture.value) return { width: MAX_WIDTH, height: MAX_HEIGHT }
  const { width, height } = texture.value.image
  const scale = Math.min(MAX_WIDTH / width, MAX_HEIGHT / height)
  return { width: width * scale, height: height * scale }
})

const select = function () {
  emit('select', props.artwork.id)
}

const setCursor = function (cursor) {
  document.body.style.cursor = cursor
}

onMounted(() => {
  const loader = new TextureLoader()
  loader.load(props.imageUrl, loaded => {
    loaded.colorSpace = SRGBColorSpace   // 사진 색이 바래 보이지 않게 한다
    texture.value = loaded
    // 테두리까지 포함한 액자 크기를 부모에게 알린다 // => 카메라가 액자 전체가 화면에 들어오는 거리를 계산한다
    emit('loaded', {
      id: props.artwork.id,
      width: size.value.width + FRAME_BORDER * 2,
      height: size.value.height + FRAME_BORDER * 2,
    })
  })
})

onBeforeUnmount(() => {
  setCursor('auto')
  // 화면을 떠날 때 그래픽 메모리를 돌려준다 // => 저사양 기기에서 쌓이지 않게
  if (texture.value) texture.value.dispose()
})
</script>

<style scoped>
</style>
