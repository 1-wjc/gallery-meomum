<template>
  <aside
    class="panel"
    aria-live="polite"
  >
    <header class="head">
      <p class="step">
        {{ index + 1 }} / {{ total }} · {{ ROLE_LABELS[item.role] }}
      </p>
      <button
        class="close"
        @click="emit('close')"
      >
        돌아가기
      </button>
    </header>

    <h2 class="title">
      {{ item.artwork.title }}
    </h2>
    <p class="meta">
      {{ item.artwork.artist_name || '작가 미상' }} · {{ item.artwork.year }}
    </p>

    <p class="commentary">
      {{ item.commentary }}
    </p>

    <!-- 작품이 바뀌면 key 가 바뀌어 타이머가 새로 시작된다 -->
    <StayTimer :key="item.artwork.id" />

    <RouterLink
      class="action"
      :to="{ name: 'ArtworkDetailView', params: { id: item.artwork.id } }"
    >
      감상 남기기
    </RouterLink>
  </aside>
</template>

<script setup>
import { RouterLink } from 'vue-router'
import StayTimer from '@/components/StayTimer.vue'

// 감정 곡선 역할 -> 화면에 보이는 이름
const ROLE_LABELS = {
  empathy: '공감',
  transition: '전환',
  calm: '평온',
}

defineProps({
  item: Object,     // 전시 작품 1점 { position, role, commentary, artwork }
  index: Number,    // 걸린 순서 중 몇 번째인지 (0부터)
  total: Number,    // 전체 작품 수
})
const emit = defineEmits(['close'])
</script>

<style scoped>
.panel {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 24px;
  border-radius: 20px;
  background: color-mix(in srgb, var(--color-bg) 92%, transparent);   /* 바탕색을 살짝 비치게 */
  backdrop-filter: blur(12px);   /* 뒤 전시실이 은은하게 비친다 */
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.08);
  overflow-y: auto;
}

.head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.step {
  margin: 0;
  font-size: 13px;
  color: var(--color-sub);
}

.close {
  padding: 4px 0;
  border: none;
  background: none;
  color: var(--color-sub);
  font-size: 14px;
}

.title {
  margin: 0;
  font-size: 22px;
  font-weight: 600;
  line-height: 1.3;
  letter-spacing: -0.01em;
}

.meta {
  margin: -6px 0 0;
  font-size: 14px;
  color: var(--color-sub);
}

.commentary {
  margin: 4px 0;
  font-size: 16px;
  line-height: 1.7;
}

.action {
  margin-top: 8px;
  padding: 12px 0;
  border-radius: 999px;
  background: var(--color-text);
  color: var(--color-bg);
  text-align: center;
  text-decoration: none;
}
</style>
