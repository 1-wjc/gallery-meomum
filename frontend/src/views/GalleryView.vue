<template>
  <main class="gallery">
    <TresCanvas
      clear-color="#f4f3f0"
      :dpr="[1, 2]"
    >
      <GalleryRoom
        :artworks="artworks"
        :focused-id="focusedId"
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
import GalleryRoom from '@/components/gallery/GalleryRoom.vue'
import { useExhibitionStore } from '@/stores/exhibition'

const route = useRoute()
const store = useExhibitionStore()

// 임시 데이터: 3D 검증(WBS 4.2)용 작품 1점 // => 백엔드 연동(4.8) 때 store.exhibition.items 로 바꾼다
// 반 고흐, Wheat Field with Cypresses (1889), Met 436535, 퍼블릭 도메인
const artworks = [
  {
    id: 1,
    title: 'Wheat Field with Cypresses',
    imageUrl: `${store.API_URL}/media/artworks/sample.jpg`,
    position: [0, 1.6, -3.97],   // 안쪽 벽(z=-4)에서 살짝 앞, 눈높이
  },
]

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
