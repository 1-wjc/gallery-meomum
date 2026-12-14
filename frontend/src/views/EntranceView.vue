<template>
  <main class="page">
    <!-- 생성 중: 무한 스피너 대신 전시실 모양 스켈레톤 -->
    <GallerySkeleton v-if="isLoading" />

    <form
      v-else
      class="entrance"
      @submit.prevent="openExhibition"
    >
      <header class="intro">
        <h1 class="title">
          갤러리 머묾
        </h1>
        <p class="sub">
          오늘의 마음을 한 줄로 적으면, 어울리는 작품 다섯 점으로 작은 전시실을 꾸려 드려요.
        </p>
      </header>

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
          <p
            class="count"
            :class="{ full: moodLength >= MOOD_MAX }"
          >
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
    </form>
  </main>
</template>

<script setup>
import { computed, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import EmotionCards from '@/components/EmotionCards.vue'
import GallerySkeleton from '@/components/GallerySkeleton.vue'
import { useExhibitionStore } from '@/stores/exhibition'

const MOOD_MAX = 100   // 마음 한 줄 최대 글자 수 (API 명세 ①: 1~100자)

const router = useRouter()
const store = useExhibitionStore()

// 마음 한 줄. 이 화면 안에만 두고 스토어·주소·로그에 남기지 않는다
const mood = ref('')
const isLoading = ref(false)
const errorMessage = ref('')
const demoExhibitionId = ref(null)

const moodLength = computed(() => mood.value.trim().length)
const canOpen = computed(() => moodLength.value >= 1 && moodLength.value <= MOOD_MAX && !isLoading.value)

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

<style scoped>
.page {
  min-height: 100vh;
  min-height: 100dvh;   /* 휴대폰 주소창 높이를 뺀 실제 화면 높이 */
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
}

.entrance {
  display: flex;
  flex-direction: column;
  gap: 24px;
  width: 100%;
  max-width: 560px;
}

.intro {
  text-align: center;
}

.title {
  margin: 0;
  font-size: 40px;
  font-weight: 600;
  letter-spacing: -0.02em;
}

.sub {
  margin: 8px 0 0;
  color: var(--color-sub);
}

.field {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.input {
  width: 100%;
  padding: 16px 20px;
  border: 1px solid var(--color-line);
  border-radius: 16px;
  background: var(--color-surface);
  color: var(--color-text);
  font: inherit;
  font-size: 17px;
  outline: none;
  transition: border-color 0.2s;
}

.input:focus {
  border-color: var(--color-text);
}

.field-foot {
  display: flex;
  justify-content: space-between;
  padding: 0 4px;
  font-size: 13px;
  color: var(--color-sub);
}

.field-foot p {
  margin: 0;
}

.count {
  font-variant-numeric: tabular-nums;
}

.count.full {
  color: var(--color-text);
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
  opacity: 0.25;
  cursor: default;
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

/* 휴대폰: 주 버튼을 화면 아래쪽에 (계획서 4-4 편안한 조작) */
@media (max-width: 767px) {
  .page {
    align-items: stretch;
  }

  .entrance {
    min-height: 100%;
  }

  .intro {
    margin-top: 15vh;
  }

  .primary {
    align-self: stretch;
    margin-top: auto;
  }
}
</style>
