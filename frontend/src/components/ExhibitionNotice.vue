<template>
  <!-- 전시를 불러오는 중이거나 불러오지 못했을 때 전시실·카드 화면 대신 보여 준다 -->
  <div
    class="notice"
    :role="error ? 'alert' : 'status'"
  >
    <p class="message">
      {{ MESSAGES[error] }}
    </p>
    <button
      v-if="error === 'failed'"
      class="primary"
      @click="emit('retry')"
    >
      다시 불러오기
    </button>
    <RouterLink
      v-if="error"
      class="link"
      :to="{ name: 'EntranceView' }"
    >
      처음으로
    </RouterLink>
  </div>
</template>

<script setup>
import { RouterLink } from 'vue-router'

// store.loadError 값 -> 안내 문구
const MESSAGES = {
  '': '전시실 문을 열고 있어요',
  notFound: '찾을 수 없는 전시예요.',
  failed: '전시를 불러오지 못했어요. 잠시 후 다시 불러와 주세요.',
}

defineProps({
  error: String,   // '' 불러오는 중 / 'notFound' / 'failed'
})
const emit = defineEmits(['retry'])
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
  padding: 24px;
  text-align: center;
}

.message {
  margin: 0;
  color: var(--color-sub);
}

.primary {
  padding: 12px 28px;
  border: none;
  border-radius: 999px;
  background: var(--color-text);
  color: var(--color-bg);
}

.link {
  color: var(--color-sub);
}
</style>
