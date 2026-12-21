<template>
  <main class="page">
    <header class="intro">
      <h1 class="title">
        감상 모음
      </h1>
      <p class="sub">
        작품 앞에 머문 사람들이 남긴 한 줄이에요.
      </p>
    </header>

    <!-- 보는 순서. 고른 순서는 주소(?ordering=likes)에 남겨 새로고침·뒤로 가기에도 그대로다 -->
    <div
      class="orders"
      role="group"
      aria-label="보는 순서"
    >
      <button
        v-for="option in ORDERS"
        :key="option.value"
        class="order"
        :class="{ selected: ordering === option.value }"
        type="button"
        :aria-pressed="ordering === option.value"
        @click="selectOrdering(option.value)"
      >
        {{ option.label }}
      </button>
    </div>

    <ReflectionList
      v-if="reflections.length > 0"
      :reflections="reflections"
      show-artwork
      @change="replaceReflection"
      @remove="removeReflection"
    />

    <!-- 목록 아래의 안내: 불러오는 중, 실패, 빈 목록 -->
    <p
      v-if="isLoading"
      class="status"
    >
      감상을 불러오고 있어요
    </p>
    <div
      v-else-if="loadFailed"
      class="status"
      role="alert"
    >
      <p>감상을 불러오지 못했어요.</p>
      <button
        class="more"
        type="button"
        @click="loadPage"
      >
        다시 불러오기
      </button>
    </div>
    <p
      v-else-if="reflections.length === 0"
      class="status"
    >
      아직 남겨진 감상이 없어요.
    </p>
    <button
      v-else-if="hasMore"
      class="more"
      type="button"
      @click="loadPage"
    >
      더 보기
    </button>
  </main>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import ReflectionList from '@/components/ReflectionList.vue'
import { useAccountStore } from '@/stores/accounts'
import { useReflectionStore } from '@/stores/reflections'

// 보는 순서 (API 명세 ⑮ 의 ordering 값)
const ORDERS = [
  { value: 'recent', label: '최근순' },
  { value: 'likes', label: '공감순' },
]

const route = useRoute()
const router = useRouter()
const accountStore = useAccountStore()
const reflectionStore = useReflectionStore()

const reflections = ref([])     // 지금까지 받은 감상 (API 명세 ⑮ 의 results 를 이어 붙인다)
const nextPage = ref(1)         // 다음에 받을 쪽 번호
const hasMore = ref(false)      // 받을 쪽이 더 있는지
const isLoading = ref(false)
const loadFailed = ref(false)
let requestId = 0               // 순서를 바꾸면 올린다 // => 늦게 온 이전 순서의 응답을 버린다

// 주소에 모르는 값이 있으면 최근순으로 본다
const ordering = computed(() => (route.query.ordering === 'likes' ? 'likes' : 'recent'))

// 다음 쪽을 받아 목록 뒤에 붙인다
const loadPage = function () {
  const id = requestId
  isLoading.value = true
  loadFailed.value = false
  reflectionStore.getFeed(ordering.value, nextPage.value)
    .then(data => {
      if (id !== requestId) return
      // 쪽을 넘기는 사이 새 감상이 올라오면 같은 감상이 다음 쪽에 또 온다 -> 이미 있는 것은 뺀다
      const known = new Set(reflections.value.map(item => item.id))
      reflections.value = [...reflections.value, ...data.results.filter(item => !known.has(item.id))]
      hasMore.value = data.next !== null
      nextPage.value += 1
      isLoading.value = false
    })
    .catch(() => {
      if (id !== requestId) return
      loadFailed.value = true
      isLoading.value = false
    })
}

// 처음부터 다시 받는다
const reload = function () {
  requestId += 1
  reflections.value = []
  nextPage.value = 1
  hasMore.value = false
  loadPage()
}

const selectOrdering = function (value) {
  if (value === ordering.value) return
  // 최근순은 기본값이라 주소에 적지 않는다
  router.replace({ query: value === 'recent' ? {} : { ordering: value } })
}

// 순서를 바꾸거나 로그인·로그아웃하면(내 공감·내 감상 표시가 달라진다) 처음부터 다시 받는다
watch([ordering, () => accountStore.isLogin], reload, { immediate: true })

const replaceReflection = function (changed) {
  reflections.value = reflections.value.map(item => (item.id === changed.id ? changed : item))
}

const removeReflection = function (id) {
  reflections.value = reflections.value.filter(item => item.id !== id)
}
</script>

<style scoped>
.page {
  display: flex;
  flex-direction: column;
  width: 100%;
  max-width: 640px;
  margin: 0 auto;
  padding: 96px 24px 80px;   /* 위쪽은 상단 메뉴 자리 */
}

.intro {
  text-align: center;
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

.orders {
  display: flex;
  justify-content: center;
  gap: 8px;
  margin: 28px 0 20px;
}

.order {
  padding: 8px 18px;
  border: 1px solid var(--color-line);
  border-radius: 999px;
  background: var(--color-surface);
  color: var(--color-sub);
  font-size: 15px;
  transition: color 0.2s, border-color 0.2s;
}

.order.selected {
  border-color: var(--color-text);
  color: var(--color-text);
}

.status {
  margin: 32px 0 0;
  text-align: center;
  color: var(--color-sub);
}

.status p {
  margin: 0;
}

.more {
  align-self: center;
  margin-top: 24px;
  padding: 12px 32px;
  border: 1px solid var(--color-line);
  border-radius: 999px;
  background: var(--color-surface);
  color: var(--color-text);
  font-size: 16px;
}
</style>
