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

    <!-- 이전·다음 작품: 걸린 순서(감정 곡선)대로 옮겨 간다 -->
    <!-- 전체 보기에서도 '다음'은 보인다 // => 세로로 긴 휴대폰 화면은 옆 벽 작품이 안 보여서, 첫 작품부터 둘러볼 길이 필요하다 -->
    <button
      v-if="focusedIndex > 0"
      class="step step-prev"
      aria-label="이전 작품"
      @click="moveStep(-1)"
    >
      ‹
    </button>
    <button
      v-if="focusedIndex < orderedItems.length - 1"
      class="step step-next"
      :aria-label="focusedIndex === -1 ? '첫 작품부터 보기' : '다음 작품'"
      @click="moveStep(1)"
    >
      ›
    </button>

    <div class="overlay">
      <button
        v-if="focusedId"
        class="secondary"
        @click="goHome"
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
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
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

// 걸린 순서(position)대로 정렬한 작품 목록 // => 이전·다음 이동의 기준
const orderedItems = computed(() => {
  return [...exhibition.items].sort((a, b) => a.position - b.position)
})

// 지금 보는 작품이 몇 번째인지. 전체 보기면 -1
const focusedIndex = computed(() => {
  return orderedItems.value.findIndex(item => item.artwork.id === focusedId.value)
})

const selectArtwork = function (id) {
  focusedId.value = id
}

const goHome = function () {
  focusedId.value = null
}

// step 이 1이면 다음, -1이면 이전 작품으로. 전체 보기에서는 첫 작품부터 시작한다
const moveStep = function (step) {
  const next = focusedIndex.value === -1 ? 0 : focusedIndex.value + step
  if (next < 0 || next >= orderedItems.value.length) return
  focusedId.value = orderedItems.value[next].artwork.id
}

// 키보드: Esc 돌아가기, ← → 이전·다음 // => 마우스 없이도 감상할 수 있게
const handleKeydown = function (event) {
  if (event.key === 'Escape') goHome()
  else if (event.key === 'ArrowLeft') moveStep(-1)
  else if (event.key === 'ArrowRight') moveStep(1)
}

onMounted(() => {
  window.addEventListener('keydown', handleKeydown)
})

onBeforeUnmount(() => {
  // 화면을 떠나면 키보드 감시를 멈춘다 // => 다른 화면에서 화살표 키가 엉뚱하게 동작하지 않게
  window.removeEventListener('keydown', handleKeydown)
})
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

/* 이전·다음: 화면 양옆 가운데, 손가락으로 누르기 쉬운 크기 */
.step {
  position: absolute;
  top: 50%;
  transform: translateY(-50%);
  width: 48px;
  height: 48px;
  border-radius: 50%;
  border: 1px solid var(--color-line);
  background: rgba(255, 255, 255, 0.85);
  color: var(--color-text);
  font-size: 28px;
  line-height: 1;
  cursor: pointer;
}

.step-prev {
  left: 16px;
}

.step-next {
  right: 16px;
}
</style>
