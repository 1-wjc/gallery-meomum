<template>
  <!-- 생성 중: 곧 열릴 전시실의 뼈대. 전시실 화면(GalleryView)이 같은 뼈대를 이어받는다 -->
  <!-- 겹쳐서 서서히 바꾼다 // => 햇살 드는 복도가 뚝 끊기지 않고 전시실 뼈대로 이어진다 -->
  <Transition
    name="enter-gallery"
    :duration="800"
  >
    <main
      v-if="isLoading"
      class="waiting"
    >
      <GallerySkeleton dusk />
    </main>

    <!-- 스크롤 세 칸: 0 제목만 → 1 소개 문구 → 2 마음 입력 -->
    <main
      v-else
      class="page"
      :class="[`step-${step}`, { arrived }]"
      @touchstart.passive="onTouchStart"
      @touchend.passive="onTouchEnd"
    >
      <span
        v-for="index in STEPS"
        :key="index"
        class="stop"
        :style="{ top: `${(index - 1) * 100}svh` }"
        aria-hidden="true"
      />

      <div class="stage">
        <!-- 상단 메뉴: 스크롤을 다 내린 뒤에 나타난다 // => 처음에는 제목만 조용히 보인다 -->
        <NavBar
          v-if="arrived"
          glass
        />

        <!-- 배경: 블렌더로 만든 미술관 복도 (pipeline/blender/entrance_hall.py) -->
        <!-- 앞 아치 벽(front)을 뒤(back)보다 빨리 키운다 // => 스크롤하면 문을 지나 안으로 걸어 들어간다 -->
        <div
          class="hall"
          aria-hidden="true"
        >
          <picture
            v-for="layer in ['back', 'front']"
            :key="layer"
          >
            <source
              media="(max-aspect-ratio: 4/5)"
              :srcset="`/images/hall_tall_${layer}.webp`"
            >
            <img
              :class="layer"
              :src="`/images/hall_wide_${layer}.webp`"
              alt=""
            >
          </picture>
        </div>

        <form
          ref="content"
          class="entrance"
          :class="{ moving: hasMoved }"
          :style="{ transform: `translateY(${shift}px)` }"
          @submit.prevent="openExhibition"
        >
          <!-- 전시 생성에 실패해 이 화면으로 돌아왔을 때는 다시 쓰지 않는다 // => 안내 문구에 눈이 가도록 -->
          <h1 class="title">
            <TitleLogo :write="!errorMessage" />
          </h1>

          <GlassPanel
            class="intro"
            :radius="28"
          >
            <p>오늘의 마음을 한 줄로 적으면,<br>어울리는 작품 여섯 점으로 작은 전시실을 꾸려 드려요.</p>
          </GlassPanel>

          <!-- 키보드(Tab)로 들어오면 가려진 채로 두지 않고 입력 칸까지 내려 준다 -->
          <GlassPanel
            class="panel"
            :radius="36"
            @focusin="goTo(2)"
          >
            <div class="field">
              <label
                class="visually-hidden"
                for="mood"
              >
                오늘의 마음
              </label>
              <!-- v-model 대신 :value + @input // => 한글은 v-model 이 글자 조합이 끝나야 값을 바꿔서, 글자 수가 늦게 보인다 -->
              <input
                id="mood"
                class="input"
                type="text"
                :value="mood"
                :maxlength="MOOD_MAX"
                placeholder="예: 오늘은 아무 말도 하고 싶지 않다"
                autocomplete="off"
                @input="mood = $event.target.value"
              >
              <div class="field-foot">
                <p class="note">
                  적은 문장은 저장하지 않아요
                </p>
                <p class="count">
                  {{ moodLength }} / {{ MOOD_MAX }}
                </p>
              </div>
            </div>

            <EmotionCards
              :selected="mood"
              @select="sentence => mood = sentence"
            />

            <!-- 실패 안내: 일상 언어 + 미리 준비한 전시로 가는 길 -->
            <div
              v-if="errorMessage"
              class="error"
              role="alert"
            >
              <p>{{ errorMessage }}</p>
              <RouterLink
                v-if="demoExhibitionId"
                :to="{ name: 'GalleryView', params: { id: demoExhibitionId } }"
              >
                미리 준비한 전시 보기
              </RouterLink>
            </div>

            <button
              class="primary"
              type="submit"
              :disabled="!canOpen"
            >
              전시 열기
            </button>
          </GlassPanel>
        </form>

        <button
          v-if="step < STEPS - 1"
          class="next"
          type="button"
          @click="goTo(step + 1)"
        >
          아래로 스크롤하세요
          <svg
            viewBox="0 0 24 24"
            aria-hidden="true"
          >
            <path d="M5 9l7 7 7-7" />
          </svg>
        </button>
      </div>
    </main>
  </Transition>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import EmotionCards from '@/components/EmotionCards.vue'
import GallerySkeleton from '@/components/GallerySkeleton.vue'
import GlassPanel from '@/components/GlassPanel.vue'
import NavBar from '@/components/NavBar.vue'
import TitleLogo from '@/components/TitleLogo.vue'
import { useExhibitionStore } from '@/stores/exhibition'

const MOOD_MAX = 100   // 마음 한 줄 최대 글자 수 (API 명세 ①: 1~100자)
const WHEEL_REST = 900   // 휠로 한 칸 옮긴 뒤 다음 칸까지 쉬는 시간(ms) // => 한 번에 두 칸씩 넘어가지 않게
const SWIPE = 40         // 이만큼(px) 밀면 한 칸을 옮긴다 // => 그보다 짧으면 누르기로 본다
const SNAP_HEIGHT = 620  // 화면이 이보다 낮으면 한 칸씩 멈추지 않는다 (아래 CSS 의 min-height 와 같은 값)
const STEPS = 3        // 스크롤 칸 수: 제목, 소개 문구, 마음 입력

const router = useRouter()
const store = useExhibitionStore()

// 마음 한 줄. 이 화면 안에만 두고 스토어·주소·로그에 남기지 않는다
const mood = ref('')
const isLoading = ref(false)
const errorMessage = ref('')
const demoExhibitionId = ref(null)

const moodLength = computed(() => mood.value.trim().length)
const canOpen = computed(() => moodLength.value >= 1 && moodLength.value <= MOOD_MAX && !isLoading.value)

// ------------------------------------------------------------
// 스크롤 세 칸
// ------------------------------------------------------------

const step = ref(0)          // 지금 보이는 칸
const arrived = ref(false)   // 마지막 칸에 닿았는지 // => 닿으면 페이지를 한 칸으로 줄여 위로 돌아가지 않게 고정한다
const content = ref(null)    // 제목·소개·입력을 담은 폼
const hasMoved = ref(false)   // 한 번이라도 칸을 옮겼는지 // => 처음 자리를 잡을 때는 움직임을 보이지 않는다 (제목이 떨어지는 것처럼 보인다)
const shift = ref(0)         // 지금 보이는 것만 화면 가운데에 오도록 폼을 내리는 거리 (px)

const scrollRange = () => document.documentElement.scrollHeight - window.innerHeight

const updateStep = function () {
  if (isLoading.value || arrived.value || scrollRange() <= 0) return
  step.value = Math.round(window.scrollY / scrollRange() * (STEPS - 1))
  if (step.value === STEPS - 1) arrived.value = true
}

const goTo = function (index) {
  if (arrived.value) return
  const calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  window.scrollTo({ top: scrollRange() * index / (STEPS - 1), behavior: calm ? 'instant' : 'smooth' })
}

// 한 칸씩 멈추는 상태인지 // => 마지막 칸에 닿았거나, 화면이 낮아 내용이 길면 평소처럼 스크롤한다
const isStepping = () => !isLoading.value && !arrived.value && window.innerHeight >= SNAP_HEIGHT

// 방향(1 아래, -1 위)을 받아 한 칸 옮긴다
const move = function (direction) {
  goTo(Math.min(STEPS - 1, Math.max(0, step.value + direction)))
}

// 마우스 휠·트랙패드: 조금만 굴려도 한 칸을 옮긴다
// => 브라우저에 맡기면 반 칸(화면 절반) 넘게 굴려야 다음 칸으로 가고, 덜 굴리면 제자리로 돌아온다
let movedAt = 0       // 마지막으로 칸을 옮긴 시각
let wheeledAt = 0     // 마지막 휠 신호의 시각과 세기
let wheeledBy = 0

const onWheel = function (event) {
  if (event.ctrlKey || !isStepping()) return   // Ctrl+휠은 확대·축소
  event.preventDefault()
  const now = performance.now()
  const strength = Math.abs(event.deltaY)
  // 트랙패드는 손을 떼도 점점 약해지는 신호가 이어진다 -> 새로 굴린 것으로 치지 않는다
  const isInertia = now - wheeledAt < 80 && strength <= wheeledBy
  wheeledAt = now
  wheeledBy = strength
  if (!event.deltaY || isInertia || now - movedAt < WHEEL_REST) return
  movedAt = now
  move(Math.sign(event.deltaY))
}

// 손가락으로 밀기: 짧게 밀어도 한 칸을 옮긴다 (이 동안 브라우저의 스크롤은 CSS touch-action 으로 끈다)
let touchedAt = 0   // 손가락을 댄 높이 (px)

const onTouchStart = function (event) {
  touchedAt = event.touches[0].clientY
}

const onTouchEnd = function (event) {
  const distance = touchedAt - event.changedTouches[0].clientY
  if (event.touches.length || !isStepping() || Math.abs(distance) < SWIPE) return
  move(Math.sign(distance))
}

// 폼은 세 덩어리를 모두 품은 채 가운데에 있다 -> 아직 안 보이는 덩어리 높이의 절반만큼 내리면 보이는 것이 가운데에 온다
const updateShift = function () {
  if (!content.value) return
  const last = content.value.children[step.value]
  shift.value = (content.value.offsetHeight - last.offsetTop - last.offsetHeight) / 2
}

const observer = new ResizeObserver(updateShift)
watch(step, () => {
  hasMoved.value = true
  updateShift()
})
// 생성 중에는 폼이 사라졌다가 실패하면 다시 생긴다 -> 생길 때마다 크기를 지켜본다
watch(content, form => {
  observer.disconnect()
  if (form) observer.observe(form)
})

onMounted(() => {
  // 새로고침하면 늘 제목부터 // => 브라우저가 예전 스크롤 자리로 되돌리지 않게 한다
  history.scrollRestoration = 'manual'
  window.scrollTo(0, 0)
  document.documentElement.classList.add('entrance-scroll')
  window.addEventListener('scroll', updateStep, { passive: true })
  window.addEventListener('wheel', onWheel, { passive: false })   // preventDefault 를 쓰려면 passive 를 꺼야 한다
})

onBeforeUnmount(() => {
  history.scrollRestoration = 'auto'
  document.documentElement.classList.remove('entrance-scroll')
  window.removeEventListener('scroll', updateStep)
  window.removeEventListener('wheel', onWheel)
  observer.disconnect()
})

// ------------------------------------------------------------
// 전시 열기
// ------------------------------------------------------------

// 실패 응답 코드 -> 안내 문구
const errorMessageFor = function (status) {
  if (status === 429) return '전시를 너무 자주 열었어요. 잠시 쉬었다가 다시 열어 주세요.'
  return '전시를 꾸리지 못했어요. 잠시 후 다시 열어 주세요.'
}

const openExhibition = function () {
  if (!canOpen.value) return
  isLoading.value = true
  errorMessage.value = ''
  demoExhibitionId.value = null

  // 전시를 만드는 동안 3D 코드를 미리 받아 둔다 // => 실패해도 들어갈 때 다시 받는다
  import('@/components/gallery/GalleryCanvas.vue').catch(() => {})

  store.createExhibition(mood.value.trim())
    .then(exhibition => {
      router.push({ name: 'GalleryView', params: { id: exhibition.id } })
    })
    .catch(err => {
      // 에러 내용에 입력 문장이 섞일 수 있어 콘솔에 통째로 찍지 않는다
      const response = err.response || {}
      errorMessage.value = errorMessageFor(response.status)
      demoExhibitionId.value = response.data ? response.data.demo_exhibition_id : null
      isLoading.value = false
    })
}
</script>

<style>
/* 이 화면에서만 스크롤이 한 칸씩 멈춘다 (화면이 낮으면 내용이 잘릴 수 있어 끈다) */
@media (min-height: 620px) {
  .entrance-scroll {
    scroll-snap-type: y mandatory;
    scrollbar-width: none;   /* 마지막 칸에서 스크롤 막대가 사라지며 화면이 옆으로 밀리지 않게 처음부터 숨긴다 */
  }
}

/* 휴대폰에서 위로 끌어 올릴 때 새로고침되지 않게 */
.entrance-scroll {
  overscroll-behavior-y: none;
}
</style>

<style scoped>
.waiting {
  position: relative;
  z-index: 1;
}

.enter-gallery-enter-active.waiting,
.enter-gallery-leave-active.waiting {
  transition: opacity 0.8s ease;
}

.enter-gallery-enter-from.waiting,
.enter-gallery-leave-to.waiting {
  opacity: 0;
}

.page {
  --ease: cubic-bezier(0.3, 0.1, 0.2, 1);
  position: relative;
  min-height: 300svh;   /* 스크롤 세 칸 */
  font-family: var(--font-family-entrance);
}

/* 마지막 칸에 닿으면 페이지를 화면 하나로 줄인다. 무대는 붙어 있던 그대로라 눈에는 달라지지 않는다 */
.page.arrived {
  min-height: 100svh;
}

/* 한 칸씩 넘기는 동안에는 손가락 밀기를 onTouchEnd 가 맡는다. 두 손가락 확대는 그대로 된다 */
@media (min-height: 620px) {
  .page:not(.arrived) {
    touch-action: pinch-zoom;
  }
}

.arrived .stop {
  display: none;
}

.stop {
  position: absolute;
  width: 1px;
  height: 100svh;
  scroll-snap-align: start;
  scroll-snap-stop: always;   /* 세게 굴려도 한 칸씩 */
}

/* 스크롤하는 동안 화면에 붙어 있는 무대 */
.stage {
  position: sticky;
  top: 0;
  min-height: 100svh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  overflow: hidden;
}

/* 미술관 복도 */
.hall {
  position: absolute;
  inset: 0;
  overflow: hidden;
  opacity: 0;
  transition: opacity 1.4s var(--ease);
}

/* 소실점(문 안쪽 끝, 눈높이)을 화면의 같은 자리에 두고 그 점을 중심으로 키운다 */
/* => 62.4%, 60% 는 entrance_hall.py 가 렌더링하며 알려 주는 [소실점] 값 */
.hall img {
  --eye: 62.4%;
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: 50% var(--eye);
  transform-origin: 50% var(--eye);
  transition: transform 2.4s var(--ease);
}

@media (max-aspect-ratio: 4/5) {
  .hall img {
    --eye: 60%;
  }
}

.step-1 .hall,
.step-2 .hall {
  opacity: 1;
}

/* 문 앞에 선다 */
.step-1 .back {
  transform: scale(1.04);
}

.step-1 .front {
  transform: scale(1.1);
}

/* 문을 지나 첫 방에 들어선다 */
/* => translateY 로 조금 올려다본다. 아치 꼭대기가 제목 아래로 내려가 글자와 겹치지 않는다 */
.step-2 .back {
  transform: translateY(7%) scale(1.2);
}

.step-2 .front {
  transform: translateY(7%) scale(2.6);
}

@media (max-aspect-ratio: 4/5) {
  .step-2 .back {
    transform: translateY(6%) scale(1.4);
  }
}

.entrance {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 24px;
  width: 100%;
  max-width: 640px;
}

.entrance.moving {
  transition: transform 1s var(--ease), translate 1s var(--ease);
}

/* 문 앞에서는 앞 문과 안쪽 아치 사이의 빈 벽에 제목이 오도록 올린다 */
.step-1 .entrance {
  translate: 0 -15svh;
}

@media (max-aspect-ratio: 4/5) {
  .step-1 .entrance {
    translate: 0 -4svh;
  }
}

/* 태블릿 세로 */
@media (max-aspect-ratio: 4/5) and (min-width: 600px) {
  .step-1 .entrance {
    translate: 0 -8svh;
  }
}

.title {
  width: 316px;
  max-width: 80%;
  margin: 0;
  transition: transform 1s var(--ease);
}

.step-0 .title {
  transform: scale(1.7);
}

/* 유리 판은 자기 칸이 될 때까지 숨어 있다가 떠오른다 */
.intro,
.panel {
  opacity: 0;
  transform: translateY(40px);
  pointer-events: none;
  transition: opacity 0.7s var(--ease), transform 1s var(--ease);
}

.step-1 .intro,
.step-2 .intro,
.step-2 .panel {
  opacity: 1;
  transform: none;
  pointer-events: auto;
}

/* 활공굴림은 획이 가늘고 굵기가 하나뿐이라, 유리 위 글자만 테두리로 살짝 굵게 한다 */
.intro,
.panel {
  -webkit-text-stroke: 0.3px currentColor;
}

.intro {
  max-width: 520px;   /* 둘째 줄이 한 줄에 들어가는 폭 */
  padding: 18px 32px;
  text-align: center;
}

.intro p {
  margin: 0;
  text-wrap: balance;
}

.panel {
  display: flex;
  flex-direction: column;
  gap: 24px;
  width: 100%;
  padding: 32px;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.input {
  width: 100%;
  padding: 16px 20px;
  border: 1px solid var(--glass-rim);
  border-radius: 18px;
  background: var(--glass-inner);
  color: var(--color-text);
  font: inherit;
  font-size: 17px;
  outline: none;
  transition: border-color 0.2s, background 0.2s;
}

.input::placeholder {
  color: var(--color-text);
  opacity: 0.75;
}

.input:focus {
  border-color: var(--color-text);
  background: var(--color-surface);
}

.field-foot {
  display: flex;
  justify-content: space-between;
  padding: 0 4px;
  font-size: 13px;
}

.field-foot p {
  margin: 0;
}

.count {
  font-variant-numeric: tabular-nums;
}

.error {
  text-align: center;
  font-size: 15px;
}

.error p {
  margin: 0 0 4px;
}

.error a {
  color: var(--color-text);
}

.primary {
  align-self: center;
  padding: 14px 40px;
  border: none;
  border-radius: 999px;
  background: var(--color-text);
  color: var(--color-bg);
  font-size: 17px;
  transition: opacity 0.2s;
}

.primary:disabled {
  opacity: 0.35;
  cursor: default;
}

/* 아래로 안내와 화살표: 제목을 다 쓴 뒤(약 6초)에 나타난다 */
.next {
  position: absolute;
  bottom: 24px;
  left: 0;
  right: 0;
  width: max-content;
  margin: 0 auto;
  padding: 12px 20px;
  border: none;
  background: none;
  color: var(--color-text);
  font-size: 14px;
  animation: arrive 1s ease-out 6.1s backwards, sway 2.4s ease-in-out 7.1s infinite;
}

.next svg {
  display: block;
  width: 24px;
  margin: 4px auto 0;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.4;
  stroke-linecap: round;
  stroke-linejoin: round;
  opacity: 0.6;
}

@keyframes arrive {
  from { opacity: 0; }
}

@keyframes sway {
  50% { transform: translateY(6px); }
}

/* 화면에는 안 보이고 화면 읽기 프로그램만 읽는 글자 */
.visually-hidden {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
}

@media (max-width: 767px) {
  .stage {
    padding: 16px;
  }

  .entrance {
    gap: 16px;
  }

  .step-0 .title {
    transform: scale(1.15);
  }

  .intro {
    padding: 16px 20px;
  }

  .panel {
    gap: 20px;
    padding: 20px;
  }

  .input {
    padding: 14px 16px;
    font-size: 16px;   /* 이보다 작으면 아이폰이 입력할 때 화면을 확대한다 */
  }

  .input::placeholder {
    font-size: 15px;
  }

  /* 주 버튼은 엄지로 누르기 쉽게 판 맨 아래에 넓게 (계획서 4-4 편안한 조작) */
  .primary {
    align-self: stretch;
  }
}

@media (prefers-reduced-motion: reduce) {
  .hall,
  .hall img,
  .entrance.moving,
  .title,
  .intro,
  .panel {
    transition: none;
  }

  .next {
    animation: none;
  }
}
</style>
