<template>
  <main class="page">
    <h1 class="title">갤러리 머묾</h1>
    <p class="sub">입장 화면 (WBS 4.6에서 마음 입력을 만든다)</p>
    <!-- 임시: 백엔드 연결 전이라 1번 전시로 바로 이동 -->
    <RouterLink
      class="primary"
      :to="{ name: 'GalleryView', params: { id: 1 } }"
    >
      전시 열기
    </RouterLink>
  </main>
</template>

<script setup>
import { RouterLink } from 'vue-router'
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
  border-radius: 999px;
  background: var(--color-text);
  color: var(--color-bg);
  text-decoration: none;
}
</style>
