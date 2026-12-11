<template>
  <main class="gallery">
    <!-- 톤 매핑 끔 // => 기본값(ACES)은 벽과 작품 색을 탁하게 바꾼다. 정한 색 그대로 보이게 -->
    <TresCanvas
      clear-color="#f4f3f0"
      :dpr="[1, 2]"
      :tone-mapping="NoToneMapping"
    >
      <GalleryRoom
        :items="exhibition.items"
        :focused-id="focusedId"
        :api-url="store.API_URL"
        @select="selectArtwork"
      />
    </TresCanvas>

    <div class="overlay">
      <button
        v-if="focusedId"
        class="secondary"
        @click="focusedId = null"
      >
        돌아가기
      </button>
      <RouterLink
        class="primary"
        :to="{ name: 'CardView', params: { id: route.params.id } }"
      >
        감상 마치기
      </RouterLink>
    </div>
  </main>
</template>

<script setup>
import { ref } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { TresCanvas } from '@tresjs/core'
import { NoToneMapping } from 'three'
import GalleryRoom from '@/components/gallery/GalleryRoom.vue'
import { useExhibitionStore } from '@/stores/exhibition'
import { MOCK_EXHIBITION } from '@/mocks/exhibition'

const route = useRoute()
const store = useExhibitionStore()

// 임시 데이터: API 명세 ②와 같은 모양의 전시 // => 백엔드 연동(4.8) 때 store.exhibition 으로 바꾼다
const exhibition = MOCK_EXHIBITION

const focusedId = ref(null)

const selectArtwork = function (id) {
  focusedId.value = id
}
</script>

<style scoped>
.gallery {
  position: fixed;
  inset: 0;
}

.overlay {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 32px;
  display: flex;
  justify-content: center;
  gap: 12px;
  pointer-events: none;   /* 버튼 사이 빈 곳은 3D 클릭이 통과하게 */
}

.overlay > * {
  pointer-events: auto;
}

.primary,
.secondary {
  padding: 12px 28px;
  border-radius: 999px;
  border: none;
  font-size: 16px;
  text-decoration: none;
}

.primary {
  background: var(--color-text);
  color: var(--color-bg);
}

.secondary {
  background: rgba(255, 255, 255, 0.85);
  color: var(--color-text);
  border: 1px solid var(--color-line);
}
</style>
