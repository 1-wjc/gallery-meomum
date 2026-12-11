// stores/exhibition.js

import { ref } from 'vue'
import { defineStore } from 'pinia'
import axios from 'axios'

export const useExhibitionStore = defineStore('exhibition', () => {
  const exhibition = ref(null)
  // 백엔드 주소는 이 한 곳에만 둔다 // => 배포 때 import.meta.env.VITE_API_URL 로 바꾼다
  const API_URL = 'http://127.0.0.1:8000'

  const getExhibition = function (exhibitionId) {
    axios({
      method: 'GET',
      url: `${API_URL}/api/v1/exhibitions/${exhibitionId}/`
    })
      .then(res => {
        exhibition.value = res.data
      })
      .catch(err => console.log(err))
  }

  return {
    exhibition,
    API_URL,
    getExhibition,
  }
})
