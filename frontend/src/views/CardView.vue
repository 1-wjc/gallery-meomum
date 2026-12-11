<template>
  <main class="page">
    <h1 class="title">오늘의 한 점</h1>
    <p class="sub">전시 {{ route.params.id }}의 카드 화면 (WBS 4.7)</p>
    <RouterLink
      class="primary"
      :to="{ name: 'EntranceView' }"
    >
      처음으로
    </RouterLink>
  </main>
</template>

<script setup>
import { RouterLink, useRoute } from 'vue-router'

const route = useRoute()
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
