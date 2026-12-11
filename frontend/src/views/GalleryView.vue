<template>
  <main class="page">
    <h1 class="title">전시실 {{ route.params.id }}</h1>
    <p class="sub">3D 전시실 자리 (WBS 4.2~4.5)</p>
    <RouterLink
      class="primary"
      :to="{ name: 'CardView', params: { id: route.params.id } }"
    >
      감상 마치기
    </RouterLink>
  </main>
</template>

<script setup>
import { RouterLink, useRoute } from 'vue-router'

// 주소 /exhibitions/12 의 12 를 route.params.id 로 읽는다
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
