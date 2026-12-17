// stores/exhibition.js

import { ref } from 'vue'
import { defineStore } from 'pinia'
import axios from 'axios'
import { mockCreateCard, mockCreateExhibition } from '@/mocks/exhibition'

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

  // 마음 한 줄로 전시를 만든다. 성공하면 전시를, 실패하면 axios 에러를 돌려준다 (Promise)
  // mood 원문은 스토어에 담지 않는다 // => 새로고침 저장(persist)이나 개발 도구에 남지 않게
  // 임시: 백엔드(3.2) 전이라 mock 을 쓴다. 4.8 에서 아래로 바꾼다
  //   return axios({ method: 'POST', url: `${API_URL}/api/v1/exhibitions/`, data: { mood } })
  //     .then(res => { exhibition.value = res.data; return res.data })
  const createExhibition = function (mood) {
    return mockCreateExhibition(mood)
      .then(data => {
        exhibition.value = data
        return data
      })
  }

  // 전시 작품 1점으로 오늘의 한 점 카드를 만든다. 성공하면 카드를, 실패하면 axios 에러를 돌려준다 (Promise)
  // 임시: 카드 API(3.4) 전이라 mock 을 쓴다. 4.8 에서 아래로 바꾼다
  //   return axios({ method: 'POST', url: `${API_URL}/api/v1/exhibitions/${exhibitionId}/card/`, data: { artwork_id: artworkId } })
  //     .then(res => res.data)
  const createCard = function (exhibitionId, artworkId) {
    return mockCreateCard(exhibitionId, artworkId)
  }

  return {
    exhibition,
    API_URL,
    getExhibition,
    createExhibition,
    createCard,
  }
})
