<template>
  <!-- 3D 화면. Three.js 가 들어 있어 무겁다 // => GalleryView 가 따로 불러오고, 그동안 뼈대(GallerySkeleton)를 보여 준다 -->
  <!-- 톤 매핑 끔 // => 기본값(ACES)은 벽과 작품 색을 탁하게 바꾼다. 정한 색 그대로 보이게 -->
  <TresCanvas
    :clear-color="gray ? GRAYBOX.ceiling : PALETTE.dim"
    :dpr="[1, 2]"
    :tone-mapping="NoToneMapping"
  >
    <GalleryRoom
      v-bind="$attrs"
      :gray="gray"
    />
  </TresCanvas>
</template>

<script setup>
import { TresCanvas } from '@tresjs/core'
import { NoToneMapping } from 'three'
import GalleryRoom from '@/components/gallery/GalleryRoom.vue'
import { GRAYBOX, PALETTE } from '@/look'

// 나머지 값과 이벤트는 GalleryRoom 으로 그대로 넘긴다
defineOptions({ inheritAttrs: false })
defineProps({
  gray: Boolean,   // 회색 모드 (?look=gray)
})
</script>

<style scoped>
</style>
