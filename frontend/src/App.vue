<template>
  <!-- 주소를 읽기 전(route.name 없음)과 감상에 집중하는 화면(전시실·오늘의 한 점)에는 상단 메뉴를 숨긴다. 입장 화면은 직접 띄운다 -->
  <NavBar v-if="route.name && !route.meta.immersive && !route.meta.ownMenu" />
  <RouterView />
</template>

<script setup>
import { RouterView, useRoute } from 'vue-router'
import NavBar from '@/components/NavBar.vue'

const route = useRoute()
</script>

<style scoped>
</style>
