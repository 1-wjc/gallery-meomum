<template>
  <ExhibitionNotice
    v-if="!exhibition"
    :error="store.loadError"
    @retry="loadExhibition"
  />
  <main
    v-else
    class="page"
  >
    <!-- 1. 고르기: 전시 작품 6점 중 1점 -->
    <form
      v-if="!card"
      class="choose"
      @submit.prevent="makeCard"
    >
      <header class="intro">
        <h1 class="title">
          오늘의 한 점
        </h1>
        <p class="sub">
          가장 마음에 남은 작품 한 점을 골라 주세요.
        </p>
      </header>

      <div
        class="artworks"
        role="radiogroup"
        aria-label="전시 작품"
      >
        <button
          v-for="item in orderedItems"
          :key="item.artwork.id"
          type="button"
          class="artwork"
          role="radio"
          :class="{ selected: item.artwork.id === selectedId }"
          :aria-checked="item.artwork.id === selectedId"
          @click="selectedId = item.artwork.id"
        >
          <img
            class="thumb"
            :src="`${store.API_URL}${item.artwork.image_url}`"
            :alt="item.artwork.title"
          >
          <span class="caption">{{ item.artwork.title }}</span>
        </button>
      </div>

      <p
        v-if="errorMessage"
        class="error"
        role="alert"
      >
        {{ errorMessage }}
      </p>

      <div class="actions">
        <GlassPanel
          as="button"
          plain
          class="primary"
          type="submit"
          :radius="30"
          :disabled="!selectedId || isMaking"
        >
          {{ isMaking ? '카드를 만들고 있어요' : '카드 만들기' }}
        </GlassPanel>
        <!-- 카드를 만들지 않고 마친다 -->
        <button
          type="button"
          class="secondary"
          :disabled="isMaking"
          @click="skipCard"
        >
          건너뛰기
        </button>
      </div>
    </form>

    <!-- 2. 카드: 저장·공유 -->
    <section
      v-else
      class="result"
    >
      <TodayCard
        class="card"
        :card="card"
        :api-url="store.API_URL"
        @rendered="blob => cardBlob = blob"
      />

      <div class="actions">
        <GlassPanel
          as="button"
          plain
          class="primary"
          :radius="30"
          :disabled="!cardBlob"
          @click="saveCard"
        >
          이미지 저장
        </GlassPanel>
        <!-- 기기 공유 기능이 있을 때만 (휴대폰, 일부 PC 브라우저) -->
        <button
          v-if="canShare"
          class="secondary"
          :disabled="!cardBlob"
          @click="shareCard"
        >
          공유하기
        </button>
      </div>

      <nav class="links">
        <button
          class="link"
          @click="chooseAgain"
        >
          다른 작품 고르기
        </button>
        <RouterLink
          class="link"
          :to="{ name: 'EntranceView' }"
        >
          처음으로
        </RouterLink>
      </nav>
    </section>
  </main>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import ExhibitionNotice from '@/components/ExhibitionNotice.vue'
import GlassPanel from '@/components/GlassPanel.vue'
import TodayCard from '@/components/TodayCard.vue'
import { useAccountStore } from '@/stores/accounts'
import { useExhibitionStore } from '@/stores/exhibition'

const route = useRoute()
const router = useRouter()
const store = useExhibitionStore()
const accountStore = useAccountStore()

// 지금 주소의 전시 (API 명세 ②). 아직 못 불러왔으면 null // => 스토어에 남은 다른 전시를 보여 주지 않게 id 를 확인한다
const exhibition = computed(() => {
  const stored = store.exhibition
  return stored && stored.id === Number(route.params.id) ? stored : null
})

// 전시실에서 넘어오면 이미 스토어에 있고, 새로고침하면 다시 불러온다
const loadExhibition = function () {
  store.getExhibition(route.params.id)
}

onMounted(loadExhibition)

const orderedItems = computed(() => {
  if (!exhibition.value) return []
  return [...exhibition.value.items].sort((a, b) => a.position - b.position)
})

const selectedId = ref(null)
const isMaking = ref(false)
const errorMessage = ref('')
const card = ref(null)          // API 명세 ⑤ 응답
const cardBlob = ref(null)      // 카드 이미지 파일 (TodayCard 가 다 그리면 채워진다)

const makeCard = function () {
  if (!selectedId.value || isMaking.value) return
  isMaking.value = true
  errorMessage.value = ''
  store.createCard(Number(route.params.id), selectedId.value)
    .then(data => {
      card.value = data
    })
    .catch(() => {
      errorMessage.value = '카드를 만들지 못했어요. 잠시 후 다시 눌러 주세요.'
    })
    .finally(() => {
      isMaking.value = false
    })
}

// 카드 없이 마친다. 회원은 방금 본 전시가 남은 마이페이지로, 비회원은 처음 화면으로
// => 비회원을 마이페이지로 보내면 로그인 화면이 뜬다
const skipCard = function () {
  router.push({ name: accountStore.isLogin ? 'MyPageView' : 'EntranceView' })
}

const chooseAgain = function () {
  card.value = null
  cardBlob.value = null
}

// ------------------------------------------------------------
// 저장·공유
// ------------------------------------------------------------

const fileName = function () {
  const date = new Date().toISOString().slice(0, 10)   // '2026-12-11'
  return `gallery-meomum-${date}.jpg`
}

// 링크를 만들어 눌러서 내려받는다 // => 브라우저가 '다운로드'로 저장한다
const saveCard = function () {
  const url = URL.createObjectURL(cardBlob.value)
  const link = document.createElement('a')
  link.href = url
  link.download = fileName()
  link.click()
  URL.revokeObjectURL(url)
}

// 이 브라우저가 '파일 공유'를 할 수 있는지 (Web Share API)
const canShare = computed(() => {
  if (!navigator.canShare) return false
  const sample = new File([''], 'card.jpg', { type: 'image/jpeg' })
  return navigator.canShare({ files: [sample] })
})

const shareCard = function () {
  const file = new File([cardBlob.value], fileName(), { type: 'image/jpeg' })
  navigator.share({ files: [file], title: '오늘의 한 점' })
    .catch(err => {
      // 공유 창을 그냥 닫은 경우(AbortError)는 실패가 아니다
      if (err.name !== 'AbortError') console.log('[공유] 실패', err)
    })
}
</script>

<style scoped>
.page {
  min-height: 100vh;
  min-height: 100dvh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
}

.choose,
.result {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 24px;
  width: 100%;
  max-width: 880px;
}

.intro {
  text-align: center;
}

/* 제목·안내·버튼만 활공굴림. 작품 이름은 é 같은 글자가 없어 그대로 둔다 */
.intro,
.primary,
.secondary {
  font-family: var(--font-family-entrance);
  -webkit-text-stroke: 0.3px currentColor;
}

.title {
  margin: 0;
  font-size: 32px;
  font-weight: 600;
  letter-spacing: -0.02em;
}

.sub {
  margin: 8px 0 0;
  color: var(--color-sub);
}

/* 작품 6점: 넓은 화면은 한 줄, 좁은 화면은 세 칸씩 */
.artworks {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 12px;
  width: 100%;
}

.artwork {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 0;
  border: none;
  background: none;
  text-align: left;
  color: var(--color-sub);
}

.thumb {
  width: 100%;
  aspect-ratio: 1;
  object-fit: cover;
  border-radius: 12px;
  outline: 2px solid transparent;
  outline-offset: 3px;
  transition: outline-color 0.2s, opacity 0.2s;
}

.artwork:hover .thumb {
  opacity: 0.85;
}

.artwork.selected .thumb {
  outline-color: var(--color-text);
}

.artwork.selected {
  color: var(--color-text);
}

.caption {
  font-size: 13px;
  line-height: 1.4;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;   /* 긴 제목은 두 줄까지만 */
}

.error {
  margin: 0;
  font-size: 15px;
}

.primary,
.secondary {
  padding: 14px 40px;
  border-radius: 999px;
  font-size: 17px;
  transition: opacity 0.2s;
}

.primary {
  border: none;
  color: var(--color-text);
}

.secondary {
  border: 1px solid var(--color-line);
  background: var(--color-surface);
  color: var(--color-text);
}

.primary:disabled,
.secondary:disabled {
  opacity: 0.4;
  cursor: default;
}

.card {
  max-width: min(420px, 100%);
}

.actions {
  display: flex;
  gap: 12px;
}

.links {
  display: flex;
  gap: 24px;
}

.link {
  padding: 0;
  border: none;
  background: none;
  color: var(--color-sub);
  font-size: 15px;
  text-decoration: none;
}

.link:hover {
  color: var(--color-text);
}

/* 휴대폰: 작품은 세 칸씩(3 + 3), 주 버튼은 화면 아래에 붙여 넓게 */
@media (max-width: 767px) {
  .artworks {
    grid-template-columns: repeat(3, 1fr);
  }

  .choose {
    min-height: calc(100dvh - 48px);   /* 화면 높이 - 위아래 여백 */
  }

  /* 남는 공간을 제목 위와 버튼 위에 나눠 준다 // => 작품은 가운데, 버튼은 맨 아래 */
  .intro {
    margin-top: auto;
  }

  .choose .actions {
    margin-top: auto;
    position: sticky;
    bottom: 16px;   /* 작품이 많아 스크롤돼도 버튼은 화면 아래에 남는다 */
  }

  .actions {
    align-self: stretch;
  }

  .actions > * {
    flex: 1;
    padding: 14px 0;
  }

  .choose .primary {
    flex: 2;   /* 주 버튼을 더 넓게 // => '카드를 만들고 있어요'도 한 줄에 들어간다 */
  }
}
</style>
