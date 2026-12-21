<template>
  <ExhibitionNotice
    v-if="!exhibition"
    :error="store.loadError"
    @retry="loadExhibition"
  />
  <main
    v-else
    class="gallery"
    :style="{ '--covered-right': `${coveredPx.right}px`, '--covered-bottom': `${coveredPx.bottom}px` }"
  >
    <!-- 톤 매핑 끔 // => 기본값(ACES)은 벽과 작품 색을 탁하게 바꾼다. 정한 색 그대로 보이게 -->
    <TresCanvas
      :clear-color="grayLook ? GRAYBOX.ceiling : PALETTE.ceiling"
      :dpr="[1, 2]"
      :tone-mapping="NoToneMapping"
    >
      <GalleryRoom
        :items="exhibition.items"
        :exhibition-id="exhibition.id"
        :focused-id="focusedId"
        :api-url="store.API_URL"
        :covered-area="coveredArea"
        :gray="grayLook"
        @select="selectArtwork"
      />
    </TresCanvas>

    <!-- 감상 오버레이: 작품 앞에 있을 때만 (점진적 공개) -->
    <Transition
      name="panel"
      @after-enter="measureCovered"
    >
      <ArtworkPanel
        v-if="focusedItem"
        ref="panelRef"
        class="artwork-panel"
        :item="focusedItem"
        :index="focusedIndex"
        :total="orderedItems.length"
        :exhibition-id="exhibition.id"
        @close="goHome"
      />
    </Transition>

    <!-- 아래 막대: 패널이 가리지 않은 영역의 아래 가운데 // => 작품 바로 밑이라 작품과 함께 보인다 -->
    <!-- 전체 보기: 감상 마치기 + › / 작품 앞: ‹ › -->
    <div class="overlay">
      <!-- 이전·다음 작품: 걸린 순서(감정 곡선)대로 옮겨 간다 -->
      <button
        v-if="focusedIndex > 0"
        class="step"
        aria-label="이전 작품"
        @click="moveStep(-1)"
      >
        ‹
      </button>
      <!-- 전체 보기의 주 행동. 작품 앞에서는 패널의 '감상 남기기'가 주 행동이라 숨긴다 -->
      <RouterLink
        v-if="!focusedItem"
        class="primary"
        :to="{ name: 'CardView', params: { id: route.params.id } }"
      >
        감상 마치기
      </RouterLink>
      <!-- 전체 보기에서도 '다음'은 보인다 // => 세로로 긴 휴대폰 화면은 옆 벽 작품이 안 보여서, 첫 작품부터 둘러볼 길이 필요하다 -->
      <button
        v-if="focusedIndex < orderedItems.length - 1"
        class="step"
        :aria-label="focusedIndex === -1 ? '첫 작품부터 보기' : '다음 작품'"
        @click="moveStep(1)"
      >
        ›
      </button>
    </div>
  </main>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { TresCanvas } from '@tresjs/core'
import { NoToneMapping } from 'three'
import { GRAYBOX, PALETTE } from '@/look'
import GalleryRoom from '@/components/gallery/GalleryRoom.vue'
import ArtworkPanel from '@/components/ArtworkPanel.vue'
import ExhibitionNotice from '@/components/ExhibitionNotice.vue'
import { useExhibitionStore } from '@/stores/exhibition'

const WIDE_SCREEN = '(min-width: 768px)'   // 이 폭부터 패널을 오른쪽에, 좁으면 아래에 둔다 (CSS 와 같은 값)

const route = useRoute()
const router = useRouter()
const store = useExhibitionStore()

// 지금 주소의 전시 (API 명세 ②). 아직 못 불러왔으면 null // => 스토어에 남은 다른 전시를 보여 주지 않게 id 를 확인한다
const exhibition = computed(() => {
  const stored = store.exhibition
  return stored && stored.id === Number(route.params.id) ? stored : null
})

const loadExhibition = function () {
  store.getExhibition(route.params.id)
}

// 회색 모드: 주소에 ?look=gray 를 붙이면 재질·색을 끄고 구도만 본다 (점검용) // => 바꾸면 새로고침해야 반영된다
const grayLook = route.query.look === 'gray'

// 지금 보는 작품 id. 주소의 ?artwork= 에서 시작한다 // => 작품 상세에 갔다가 뒤로 오면 보던 작품 앞으로 돌아온다
const focusedId = ref(Number(route.query.artwork) || null)

// 작품을 옮길 때마다 주소도 바꾼다. replace 라서 방문 기록은 쌓이지 않는다
watch(focusedId, id => {
  // 다른 쿼리(?look=gray)는 남기고 artwork 만 바꾼다
  const query = { ...route.query, artwork: id || undefined }
  router.replace({ query })
})

// 걸린 순서(position)대로 정렬한 작품 목록 // => 이전·다음 이동의 기준
const orderedItems = computed(() => {
  if (!exhibition.value) return []
  return [...exhibition.value.items].sort((a, b) => a.position - b.position)
})

// 지금 보는 작품이 몇 번째인지. 전체 보기면 -1
const focusedIndex = computed(() => {
  return orderedItems.value.findIndex(item => item.artwork.id === focusedId.value)
})

// 지금 보는 작품. 전체 보기면 null
const focusedItem = computed(() => {
  return orderedItems.value[focusedIndex.value] || null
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

// ------------------------------------------------------------
// 패널이 가리는 영역 // => 카메라가 작품을 가려지지 않은 쪽 가운데에 보이게 한다
// ------------------------------------------------------------

const panelRef = ref(null)
const coveredPx = ref({ right: 0, bottom: 0 })   // 픽셀 (화살표 버튼 위치에 쓴다)
let observer = null

// 3D 계산에는 화면 대비 비율(0~1)로 넘긴다
const coveredArea = computed(() => ({
  right: coveredPx.value.right / window.innerWidth,
  bottom: coveredPx.value.bottom / window.innerHeight,
}))

// 패널이 화면 오른쪽(넓은 화면) 또는 아래쪽(좁은 화면)을 얼마나 가리는지 잰다
const measureCovered = function () {
  const panel = panelRef.value && panelRef.value.$el
  if (!panel) {
    coveredPx.value = { right: 0, bottom: 0 }
    return
  }
  const rect = panel.getBoundingClientRect()
  if (window.matchMedia(WIDE_SCREEN).matches) {
    coveredPx.value = { right: window.innerWidth - rect.left, bottom: 0 }
  } else {
    coveredPx.value = { right: 0, bottom: window.innerHeight - rect.top }
  }
}

// 패널이 생기거나 사라지면 크기 감시 대상을 바꾼다 // => 해설 길이가 달라 패널 높이가 바뀌어도 다시 잰다
watch(panelRef, panel => {
  if (!observer) return
  observer.disconnect()
  if (panel) observer.observe(panel.$el)
  measureCovered()
}, { flush: 'post' })

onMounted(() => {
  loadExhibition()
  window.addEventListener('keydown', handleKeydown)
  window.addEventListener('resize', measureCovered)
  observer = new ResizeObserver(measureCovered)
})

onBeforeUnmount(() => {
  // 화면을 떠나면 감시를 멈춘다 // => 다른 화면에서 화살표 키가 엉뚱하게 동작하지 않게
  window.removeEventListener('keydown', handleKeydown)
  window.removeEventListener('resize', measureCovered)
  if (observer) observer.disconnect()
})
</script>

<style scoped>
.gallery {
  position: fixed;
  inset: 0;
  overflow: hidden;
}

/* 패널이 가리는 만큼 오른쪽·아래를 비워 두고, 남은 영역의 아래 가운데에 둔다 */
.overlay {
  position: absolute;
  left: 0;
  right: var(--covered-right);
  bottom: calc(var(--covered-bottom) + 24px);
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 12px;
  pointer-events: none;   /* 버튼 사이 빈 곳은 3D 클릭이 통과하게 */
}

.overlay > * {
  pointer-events: auto;
}

.primary {
  padding: 12px 28px;
  border-radius: 999px;
  border: none;
  font-size: 16px;
  text-decoration: none;
  background: var(--color-text);
  color: var(--color-bg);
}

/* 이전·다음: 작고 조용하게 // => 작품을 가리지 않고 아래에서 길만 알려 준다 */
.step {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  border: 1px solid var(--color-line);
  background: color-mix(in srgb, var(--color-surface) 85%, transparent);
  color: var(--color-text);
  font-size: 20px;
  line-height: 1;
}

/* 감상 패널: 좁은 화면은 아래에서 올라오는 시트 */
.artwork-panel {
  position: absolute;
  left: 12px;
  right: 12px;
  bottom: 12px;
  max-height: 55%;
}

/* 넓은 화면은 오른쪽 세로 카드 */
@media (min-width: 768px) {
  .artwork-panel {
    left: auto;
    right: 24px;
    top: 50%;
    bottom: auto;
    width: 360px;
    max-height: calc(100% - 48px);
    transform: translateY(-50%);
  }
}

/* 패널 등장·퇴장: 살짝 떠오르며 나타난다 */
.panel-enter-active,
.panel-leave-active {
  transition: opacity 0.3s ease, translate 0.3s ease;
}

.panel-enter-from,
.panel-leave-to {
  opacity: 0;
  translate: 0 12px;
}
</style>
