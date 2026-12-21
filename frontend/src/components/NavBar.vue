<template>
  <nav
    class="nav"
    :class="{ glassy: glass }"
    aria-label="주 메뉴"
  >
    <!-- 입장 화면은 가운데에 큰 제목이 있어 이름을 한 번 더 보이지 않는다 -->
    <RouterLink
      v-if="!glass"
      class="brand"
      :to="{ name: 'EntranceView' }"
    >
      갤러리 머묾
    </RouterLink>

    <div class="links">
      <component
        :is="glass ? GlassPanel : tagFor(item)"
        v-for="(item, index) in items"
        :key="item.label"
        class="link"
        v-bind="attrsFor(item)"
        :style="{ '--index': index }"
      >
        {{ item.label }}
      </component>
    </div>
  </nav>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import GlassPanel from '@/components/GlassPanel.vue'
import { loginQuery } from '@/router/back'
import { useAccountStore } from '@/stores/accounts'

const props = defineProps({
  glass: Boolean,   // 리퀴드 글래스 버튼으로 보이기 (입장 화면)
})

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

// ------------------------------------------------------------
// 메뉴 항목: to 가 있으면 링크, action 이 있으면 버튼
// ------------------------------------------------------------

const items = computed(() => {
  const list = [{ label: '감상 모음', to: { name: 'ReflectionListView' } }]
  if (accountStore.isLogin) {
    list.push({ label: '마이페이지', to: { name: 'MyPageView' } })
    list.push({ label: '로그아웃', action: logOut })
  } else {
    // 로그인한 뒤 지금 보던 화면으로 돌아오게 주소를 함께 넘긴다
    list.push({ label: '로그인', to: { name: 'LoginView', query: loginQuery(route) } })
    list.push({ label: '회원가입', to: { name: 'SignupView', query: loginQuery(route) } })
  }
  return list
})

const tagFor = item => item.to ? RouterLink : 'button'

const attrsFor = function (item) {
  const attrs = item.to ? { to: item.to } : { type: 'button', onClick: item.action }
  return props.glass ? { ...attrs, as: tagFor(item), radius: 20 } : attrs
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

/* 유리 버튼 (입장 화면) */
.glassy {
  height: auto;
  padding: 20px 24px;
  font-family: var(--font-family-entrance);
  -webkit-text-stroke: 0.3px currentColor;
}

.glassy .links {
  gap: 10px;
}

/* 차례로 떠오른다 // => 투명도를 버튼마다 바꾼다. 묶음에 걸면 그동안 유리가 뒤를 비추지 못한다 */
.glassy .link {
  padding: 8px 18px;
  color: var(--color-text);
  font-size: 15px;
  line-height: 24px;
  animation: float-in 0.7s ease calc(0.5s + var(--index) * 0.12s) both;
}

@keyframes float-in {
  from {
    opacity: 0;
    translate: 0 -10px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .glassy .link {
    animation: none;
  }
}

@media (max-width: 767px) {
  .nav {
    padding: 0 16px;
  }

  .links {
    gap: 16px;
  }

  .glassy {
    padding: 16px;
  }

  .glassy .links {
    gap: 8px;
  }

  .glassy .link {
    padding: 8px 14px;
    font-size: 14px;
  }
}
</style>
