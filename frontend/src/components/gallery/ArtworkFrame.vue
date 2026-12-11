<template>
  <!-- 액자 1점: 뒤판(나무 테두리) + 앞면(작품 이미지). 이미지를 다 불러온 뒤에 그린다 -->
  <TresGroup
    v-if="texture"
    :position="artwork.position"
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
      <TresMeshStandardMaterial :map="texture" />
    </TresMesh>
  </TresGroup>
</template>

<script setup>
import { computed, onMounted, onBeforeUnmount, shallowRef } from 'vue'
import { SRGBColorSpace, TextureLoader } from 'three'

const FRAME_WIDTH = 2        // 작품 그림의 가로 길이 (3D 단위, 약 2m)
const FRAME_BORDER = 0.08    // 테두리 두께
const FRAME_DEPTH = 0.06     // 액자 두께 (벽에서 튀어나온 정도)

const props = defineProps({
  artwork: Object,   // { id, title, imageUrl, position: [x, y, z] }
})
const emit = defineEmits(['select'])

// 텍스처는 크고 바뀔 일이 없어 shallowRef 로 둔다 // => Vue 가 안쪽까지 감시하지 않아 가볍다
const texture = shallowRef(null)

// 이미지 비율대로 세로 길이를 정한다 (가로 2 고정)
const size = computed(() => {
  if (!texture.value) return { width: FRAME_WIDTH, height: FRAME_WIDTH }
  const { width, height } = texture.value.image
  return { width: FRAME_WIDTH, height: FRAME_WIDTH * height / width }
})

const select = function () {
  emit('select', props.artwork.id)
}

const setCursor = function (cursor) {
  document.body.style.cursor = cursor
}

onMounted(() => {
  const loader = new TextureLoader()
  loader.load(props.artwork.imageUrl, loaded => {
    loaded.colorSpace = SRGBColorSpace   // 사진 색이 바래 보이지 않게 한다
    texture.value = loaded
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
