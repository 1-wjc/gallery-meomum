<template>
  <div
    class="cards"
    role="group"
    aria-label="감정 카드"
  >
    <button
      v-for="card in EMOTION_CARDS"
      :key="card.label"
      type="button"
      class="card"
      :class="{ selected: card.sentence === selected }"
      :aria-pressed="card.sentence === selected"
      @click="emit('select', card.sentence)"
    >
      {{ card.label }}
    </button>
  </div>
</template>

<script setup>
// 감정 카드: 고르면 정해진 문장이 입력창에 채워진다 (API 명세 ①: 카드에 정해진 문장을 보낸다)
// 문구 원칙: '치유', '상담', 종교 의례 표현을 쓰지 않는다
const EMOTION_CARDS = [
  { label: '지친 하루', sentence: '오늘은 아무 말도 하고 싶지 않다' },
  { label: '복잡한 생각', sentence: '생각이 많아서 머릿속이 정리가 안 된다' },
  { label: '그리움', sentence: '문득 보고 싶은 사람이 생각나는 날' },
  { label: '설렘', sentence: '좋은 일이 생길 것 같아 마음이 들뜬다' },
  { label: '무기력', sentence: '아무것도 하기 싫고 몸이 무겁다' },
  { label: '고요함', sentence: '조용한 곳에서 혼자 쉬고 싶다' },
]

defineProps({
  selected: String,   // 지금 입력창의 문장. 카드 문장과 같으면 그 카드가 골라진 것으로 보인다
})
const emit = defineEmits(['select'])
</script>

<style scoped>
.cards {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px;
}

.card {
  padding: 8px 16px;
  border: 1px solid var(--glass-rim);
  border-radius: 999px;
  background: var(--glass-inner);   /* 유리 판(GlassPanel) 위에 놓인다 */
  color: var(--color-text);
  font-size: 14px;
  transition: background 0.2s, color 0.2s, border-color 0.2s;
}

.card:hover {
  background: var(--color-surface);
}

.card.selected {
  border-color: var(--color-text);
  background: var(--color-text);
  color: var(--color-bg);
}

@media (max-width: 767px) {
  .cards {
    gap: 8px 6px;
  }

  .card {
    padding: 8px 12px;
  }
}
</style>
