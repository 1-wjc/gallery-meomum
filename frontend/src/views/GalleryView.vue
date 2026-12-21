<template>
  <!-- 불러오지 못했을 때만 안내 문구. 불러오는 동안은 아래 뼈대가 보인다 -->
  <ExhibitionNotice
    v-if="!exhibition && store.loadError"
    :error="store.loadError"
    @retry="loadExhibition"
  />
  <main
    v-else
    class="gallery"
  >
    <GalleryCanvas
      v-if="exhibition"
      :items="exhibition.items"
      :exhibition-id="exhibition.id"
      :focused-id="isOpen ? focusedId : null"
      :api-url="store.API_URL"
      :covered-area="coveredArea"
      :gray="grayLook"
      @select="selectArtwork"
      @ready="isRoomReady = true"
      @loaded="saveFrame"
    />

    <!-- 전시실 뼈대: 방과 그림이 다 준비되면 걷히면서 액자에 그림이 채워진다 -->
    <GallerySkeleton
      v-if="!isOpen"
      message="작품을 걸고 있어요"
      :frame-sizes="frameSizes"
      :revealing="isReady"
      :quick="focusedId !== null"
      @revealed="isOpen = true"
    />

    <!-- 감상 오버레이: 작품 앞에 있을 때만 (점진적 공개). 해설 패널과 그 아래 이전·다음 -->
    <Transition
      name="side"
      @after-enter="measureCovered"
    >
      <div
        v-if="isOpen && focusedItem"
        ref="sideRef"
        class="side"
      >
        <ArtworkPanel
          class="artwork-panel"
          :item="focusedItem"
          :index="focusedIndex"
          :total="orderedItems.length"
          :exhibition-id="exhibition.id"
          @close="goHome"
        />
        <!-- 걸린 순서(감정 곡선)대로 옮겨 간다. 처음과 끝에서는 흐리게만 한다 // => 버튼 자리가 바뀌지 않아 이어서 누르기 쉽다 -->
        <nav
          class="steps"
          aria-label="작품 옮겨 가기"
        >
          <GlassPanel
            v-for="move in MOVES"
            :key="move.step"
            as="button"
            class="step"
            type="button"
            :radius="24"
            :aria-label="move.label"
            :disabled="!orderedItems[focusedIndex + move.step]"
            @click="moveStep(move.step)"
          >
            <svg
              class="arrow"
              viewBox="0 0 24 24"
              aria-hidden="true"
            >
              <path :d="move.path" />
            </svg>
          </GlassPanel>
        </nav>
      </div>
    </Transition>

    <!-- 전체 보기의 주 행동. 작품 앞에서는 패널의 '감상 남기기'가 주 행동이라 숨긴다 -->
    <div
      v-if="isOpen && !focusedItem"
      class="overlay"
    >
      <GlassPanel
        :as="RouterLink"
        class="primary"
        :radius="26"
        :to="{ name: 'CardView', params: { id: route.params.id } }"
      >
        감상 마치기
      </GlassPanel>
    </div>
  </main>
</template>

<script setup>
import { computed, defineAsyncComponent, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import ArtworkPanel from '@/components/ArtworkPanel.vue'
import GlassPanel from '@/components/GlassPanel.vue'
import ExhibitionNotice from '@/components/ExhibitionNotice.vue'
import GallerySkeleton from '@/components/GallerySkeleton.vue'
import { useExhibitionStore } from '@/stores/exhibition'

// 3D 코드는 무거워서 따로 받는다 // => 그동안에도 뼈대가 바로 보인다
const GalleryCanvas = defineAsyncComponent(() => import('@/components/gallery/GalleryCanvas.vue'))

// 이전·다음 버튼
const MOVES = [
  { step: -1, label: '이전 작품', path: 'M15 5l-7 7 7 7' },
  { step: 1, label: '다음 작품', path: 'M9 5l7 7-7 7' },
]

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

// ------------------------------------------------------------
// 전시실 열기: 방과 그림을 모두 받을 때까지 뼈대를 보여 준다
// ------------------------------------------------------------

const WAIT_MAX = 20000   // 이만큼(ms) 기다려도 안 끝나면 받은 것만으로 연다 // => 그림 1점이 멈춰도 갇히지 않게
const PAINT_WAIT = 150   // 다 받은 뒤 3D 가 첫 화면을 그릴 틈 (ms) // => 걷히는 움직임이 끊기지 않게

const isRoomReady = ref(false)
const hungCount = ref(0)       // 준비가 끝난 액자 수 (이미지를 못 받은 작품도 센다)
const frameSizes = ref({})     // 걸리는 순서 -> 액자 크기. 뼈대의 빈 액자를 실제 크기로 바꾼다
const isReady = ref(false)     // 뼈대를 걷기 시작해도 되는지
const isOpen = ref(false)      // 다 걷혀 감상할 수 있는지
let openTimer = null

const saveFrame = function ({ position, size }) {
  hungCount.value += 1
  if (size) frameSizes.value[position] = size
}

const allLoaded = computed(() => {
  return isRoomReady.value && exhibition.value !== null && hungCount.value >= exhibition.value.items.length
})

const reveal = function () {
  isReady.value = true
}

// 전시 정보를 받으면 기다리기 시작하고, 다 받으면 바로 연다
watch([exhibition, allLoaded], () => {
  clearTimeout(openTimer)
  if (!exhibition.value || isReady.value) return
  openTimer = setTimeout(reveal, allLoaded.value ? PAINT_WAIT : WAIT_MAX)
}, { immediate: true })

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
  if (!isOpen.value) return
  if (event.key === 'Escape') goHome()
  else if (event.key === 'ArrowLeft') moveStep(-1)
  else if (event.key === 'ArrowRight') moveStep(1)
}

// ------------------------------------------------------------
// 패널이 가리는 영역 // => 카메라가 작품을 가려지지 않은 쪽 가운데에 보이게 한다
// ------------------------------------------------------------

const sideRef = ref(null)   // 해설 패널과 이전·다음 묶음
const coveredPx = ref({ right: 0, bottom: 0 })   // 픽셀
let observer = null

// 3D 계산에는 화면 대비 비율(0~1)로 넘긴다
const coveredArea = computed(() => ({
  right: coveredPx.value.right / window.innerWidth,
  bottom: coveredPx.value.bottom / window.innerHeight,
}))

// 패널이 화면 오른쪽(넓은 화면) 또는 아래쪽(좁은 화면)을 얼마나 가리는지 잰다
const measureCovered = function () {
  if (!sideRef.value) {
    coveredPx.value = { right: 0, bottom: 0 }
    return
  }
  const rect = sideRef.value.getBoundingClientRect()
  if (window.matchMedia(WIDE_SCREEN).matches) {
    coveredPx.value = { right: window.innerWidth - rect.left, bottom: 0 }
  } else {
    coveredPx.value = { right: 0, bottom: window.innerHeight - rect.top }
  }
}

// 패널이 생기거나 사라지면 크기 감시 대상을 바꾼다 // => 해설 길이가 달라 패널 높이가 바뀌어도 다시 잰다
watch(sideRef, side => {
  if (!observer) return
  observer.disconnect()
  if (side) observer.observe(side)
  measureCovered()
}, { flush: 'post' })

onMounted(() => {
  loadExhibition()
  window.addEventListener('keydown', handleKeydown)
  window.addEventListener('resize', measureCovered)
  observer = new ResizeObserver(measureCovered)
})

onBeforeUnmount(() => {
  clearTimeout(openTimer)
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

/* 화면 아래 가운데 */
.overlay {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 24px;
  display: flex;
  justify-content: center;
  pointer-events: none;   /* 버튼 옆 빈 곳은 3D 클릭이 통과하게 */
}

.overlay > * {
  pointer-events: auto;
}

.primary {
  padding: 13px 32px;
  font-size: 16px;
  font-weight: 500;
  text-decoration: none;
  color: var(--color-text);
}

/* 해설 패널과 이전·다음 묶음: 좁은 화면은 아래에서 올라오는 시트 */
.side {
  position: absolute;
  left: 12px;
  right: 12px;
  bottom: 16px;
  max-height: 60%;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
  pointer-events: none;
}

.side > * {
  pointer-events: auto;
}

.artwork-panel {
  width: 100%;
  min-height: 0;   /* 화면이 낮으면 패널만 줄어 안에서 스크롤되고, 버튼은 그대로 남는다 */
}

.steps {
  display: flex;
  flex-shrink: 0;
  gap: 16px;
}

.step {
  width: 48px;
  height: 48px;
  display: grid;
  place-items: center;
  padding: 0;
  border: none;
  color: var(--color-text);
}

.step:disabled {
  cursor: default;
}

.step:disabled .arrow {
  opacity: 0.25;
}

.arrow {
  width: 20px;
  height: 20px;
  fill: none;
  stroke: currentColor;
  stroke-width: 2;
  stroke-linecap: round;
  stroke-linejoin: round;
}

/* 넓은 화면은 오른쪽 세로 카드 */
@media (min-width: 768px) {
  .side {
    left: auto;
    right: 24px;
    top: 50%;
    bottom: auto;
    width: 360px;
    max-height: calc(100% - 48px);
    gap: 24px;
    transform: translateY(-50%);
  }
}

/* 등장·퇴장: 살짝 떠오르며 나타난다 */
/* => 투명도는 유리마다 따로 바꾼다. 묶음에 걸면 그동안 유리가 뒤를 비추지 못한다 */
.side-enter-active,
.side-leave-active,
.side-enter-active .artwork-panel,
.side-leave-active .artwork-panel,
.side-enter-active .step,
.side-leave-active .step {
  transition: opacity 0.3s ease, translate 0.3s ease;
}

.side-enter-from,
.side-leave-to {
  translate: 0 12px;
}

.side-enter-from .artwork-panel,
.side-leave-to .artwork-panel,
.side-enter-from .step,
.side-leave-to .step {
  opacity: 0;
}
</style>
