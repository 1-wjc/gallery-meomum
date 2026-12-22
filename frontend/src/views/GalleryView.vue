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
    @dblclick="toggleZoom"
  >
    <GalleryCanvas
      v-if="exhibition"
      :items="exhibition.items"
      :exhibition-id="exhibition.id"
      :focused-id="isOpen ? focusedId : null"
      :api-url="store.API_URL"
      :covered-area="coveredArea"
      :focus-view="focusView"
      :revealed-ids="revealedIds"
      :hide-focused-caption="showInfo && coveredPx.right === 0"
      v-model:zoomed="isZoomed"
      :gray="grayLook"
      @select="selectArtwork"
      @ready="isRoomReady = true"
      @loaded="saveFrame"
      @focus-edge="focusEdge = $event"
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

    <!-- 감상 오버레이: 작품 앞에 있을 때만 (점진적 공개) -->
    <!-- 처음 1분은 작품만 크게 보이고 아래에 이전·다음만 -> 1분이 지나면 해설 패널이 나오고 이전·다음은 그 아래로 -->
    <!-- key 가 바뀌면 묶음이 사라졌다가 새 자리에서 나타난다 (out-in) -->
    <Transition
      name="side"
      mode="out-in"
      @after-enter="measureCovered"
    >
      <!-- 크게 보기: 버튼은 '작게 보기' 하나만 -->
      <div
        v-if="isOpen && focusedItem && isZoomed"
        ref="sideRef"
        key="zoom"
        class="side bare"
      >
        <div class="links">
          <GlassPanel
            as="button"
            class="link"
            type="button"
            :radius="18"
            @click="isZoomed = false"
          >
            작게 보기
          </GlassPanel>
        </div>
        <ViewerCount
          :key="`beat-${focusedId}`"
          quiet
          :exhibition-id="exhibition.id"
          :artwork-id="focusedId"
        />
      </div>
      <div
        v-else-if="isOpen && focusedItem"
        ref="sideRef"
        :key="showInfo ? 'info' : 'bare'"
        class="side"
        :class="{ bare: !showInfo }"
        :style="sideStyle"
      >
        <ArtworkPanel
          v-if="showInfo"
          class="artwork-panel"
          :item="focusedItem"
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

        <template v-if="!showInfo">
          <!-- 처음 1분: 해설이 나오기까지 남은 시간을 숫자 없이 가는 선으로 -->
          <!-- 전에 보다 만 작품이면 그만큼 차오른 데서 이어 간다 (음수 지연) -->
          <div
            :key="`look-${focusedId}`"
            class="first-look"
            :style="{ animationDuration: `${firstLookMs}ms`, animationDelay: `-${lookShown}ms` }"
            aria-hidden="true"
          />
          <div class="links">
            <GlassPanel
              as="button"
              class="link"
              type="button"
              :radius="18"
              @click="goHome"
            >
              돌아가기
            </GlassPanel>
          </div>
          <!-- 해설 패널이 없는 동안에도 관람 신호는 보낸다 (숫자는 숨김) -->
          <ViewerCount
            :key="`beat-${focusedId}`"
            quiet
            :exhibition-id="exhibition.id"
            :artwork-id="focusedId"
          />
        </template>

        <!-- 다가가 보는 법. 한 번 다가가 보면 이 탭에서는 다시 띄우지 않는다 -->
        <p
          v-if="!zoomHintSeen"
          class="zoom-hint"
        >
          {{ ZOOM_HINT }}
        </p>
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
import ViewerCount from '@/components/ViewerCount.vue'
import { useExhibitionStore } from '@/stores/exhibition'

// 3D 코드는 무거워서 따로 받는다 // => 그동안에도 뼈대가 바로 보인다
const GalleryCanvas = defineAsyncComponent(() => import('@/components/gallery/GalleryCanvas.vue'))

// 이전·다음 버튼
const MOVES = [
  { step: -1, label: '이전 작품', path: 'M15 5l-7 7 7 7' },
  { step: 1, label: '다음 작품', path: 'M9 5l7 7-7 7' },
]

const FIRST_LOOK_SECONDS = 60   // 작품만 보는 시간 // => 제목·해설을 읽기 전에 작품을 먼저 보게 한다 (선입견 없이)
const DOUBLE_PICK_MS = 600     // 더블클릭으로 볼 두 번 누름 사이의 최대 간격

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

// ------------------------------------------------------------
// 처음 1분은 작품만 // => 지나면 해설 패널이 나온다. 한 번 본 작품은 다시 와도 바로 나온다
// ------------------------------------------------------------

// 시연할 때는 짧게 // => 주소의 ?first=5 (초), 없으면 frontend/.env.local 의 VITE_FIRST_LOOK_SECONDS, 둘 다 없으면 60초
const firstLookMs = (Number(route.query.first) || Number(import.meta.env.VITE_FIRST_LOOK_SECONDS) || FIRST_LOOK_SECONDS) * 1000

// 작품을 얼마나 크게 볼지 (3D 카메라 거리) // => fill: 가려지지 않은 화면에서 액자가 차지할 비율, min: 벽에서 가장 가까운 거리(m)
const FOCUS_VIEWS = {
  info: { fill: 0.75, min: 1.5 },   // 해설 패널 옆
  bare: { fill: 0.88, min: 0.9 },   // 처음 1분: 작품만
}

// 확대 중: 휠·두 손가락·더블클릭으로 작품에 더 다가가면 버튼을 치운다 // => 원래 크기로 돌아오면 다시 나온다 (3D 가 알려 준다)
const isZoomed = ref(false)
// 다가가 보는 법 안내 // => 터치 기기는 휠이 없으니 손가락으로
const ZOOM_HINT = window.matchMedia('(pointer: coarse)').matches
  ? '확대해보세요'
  : '스크롤하면 작품에 다가가요'
const ZOOM_HINT_KEY = 'zoom-hint-seen'
const zoomHintSeen = ref(sessionStorage.getItem(ZOOM_HINT_KEY) === '1')
const zoomBase = ref('bare')  // 확대를 시작한 자리 // => 그 크기에서 이어서 다가가 튀지 않는다
watch(isZoomed, zoomed => {
  if (zoomed) {
    zoomBase.value = isFirstLooked.value ? 'info' : 'bare'
    zoomHintSeen.value = true
    sessionStorage.setItem(ZOOM_HINT_KEY, '1')
  } else if (lookingKey) lookShown.value = lookedBefore.value + Date.now() - lookStartedAt   // 다가가 있던 동안도 본 시간이다
})
let firstLookTimer = null
let lookStartedAt = 0         // 지금 작품의 처음 1분을 재기 시작한 시각
let lookingKey = null         // 그 작품 { exhibitionId, artworkId } // => 옮겨 갈 때 본 만큼 적어 둔다
const lookedBefore = ref(0)   // 지금 작품을 전에 본 시간(ms)
const lookShown = ref(0)      // 가는 선이 다시 나타날 때 채워 둘 시간(ms) // => 다가가 보느라 선이 사라졌다 돌아와도 이어서 차오른다

const isFirstLooked = computed(() => {
  return focusedId.value !== null && store.firstLookTime(exhibition.value?.id, focusedId.value) >= firstLookMs
})

const showInfo = computed(() => isFirstLooked.value && !isZoomed.value)

// 처음 1분을 다 본 작품 // => 캡션 판에 글자가 보인다. 아직이면 빈 판
const revealedIds = computed(() => {
  if (!exhibition.value) return []
  return orderedItems.value
    .map(item => item.artwork.id)
    .filter(id => store.firstLookTime(exhibition.value.id, id) >= firstLookMs)
})

const focusView = computed(() => {
  if (isZoomed.value) return FOCUS_VIEWS[zoomBase.value]
  return showInfo.value ? FOCUS_VIEWS.info : FOCUS_VIEWS.bare
})

// 재던 작품에서 본 시간을 스토어에 더한다 // => 보다가 옮겨 갔다 돌아오면 이어서 잰다
const saveLookTime = function () {
  clearTimeout(firstLookTimer)
  if (!lookingKey) return
  store.addFirstLookTime(lookingKey.exhibitionId, lookingKey.artworkId, Date.now() - lookStartedAt)
  lookingKey = null
}

// 작품 앞에 서면 처음 1분을 잰다 // => 머문 시간은 화면에 보이지 않고 여기서만 센다
watch([focusedId, isOpen], () => {
  saveLookTime()
  isZoomed.value = false
  if (!isOpen.value || !focusedItem.value || isFirstLooked.value) return
  const exhibitionId = exhibition.value.id
  const artworkId = focusedId.value
  lookedBefore.value = store.firstLookTime(exhibitionId, artworkId)
  lookShown.value = lookedBefore.value
  lookStartedAt = Date.now()
  lookingKey = { exhibitionId, artworkId }
  firstLookTimer = setTimeout(saveLookTime, firstLookMs - lookedBefore.value)
})

let lastPick = { id: null, at: 0 }   // 마지막으로 누른 작품과 시각 // => 더블클릭이 작품 위였는지 가린다

const selectArtwork = function (id) {
  lastPick = { id, at: Date.now() }
  focusedId.value = id
}

// 보고 있는 작품을 더블클릭하면 다가가거나 원래대로 돌아온다 (처음 1분에도)
// => 3D 작품을 누르면 select 가 먼저 온다. 그 작품이 방금 눌렸을 때만 받아 패널·빈 벽의 더블클릭은 무시한다
const toggleZoom = function () {
  if (!focusedItem.value) return
  if (lastPick.id !== focusedId.value || Date.now() - lastPick.at > DOUBLE_PICK_MS) return
  isZoomed.value = !isZoomed.value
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

// 처음 1분을 건너뛰고 해설을 바로 보인다 (I 키) // => 시연할 때 1분을 기다리지 않게. 화면에는 알리지 않는다
const revealNow = function () {
  if (!focusedItem.value || isFirstLooked.value) return
  clearTimeout(firstLookTimer)
  lookingKey = null
  store.addFirstLookTime(exhibition.value.id, focusedId.value, firstLookMs)
}

// 키보드: Esc 돌아가기, ← → 이전·다음, I 해설 바로 보기 // => 마우스 없이도 감상할 수 있게
const handleKeydown = function (event) {
  if (!isOpen.value) return
  if (event.key === 'Escape' && isZoomed.value) isZoomed.value = false   // 크게 보던 중이면 먼저 원래대로
  else if (event.key === 'Escape') goHome()
  else if (event.key === 'ArrowLeft') moveStep(-1)
  else if (event.key === 'ArrowRight') moveStep(1)
  else if (event.code === 'KeyI') revealNow()   // 글자 대신 자리로 본다 // => 한글 입력 상태(ㅑ)에서도 된다
}

// ------------------------------------------------------------
// 패널이 차지하는 자리 // => 카메라가 작품이 패널에 가리지 않는 거리에 선다
// ------------------------------------------------------------

const SIDE_GAP = 240      // 작품 오른쪽 끝과 해설 패널 사이(px)
const SIDE_MARGIN = 24   // 해설 패널과 화면 오른쪽 끝 사이(px)

const sideRef = ref(null)   // 해설 패널과 이전·다음 묶음
const coveredPx = ref({ right: 0, bottom: 0 })   // 픽셀
const focusEdge = ref(0)    // 작품 오른쪽 끝의 화면 위치(px). 3D 가 알려 준다
const sideWidth = ref(0)
const viewWidth = ref(window.innerWidth)

// 넓은 화면: 작품은 화면 가운데 그대로, 해설 패널은 작품 바로 오른쪽에 // => 화면 끝을 넘으면 끝에 붙인다
const sideStyle = computed(() => {
  if (!showInfo.value || coveredPx.value.right === 0 || !focusEdge.value) return null
  const left = Math.min(focusEdge.value + SIDE_GAP, viewWidth.value - sideWidth.value - SIDE_MARGIN)
  return { left: `${Math.round(left)}px`, right: 'auto' }
})
let observer = null

// 3D 계산에는 화면 대비 비율(0~1)로 넘긴다
const coveredArea = computed(() => ({
  right: coveredPx.value.right / window.innerWidth,
  bottom: coveredPx.value.bottom / window.innerHeight,
}))

// 패널이 화면 오른쪽(넓은 화면) 또는 아래쪽(좁은 화면)을 얼마나 가리는지 잰다
const measureCovered = function () {
  viewWidth.value = window.innerWidth
  if (isZoomed.value) return   // 확대하는 동안은 패널 자리를 그대로 둔다 // => 버튼이 사라져도 작품이 옮겨 가지 않는다
  if (!sideRef.value) {
    coveredPx.value = { right: 0, bottom: 0 }
    return
  }
  const rect = sideRef.value.getBoundingClientRect()
  // 넓은 화면은 작품 양옆에 패널 너비만큼 비워 둔다 (작품은 가운데). 해설 패널이 없으면 아래 버튼 줄만큼만 가린다
  if (showInfo.value && window.matchMedia(WIDE_SCREEN).matches) {
    sideWidth.value = rect.width
    coveredPx.value = { right: rect.width + SIDE_GAP + SIDE_MARGIN, bottom: 0 }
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
  saveLookTime()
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

/* 해설이 나오기까지 남은 시간: 1분 동안 왼쪽부터 차오르는 가는 선 */
.first-look {
  flex-shrink: 0;
  width: 112px;
  height: 2px;
  border-radius: 1px;
  background: linear-gradient(var(--color-text), var(--color-text)) left / 0 100% no-repeat, var(--glass-line);
  animation: first-look linear forwards;
}

.zoom-hint {
  flex-shrink: 0;
  margin: 0;
  font-size: 13px;
  color: var(--color-text);
  opacity: 0.7;   /* 벽(어두운 베이지) 위에서도 읽히게 보조 글자색 대신 본문색을 흐리게 */
  pointer-events: none;
}

@keyframes first-look {
  to {
    background-size: 100% 100%, auto;
  }
}

.links {
  display: flex;
  gap: 8px;
}

.link {
  padding: 8px 16px;
  border: none;
  font-size: 14px;
  color: var(--color-text);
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

/* 작품만 볼 때: 화면 아래 가운데에 이전·다음과 작은 버튼만 (화면 폭과 관계없이) */
.side.bare {
  left: 0;
  right: 0;
  top: auto;
  bottom: 24px;
  width: auto;
  gap: 14px;
  transform: none;
}

/* 등장·퇴장: 살짝 떠오르며 나타난다 */
/* => 투명도는 유리마다 따로 바꾼다. 묶음에 걸면 그동안 유리가 뒤를 비추지 못한다 */
.side-enter-active,
.side-leave-active,
.side-enter-active .artwork-panel,
.side-leave-active .artwork-panel,
.side-enter-active .step,
.side-leave-active .step,
.side-enter-active .link,
.side-leave-active .link,
.side-enter-active .zoom-hint,
.side-leave-active .zoom-hint {
  transition: opacity 0.3s ease, translate 0.3s ease;
}

.side-enter-from,
.side-leave-to {
  translate: 0 12px;
}

.side-enter-from .artwork-panel,
.side-leave-to .artwork-panel,
.side-enter-from .step,
.side-leave-to .step,
.side-enter-from .link,
.side-leave-to .link,
.side-enter-from .zoom-hint,
.side-leave-to .zoom-hint {
  opacity: 0;
}
</style>
