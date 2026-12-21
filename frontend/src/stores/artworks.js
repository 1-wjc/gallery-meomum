// stores/artworks.js

import { defineStore } from 'pinia'
import axios from 'axios'
import { useExhibitionStore } from '@/stores/exhibition'

export const useArtworkStore = defineStore('artworks', () => {
  const { API_URL } = useExhibitionStore()

  // 작품 1점과 작가 기본 정보를 돌려준다 (API 명세 ⑪, Promise)
  const getArtwork = function (artworkId) {
    return axios({
      method: 'GET',
      url: `${API_URL}/api/v1/artworks/${artworkId}/`,
    })
      .then(res => res.data)
  }

  // 임베딩이 가까운 다른 작품 5점을 돌려준다 (API 명세 ⑫, Promise)
  const getSimilar = function (artworkId) {
    return axios({
      method: 'GET',
      url: `${API_URL}/api/v1/artworks/${artworkId}/similar/`,
    })
      .then(res => res.data)
  }

  // 작품 이미지의 전체 주소. 쓸 수 없는 이미지('')면 빈 문자열 // => 화면은 이미지 자리를 비워 둔다
  const imageSrc = function (imageUrl) {
    return imageUrl ? `${API_URL}${imageUrl}` : ''
  }

  return {
    getArtwork,
    getSimilar,
    imageSrc,
  }
})
