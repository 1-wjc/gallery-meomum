<template>
  <nav
    class="nav"
    aria-label="주 메뉴"
  >
    <!-- 입장 화면은 가운데에 큰 제목이 있어 이름을 한 번 더 보이지 않는다 -->
    <RouterLink
      v-if="route.name !== 'EntranceView'"
      class="brand"
      :to="{ name: 'EntranceView' }"
    >
      갤러리 머묾
    </RouterLink>

    <div class="links">
      <RouterLink
        class="link"
        :to="{ name: 'ReflectionListView' }"
      >
        감상 모음
      </RouterLink>

      <template v-if="accountStore.isLogin">
        <RouterLink
          class="link"
          :to="{ name: 'MyPageView' }"
        >
          마이페이지
        </RouterLink>
        <button
          class="link"
          type="button"
          @click="logOut"
        >
          로그아웃
        </button>
      </template>
      <template v-else>
        <!-- 로그인한 뒤 지금 보던 화면으로 돌아오게 주소를 함께 넘긴다 -->
        <RouterLink
          class="link"
          :to="{ name: 'LoginView', query: loginQuery(route) }"
        >
          로그인
        </RouterLink>
        <RouterLink
          class="link"
          :to="{ name: 'SignupView', query: loginQuery(route) }"
        >
          회원가입
        </RouterLink>
      </template>
    </div>
  </nav>
</template>

<script setup>
import { onMounted } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { loginQuery } from '@/router/back'
import { useAccountStore } from '@/stores/accounts'

const route = useRoute()
const router = useRouter()
const accountStore = useAccountStore()

onMounted(() => {
  // 저장해 둔 토큰이 아직 쓸 수 있는지 한 번 확인한다
  // => 다른 기기에서 로그아웃·탈퇴했으면 401 이 오고 비회원으로 돌아간다 (main.js)
  if (accountStore.isLogin) accountStore.getUser().catch(() => {})
})

const logOut = function () {
  accountStore.logOut()
    .then(() => {
      // 로그인이 필요한 화면에 있었으면 입장 화면으로 보낸다
      if (route.meta.requiresAuth) router.push({ name: 'EntranceView' })
    })
}
</script>

<style scoped>
/* 화면 위에 얹는다 // => 화면 높이를 꽉 채워 가운데 정렬하는 기존 화면들이 밀리지 않게 */
.nav {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  z-index: 10;
  display: flex;
  align-items: center;
  height: 56px;
  padding: 0 24px;
}

.brand {
  color: var(--color-text);
  font-size: 15px;
  font-weight: 600;
  letter-spacing: -0.01em;
  text-decoration: none;
}

.links {
  display: flex;
  align-items: center;
  gap: 20px;
  margin-left: auto;   /* 이름이 없어도 오른쪽에 붙는다 */
}

.link {
  padding: 8px 0;   /* 누르는 영역을 넓힌다 */
  border: none;
  background: none;
  color: var(--color-sub);
  font-size: 14px;
  text-decoration: none;
  transition: color 0.2s;
}

.link:hover,
.link.router-link-active {
  color: var(--color-text);
}

@media (max-width: 767px) {
  .nav {
    padding: 0 16px;
  }

  .links {
    gap: 16px;
  }
}
</style>
