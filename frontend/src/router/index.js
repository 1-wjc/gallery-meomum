// router/index.js
import { createRouter, createWebHistory } from 'vue-router'
import EntranceView from '@/views/EntranceView.vue'
import CardView from '@/views/CardView.vue'
import ArtworkDetailView from '@/views/ArtworkDetailView.vue'

// 전시실은 Three.js 가 들어 있어 무겁다 // => 들어갈 때만 따로 불러와서 입장 화면을 빨리 띄운다
const GalleryView = () => import('@/views/GalleryView.vue')

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'EntranceView',
      component: EntranceView,
    },
    {
      path: '/exhibitions/:id',
      name: 'GalleryView',
      component: GalleryView,
    },
    {
      path: '/exhibitions/:id/card',
      name: 'CardView',
      component: CardView,
    },
    {
      path: '/artworks/:id',
      name: 'ArtworkDetailView',
      component: ArtworkDetailView,
    },
  ],
})

export default router
