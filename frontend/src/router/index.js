// router/index.js
import { createRouter, createWebHistory } from 'vue-router'
import EntranceView from '@/views/EntranceView.vue'
import GalleryView from '@/views/GalleryView.vue'   // 무거운 3D 부분은 이 화면이 따로 불러온다
import CardView from '@/views/CardView.vue'
import ArtworkDetailView from '@/views/ArtworkDetailView.vue'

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
