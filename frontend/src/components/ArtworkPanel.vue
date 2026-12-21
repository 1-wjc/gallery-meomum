<template>
  <GlassPanel
    as="aside"
    class="panel"
    :radius="28"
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

    <!-- 긴 제목은 3줄까지만 // => 판화 연작 제목은 300자에 이른다. 다 보이면 휴대폰 시트에서 '감상 남기기'가 밀려난다. 전체는 title 속성과 작품 상세에서 -->
    <h2
      class="title"
      :title="item.artwork.title"
    >
      {{ item.artwork.title }}
    </h2>
    <p class="meta">
      {{ metaText(item.artwork) }}
    </p>

    <p class="commentary">
      {{ item.commentary }}
    </p>

    <!-- 작품이 바뀌면 key 가 바뀌어 타이머와 관람 신호가 새로 시작된다 -->
    <StayTimer :key="item.artwork.id">
      <ViewerCount
        :exhibition-id="exhibitionId"
        :artwork-id="item.artwork.id"
      />
    </StayTimer>

    <!-- 어느 전시에서 넘어갔는지 주소에 남긴다 // => 감상에 전시가 함께 기록되고, 작품 상세에서 이 작품 앞으로 돌아올 수 있다 -->
    <RouterLink
      class="action"
      :to="{ name: 'ArtworkDetailView', params: { id: item.artwork.id }, query: { exhibition: exhibitionId } }"
    >
      감상 남기기
    </RouterLink>
  </GlassPanel>
</template>

<script setup>
import { RouterLink } from 'vue-router'
import GlassPanel from '@/components/GlassPanel.vue'
import StayTimer from '@/components/StayTimer.vue'
import ViewerCount from '@/components/ViewerCount.vue'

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
  exhibitionId: Number,   // 관람 신호와 '감상 남기기' 주소에 함께 보낸다
})
const emit = defineEmits(['close'])

// 작가 · 연도 -> 연도가 비면 가운뎃점 없이 작가만 (Met 데이터에 연도 없는 작품이 있다)
const metaText = function (artwork) {
  return [artwork.artist_name || '작가 미상', artwork.year].filter(Boolean).join(' · ')
}
</script>

<style scoped>
.panel {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 24px;
  /* 유리 위에서도 또렷하게: 보조 글자는 더 진하게, 선은 비치게 (안쪽 타이머까지 함께 바뀐다) */
  --color-sub: var(--glass-text);
  --color-line: var(--glass-line);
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
  /* 3줄이 넘으면 끝을 '…'로 줄인다 */
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 3;
  line-clamp: 3;
  overflow: hidden;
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
  white-space: pre-line;   /* 해설은 구절마다 줄바꿈(\n)으로 온다 */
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
