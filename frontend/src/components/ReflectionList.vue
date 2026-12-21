<template>
  <ul class="list">
    <li
      v-for="reflection in reflections"
      :key="reflection.id"
      class="item"
    >
      <!-- 감상 모음에서는 어느 작품의 감상인지 함께 보인다. 누르면 그 작품 상세로 -->
      <RouterLink
        v-if="showArtwork"
        class="artwork"
        :to="{ name: 'ArtworkDetailView', params: { id: reflection.artwork_id } }"
      >
        <img
          v-if="reflection.image_url"
          class="thumb"
          :src="artworkStore.imageSrc(reflection.image_url)"
          alt=""
          loading="lazy"
        >
        <span class="artwork-title">{{ reflection.artwork_title }}</span>
      </RouterLink>

      <!-- 고치는 중이면 글 자리에 입력창을 보인다 -->
      <ReflectionForm
        v-if="editingId === reflection.id"
        :id="`edit-${reflection.id}`"
        :initial="reflection.content"
        submit-label="고쳐 남기기"
        cancelable
        :busy="busyId === reflection.id"
        :error="errorId === reflection.id ? errorMessage : ''"
        @submit="content => save(reflection, content)"
        @cancel="stopEditing"
      />
      <template v-else>
        <p class="content">
          {{ reflection.content }}
        </p>
        <div class="foot">
          <p class="meta">
            {{ reflection.nickname }} · {{ formatDate(reflection.created_at) }}
          </p>
          <LikeButton
            :likes="reflection.likes"
            :liked="reflection.liked"
            @toggle="toggleLike(reflection)"
          />
        </div>

        <!-- 내가 쓴 감상만 고치고 지울 수 있다 -->
        <div
          v-if="reflection.is_mine"
          class="mine"
        >
          <button
            class="text-button"
            type="button"
            @click="startEditing(reflection)"
          >
            고치기
          </button>
          <button
            class="text-button"
            type="button"
            :disabled="busyId === reflection.id"
            @click="remove(reflection)"
          >
            지우기
          </button>
        </div>
        <p
          v-if="errorId === reflection.id"
          class="error"
          role="alert"
        >
          {{ errorMessage }}
        </p>
      </template>
    </li>
  </ul>
</template>

<script setup>
import { ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import LikeButton from '@/components/LikeButton.vue'
import ReflectionForm from '@/components/ReflectionForm.vue'
import { formatDate } from '@/format'
import { loginQuery } from '@/router/back'
import { useAccountStore } from '@/stores/accounts'
import { useArtworkStore } from '@/stores/artworks'
import { useReflectionStore } from '@/stores/reflections'

// 감상 목록. 공감·고치기·지우기를 서버에 보내고, 바뀐 결과를 부모에게 알린다
defineProps({
  reflections: Array,     // API 명세 ⑬ 또는 ⑮ 의 감상 목록
  showArtwork: Boolean,   // 감상 모음처럼 작품 썸네일·제목을 함께 보일지
})

// change: 바뀐 감상 1개(같은 id 를 바꿔 끼운다) / remove: 지워진 감상의 id
const emit = defineEmits(['change', 'remove'])

const route = useRoute()
const router = useRouter()
const accountStore = useAccountStore()
const artworkStore = useArtworkStore()
const reflectionStore = useReflectionStore()

const editingId = ref(null)     // 고치고 있는 감상
const busyId = ref(null)        // 서버 답을 기다리는 감상
const errorId = ref(null)       // 오류를 보일 감상
const errorMessage = ref('')

const showError = function (reflection, message) {
  errorId.value = reflection.id
  errorMessage.value = message
}

const clearError = function () {
  errorId.value = null
  errorMessage.value = ''
}

// 실패 응답 -> 안내 문구. 서버가 글에 대한 문구를 주면 그대로 쓴다 ('감상은 200자까지 쓸 수 있어요.')
const messageFor = function (err, fallback) {
  const response = err.response || {}
  if (response.status === 401) return '로그인이 풀렸어요. 다시 로그인해 주세요.'
  if (response.status === 400 && response.data && response.data.content) return response.data.content.join(' ')
  return fallback
}

const toggleLike = function (reflection) {
  // 비회원이 누르면 로그인 화면으로 보내고, 로그인하면 이 화면으로 돌아온다
  if (!accountStore.isLogin) {
    router.push({ name: 'LoginView', query: loginQuery(route) })
    return
  }
  clearError()
  // 누르는 즉시 숫자를 바꾼다 // => 서버 답을 기다리지 않아 빠르게 느껴진다. 실패하면 되돌린다
  const liked = !reflection.liked
  emit('change', { ...reflection, liked, likes: reflection.likes + (liked ? 1 : -1) })
  reflectionStore.setLike(reflection.id, liked)
    .then(result => {
      // 그 사이 다른 사람이 공감했을 수 있으니 서버가 센 숫자로 맞춘다
      emit('change', { ...reflection, liked: result.liked, likes: result.likes })
    })
    .catch(err => {
      emit('change', reflection)
      showError(reflection, messageFor(err, '공감하지 못했어요. 잠시 후 다시 눌러 주세요.'))
    })
}

const startEditing = function (reflection) {
  clearError()
  editingId.value = reflection.id
}

const stopEditing = function () {
  clearError()
  editingId.value = null
}

const save = function (reflection, content) {
  busyId.value = reflection.id
  clearError()
  reflectionStore.updateReflection(reflection.id, content)
    .then(updated => {
      // 서버는 작품 상세용 모양으로 돌려준다 -> 감상 모음의 작품 정보는 원래 것을 그대로 둔다
      emit('change', { ...reflection, ...updated })
      editingId.value = null
    })
    .catch(err => showError(reflection, messageFor(err, '고치지 못했어요. 잠시 후 다시 해 주세요.')))
    .then(() => {
      busyId.value = null
    })
}

const remove = function (reflection) {
  if (!window.confirm('이 감상을 지울까요?')) return
  busyId.value = reflection.id
  clearError()
  reflectionStore.deleteReflection(reflection.id)
    .then(() => emit('remove', reflection.id))
    .catch(err => showError(reflection, messageFor(err, '지우지 못했어요. 잠시 후 다시 해 주세요.')))
    .then(() => {
      busyId.value = null
    })
}
</script>

<style scoped>
.list {
  display: flex;
  flex-direction: column;
  margin: 0;
  padding: 0;
  list-style: none;
}

.item {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 20px 0;
  border-top: 1px solid var(--color-line);
}

.artwork {
  display: flex;
  align-items: center;
  gap: 12px;
  color: var(--color-sub);
  font-size: 14px;
  text-decoration: none;
}

.thumb {
  flex: none;
  width: 48px;
  height: 48px;
  border-radius: 8px;
  object-fit: cover;
  background: var(--color-line);
}

.artwork-title {
  /* 긴 제목은 한 줄로 줄인다 */
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.content {
  margin: 0;
  font-size: 17px;
  line-height: 1.7;
  white-space: pre-line;      /* 줄을 바꿔 쓴 감상은 그대로 보인다 */
  overflow-wrap: anywhere;    /* 띄어쓰기 없는 긴 글이 화면 밖으로 나가지 않게 */
}

.foot {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}

.meta,
.error {
  margin: 0;
  font-size: 14px;
  color: var(--color-sub);
}

.error {
  color: var(--color-text);
}

.mine {
  display: flex;
  gap: 16px;
}

.text-button {
  padding: 4px 0;
  border: none;
  background: none;
  color: var(--color-sub);
  font-size: 14px;
  text-decoration: underline;
  text-underline-offset: 3px;
}

.text-button:disabled {
  opacity: 0.4;
  cursor: default;
}
</style>
