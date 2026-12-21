<template>
  <!-- 불러오는 중이거나 못 불러왔을 때의 안내 -->
  <main
    v-if="!artwork"
    class="notice"
  >
    <template v-if="loadError">
      <p class="notice-text">
        {{ loadError === 'notFound' ? '찾는 작품이 없어요.' : '작품을 불러오지 못했어요.' }}
      </p>
      <button
        v-if="loadError === 'failed'"
        class="primary"
        type="button"
        @click="load"
      >
        다시 불러오기
      </button>
      <RouterLink
        v-else
        class="primary"
        :to="{ name: 'EntranceView' }"
      >
        처음으로
      </RouterLink>
    </template>
    <p
      v-else
      class="notice-text"
    >
      작품을 불러오고 있어요
    </p>
  </main>

  <main
    v-else
    class="page"
  >
    <!-- 전시실에서 넘어왔으면 보던 작품 앞으로 돌아가는 길을 둔다 -->
    <RouterLink
      v-if="exhibitionId"
      class="back"
      :to="{ name: 'GalleryView', params: { id: exhibitionId }, query: { artwork: artwork.id } }"
    >
      ‹ 전시실로 돌아가기
    </RouterLink>

    <div class="top">
      <figure class="picture">
        <img
          v-if="artwork.image_url"
          class="image"
          :src="artworkStore.imageSrc(artwork.image_url)"
          :alt="artwork.title"
        >
      </figure>

      <div class="side">
        <header class="info">
          <h1 class="title">
            {{ artwork.title }}
          </h1>
          <p class="meta">
            {{ artworkMeta(artwork) }}
          </p>
          <p
            v-if="artwork.classification || artwork.artist_bio"
            class="facts"
          >
            {{ [artwork.classification, artwork.artist_bio].filter(Boolean).join(' · ') }}
          </p>
        </header>

        <section
          class="reflections"
          aria-labelledby="reflections-title"
        >
          <h2
            id="reflections-title"
            class="section-title"
          >
            감상 <span class="number">{{ reflections.length }}</span>
          </h2>

          <!-- 회원은 감상을 남기고, 비회원은 로그인으로 가는 길을 본다 -->
          <ReflectionForm
            v-if="accountStore.isLogin"
            :busy="isSending"
            :error="formError"
            :reset-key="resetKey"
            @submit="createReflection"
          />
          <p
            v-else
            class="guest"
          >
            감상은 로그인하고 남길 수 있어요.
            <RouterLink :to="{ name: 'LoginView', query: loginQuery(route) }">
              로그인
            </RouterLink>
          </p>

          <ReflectionList
            v-if="reflections.length > 0"
            :reflections="reflections"
            @change="replaceReflection"
            @remove="removeReflection"
          />
          <p
            v-else-if="reflectionsLoaded"
            class="empty"
          >
            아직 남겨진 감상이 없어요.
          </p>
        </section>
      </div>
    </div>

    <!-- 닮은 작품: 못 불러오거나 없으면 자리째 숨긴다 // => 없어도 감상에 지장이 없는 정보 -->
    <section
      v-if="similar.length > 0"
      class="similar"
      aria-labelledby="similar-title"
    >
      <h2
        id="similar-title"
        class="section-title"
      >
        닮은 작품
      </h2>
      <ul class="similar-list">
        <li
          v-for="item in similar"
          :key="item.id"
        >
          <RouterLink
            class="similar-item"
            :to="{ name: 'ArtworkDetailView', params: { id: item.id } }"
          >
            <img
              class="similar-image"
              :src="artworkStore.imageSrc(item.image_url)"
              :alt="item.title"
              loading="lazy"
            >
            <span class="similar-title">{{ item.title }}</span>
            <span class="similar-meta">{{ item.artist_name || '작가 미상' }}</span>
          </RouterLink>
        </li>
      </ul>
    </section>
  </main>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import ReflectionForm from '@/components/ReflectionForm.vue'
import ReflectionList from '@/components/ReflectionList.vue'
import { artworkMeta } from '@/format'
import { loginQuery } from '@/router/back'
import { useAccountStore } from '@/stores/accounts'
import { useArtworkStore } from '@/stores/artworks'
import { useReflectionStore } from '@/stores/reflections'

const route = useRoute()
const accountStore = useAccountStore()
const artworkStore = useArtworkStore()
const reflectionStore = useReflectionStore()

const artwork = ref(null)               // API 명세 ⑪ 응답
const loadError = ref('')               // '' 없음 / 'notFound' 없는 작품 / 'failed' 그 밖의 실패
const reflections = ref([])             // API 명세 ⑬ 응답 (최근 글 먼저)
const reflectionsLoaded = ref(false)    // 목록을 받기 전에는 '아직 없어요'를 보이지 않는다
const similar = ref([])                 // API 명세 ⑫ 응답
const isSending = ref(false)
const formError = ref('')
const resetKey = ref(0)                 // 올리면 입력창이 비워진다

// 전시실의 '감상 남기기'로 넘어왔으면 주소에 전시 번호가 있다 (?exhibition=12)
const exhibitionId = computed(() => Number(route.query.exhibition) || null)

// 작품·감상·닮은 작품을 불러온다
const load = function () {
  const id = route.params.id
  artwork.value = null
  loadError.value = ''
  reflections.value = []
  reflectionsLoaded.value = false
  similar.value = []
  formError.value = ''
  // 늦게 온 이전 작품의 응답은 버린다 // => 닮은 작품을 빠르게 이어 누르면 응답 순서가 뒤바뀔 수 있다
  const isCurrent = () => route.params.id === id

  artworkStore.getArtwork(id)
    .then(data => {
      if (isCurrent()) artwork.value = data
    })
    .catch(err => {
      if (isCurrent()) loadError.value = err.response && err.response.status === 404 ? 'notFound' : 'failed'
    })
  reflectionStore.getReflections(id)
    .then(data => {
      if (!isCurrent()) return
      reflections.value = data
      reflectionsLoaded.value = true
    })
    .catch(() => {})
  artworkStore.getSimilar(id)
    .then(data => {
      // 화면에 쓸 수 있는 이미지가 있는 작품만 보인다
      if (isCurrent()) similar.value = data.filter(item => item.image_url)
    })
    .catch(() => {})
}

// 닮은 작품을 누르면 같은 화면에서 작품 번호만 바뀐다 -> 다시 불러오고 맨 위로 올린다
watch(() => route.params.id, () => {
  load()
  window.scrollTo(0, 0)
}, { immediate: true })

// 로그인·로그아웃하면 내 감상·내 공감 표시가 달라지므로 목록을 다시 받는다
watch(() => accountStore.isLogin, () => {
  reflectionStore.getReflections(route.params.id)
    .then(data => {
      reflections.value = data
    })
    .catch(() => {})
})

// 실패 응답 -> 안내 문구
const errorMessageFor = function (err) {
  const response = err.response || {}
  if (response.status === 400 && response.data && response.data.content) return response.data.content.join(' ')
  if (response.status === 401) return '로그인이 풀렸어요. 다시 로그인해 주세요.'
  if (response.status === 429) return '감상을 자주 남겼어요. 잠시 쉬었다가 다시 남겨 주세요.'
  return '감상을 남기지 못했어요. 잠시 후 다시 남겨 주세요.'
}

const createReflection = function (content) {
  isSending.value = true
  formError.value = ''
  reflectionStore.createReflection(artwork.value.id, content, exhibitionId.value)
    .then(created => {
      // 서버가 목록의 감상 1개와 같은 모양을 돌려준다 -> 목록을 다시 부르지 않고 맨 위에 끼운다
      reflections.value = [created, ...reflections.value]
      resetKey.value += 1
    })
    .catch(err => {
      formError.value = errorMessageFor(err)
    })
    .then(() => {
      isSending.value = false
    })
}

const replaceReflection = function (changed) {
  reflections.value = reflections.value.map(item => (item.id === changed.id ? changed : item))
}

const removeReflection = function (id) {
  reflections.value = reflections.value.filter(item => item.id !== id)
}
</script>

<style scoped>
.notice {
  min-height: 100vh;
  min-height: 100dvh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 20px;
  padding: 80px 24px 24px;
  text-align: center;
}

.notice-text {
  margin: 0;
  color: var(--color-sub);
}

.page {
  width: 100%;
  max-width: 1120px;
  margin: 0 auto;
  padding: 80px 24px 80px;   /* 위쪽은 상단 메뉴 자리 */
}

.back {
  display: inline-block;
  margin-bottom: 20px;
  padding: 4px 0;
  color: var(--color-sub);
  font-size: 14px;
  text-decoration: none;
}

/* 넓은 화면: 왼쪽에 작품, 오른쪽에 정보와 감상 */
.top {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr);
  gap: 56px;
  align-items: start;
}

.picture {
  position: sticky;   /* 감상을 내려 읽는 동안 작품이 곁에 남는다 */
  top: 24px;
  margin: 0;
}

.image {
  display: block;
  width: 100%;
  max-height: calc(100vh - 48px);
  object-fit: contain;        /* 작품을 자르지 않는다 */
  object-position: top;
}

.side {
  display: flex;
  flex-direction: column;
  gap: 40px;
  min-width: 0;
}

.title {
  margin: 0;
  font-size: 28px;
  font-weight: 600;
  line-height: 1.3;
  letter-spacing: -0.02em;
  overflow-wrap: anywhere;
}

.meta {
  margin: 8px 0 0;
  font-size: 17px;
}

.facts {
  margin: 4px 0 0;
  font-size: 14px;
  color: var(--color-sub);
}

.reflections {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.section-title {
  margin: 0;
  font-size: 17px;
  font-weight: 600;
}

.number {
  margin-left: 2px;
  color: var(--color-sub);
  font-weight: 400;
  font-variant-numeric: tabular-nums;
}

.guest,
.empty {
  margin: 0;
  color: var(--color-sub);
  font-size: 15px;
}

.guest a {
  color: var(--color-text);
}

.primary {
  padding: 12px 28px;
  border: none;
  border-radius: 999px;
  background: var(--color-text);
  color: var(--color-bg);
  font-size: 16px;
  text-decoration: none;
}

.similar {
  display: flex;
  flex-direction: column;
  gap: 20px;
  margin-top: 72px;
  padding-top: 40px;
  border-top: 1px solid var(--color-line);
}

.similar-list {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 20px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.similar-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
  color: var(--color-text);
  text-decoration: none;
}

.similar-image {
  width: 100%;
  aspect-ratio: 1;
  margin-bottom: 6px;
  border-radius: 12px;
  object-fit: cover;
  background: var(--color-line);
}

.similar-title {
  font-size: 14px;
  line-height: 1.4;
  /* 2줄이 넘으면 끝을 '…'로 줄인다 */
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  overflow: hidden;
}

.similar-meta {
  font-size: 13px;
  color: var(--color-sub);
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

/* 좁은 화면: 작품 → 정보 → 감상 순서로 한 줄에 */
@media (max-width: 899px) {
  .top {
    grid-template-columns: minmax(0, 1fr);
    gap: 28px;
  }

  .picture {
    position: static;
  }

  .image {
    max-height: 70vh;
    object-position: center;
  }

  .title {
    font-size: 24px;
  }

  /* 닮은 작품은 옆으로 밀어 본다 */
  .similar-list {
    grid-template-columns: repeat(5, 40vw);
    overflow-x: auto;
    padding-bottom: 8px;
    scroll-snap-type: x proximity;
  }

  .similar-list li {
    scroll-snap-align: start;
  }
}
</style>
