<template>
  <main class="page">
    <h1 class="title">
      마이페이지
    </h1>
    <p class="sub">
      다녀간 전시와 남긴 감상을 곧 여기에서 볼 수 있어요.
    </p>
  </main>
</template>

<script setup>
// 임시 화면: 상단 메뉴의 '마이페이지'가 이동할 자리만 만들어 둔다 // => 4.13 에서 날짜별 기록 카드로 채운다
</script>

<style scoped>
.page {
  min-height: 100vh;
  min-height: 100dvh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 80px 24px 24px;   /* 위쪽은 상단 메뉴 자리 */
  text-align: center;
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
</style>
