// router/index.js
import { createRouter, createWebHistory } from 'vue-router'
import EntranceView from '@/views/EntranceView.vue'
import GalleryView from '@/views/GalleryView.vue'
import CardView from '@/views/CardView.vue'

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
  ],
})

export default router
