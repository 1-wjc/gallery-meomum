<template>
  <main class="page">
    <h1 class="title">작품 상세</h1>
    <p class="sub">작품 {{ route.params.id }}의 상세 화면 (WBS 4.11, 최원준)</p>
    <button
      class="primary"
      @click="router.back()"
    >
      전시실로 돌아가기
    </button>
  </main>
</template>

<script setup>
import { useRoute, useRouter } from 'vue-router'

// 임시 화면: 전시실의 '감상 남기기'가 이동할 자리만 만들어 둔다 // => 4.11 에서 감상 목록·작성·공감 화면으로 채운다
const route = useRoute()
const router = useRouter()
</script>

<style scoped>
.page {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
  padding: 24px;
}

.title {
  margin: 0;
  font-size: 32px;
  font-weight: 600;
  letter-spacing: -0.02em;
}

.sub {
  margin: 0;
  color: var(--color-sub);
}

.primary {
  margin-top: 24px;
  padding: 12px 28px;
  border: none;
  border-radius: 999px;
  background: var(--color-text);
  color: var(--color-bg);
}
</style>
