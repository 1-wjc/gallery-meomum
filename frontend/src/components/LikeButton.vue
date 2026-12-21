<template>
  <button
    class="like"
    :class="{ liked }"
    type="button"
    :aria-pressed="liked"
    :aria-label="liked ? `공감 취소, 지금 ${likes}명` : `공감하기, 지금 ${likes}명`"
    @click="emit('toggle')"
  >
    <!-- 공감했으면 속을 채운 하트, 아니면 테두리만 -->
    <svg
      class="heart"
      viewBox="0 0 24 24"
      aria-hidden="true"
    >
      <path d="M12 20.5s-7.5-4.6-7.5-10.2A4.3 4.3 0 0 1 12 7.6a4.3 4.3 0 0 1 7.5 2.7c0 5.6-7.5 10.2-7.5 10.2z" />
    </svg>
    <span class="count">{{ likes }}</span>
  </button>
</template>

<script setup>
// 공감 버튼. 숫자를 바꾸는 일은 부모가 한다 // => 누르는 즉시 바꾸고, 서버가 실패하면 되돌린다
defineProps({
  likes: Number,     // 공감 수
  liked: Boolean,    // 내가 공감했는지
})

const emit = defineEmits(['toggle'])
</script>

<style scoped>
.like {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-height: 36px;        /* 누르는 영역을 넉넉하게 */
  padding: 0 12px;
  border: 1px solid var(--color-line);
  border-radius: 999px;
  background: var(--color-surface);
  color: var(--color-sub);
  font-size: 14px;
  transition: color 0.2s, border-color 0.2s;
}

.like.liked {
  border-color: var(--color-text);
  color: var(--color-text);
}

.heart {
  width: 16px;
  height: 16px;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.8;
  stroke-linejoin: round;
}

.like.liked .heart {
  fill: currentColor;
}

.count {
  font-variant-numeric: tabular-nums;
}
</style>
