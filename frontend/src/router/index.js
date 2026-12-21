// router/index.js
import { createRouter, createWebHistory } from 'vue-router'
import EntranceView from '@/views/EntranceView.vue'
import GalleryView from '@/views/GalleryView.vue'   // 무거운 3D 부분은 이 화면이 따로 불러온다
import CardView from '@/views/CardView.vue'
import ArtworkDetailView from '@/views/ArtworkDetailView.vue'
import ReflectionListView from '@/views/ReflectionListView.vue'
import SignupView from '@/views/SignupView.vue'
import LoginView from '@/views/LoginView.vue'
import MyPageView from '@/views/MyPageView.vue'
import { useAccountStore } from '@/stores/accounts'

// meta
//   immersive: 감상에 집중하는 화면 -> 상단 메뉴를 숨긴다
//   ownMenu: 상단 메뉴를 화면이 직접 띄운다 (입장 화면: 스크롤을 다 내린 뒤 유리 버튼으로)
//   requiresAuth: 로그인해야 볼 수 있는 화면
//   guestOnly: 로그인한 사람에게는 필요 없는 화면
const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'EntranceView',
      component: EntranceView,
      meta: { ownMenu: true },
    },
    {
      path: '/exhibitions/:id',
      name: 'GalleryView',
      component: GalleryView,
      meta: { immersive: true },
    },
    {
      path: '/exhibitions/:id/card',
      name: 'CardView',
      component: CardView,
      meta: { immersive: true },
    },
    {
      path: '/artworks/:id',
      name: 'ArtworkDetailView',
      component: ArtworkDetailView,
    },
    {
      path: '/reflections',
      name: 'ReflectionListView',
      component: ReflectionListView,
    },
    {
      path: '/signup',
      name: 'SignupView',
      component: SignupView,
      meta: { guestOnly: true },
    },
    {
      path: '/login',
      name: 'LoginView',
      component: LoginView,
      meta: { guestOnly: true },
    },
    {
      path: '/mypage',
      name: 'MyPageView',
      component: MyPageView,
      meta: { requiresAuth: true },
    },
  ],
})

router.beforeEach(to => {
  const accountStore = useAccountStore()
  // 로그인이 필요한 화면 -> 로그인 화면으로 보내고, 로그인하면 가려던 곳으로 돌아오게 주소를 넘긴다
  if (to.meta.requiresAuth && !accountStore.isLogin) {
    return { name: 'LoginView', query: { redirect: to.fullPath } }
  }
  // 이미 로그인했으면 로그인·회원가입 화면을 다시 보이지 않는다
  if (to.meta.guestOnly && accountStore.isLogin) {
    return { name: 'EntranceView' }
  }
})

export default router
