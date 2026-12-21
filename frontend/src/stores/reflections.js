// stores/reflections.js

import { defineStore } from 'pinia'
import axios from 'axios'
import { useAccountStore } from '@/stores/accounts'
import { useExhibitionStore } from '@/stores/exhibition'

// 감상·공감 API 를 부른다. 목록은 화면마다 다르므로 스토어에 담지 않고 Promise 로 돌려준다
export const useReflectionStore = defineStore('reflections', () => {
  const { API_URL } = useExhibitionStore()

  // 로그인 상태면 토큰을 붙인다 // => 목록에 내가 쓴 감상(is_mine)과 내 공감(liked)이 표시된다
  const headers = function () {
    return useAccountStore().authHeaders
  }

  // 작품 1점의 감상 목록 (API 명세 ⑬, 최근 글 먼저)
  const getReflections = function (artworkId) {
    return axios({
      method: 'GET',
      url: `${API_URL}/api/v1/artworks/${artworkId}/reflections/`,
      headers: headers(),
    })
      .then(res => res.data)
  }

  // 감상을 남긴다 (API 명세 ⑬). exhibitionId 는 전시실에서 넘어왔을 때만 있다
  const createReflection = function (artworkId, content, exhibitionId) {
    return axios({
      method: 'POST',
      url: `${API_URL}/api/v1/artworks/${artworkId}/reflections/`,
      data: { content, exhibition_id: exhibitionId || null },
      headers: headers(),
    })
      .then(res => res.data)
  }

  // 내 감상을 고친다 (API 명세 ⑭)
  const updateReflection = function (reflectionId, content) {
    return axios({
      method: 'PUT',
      url: `${API_URL}/api/v1/reflections/${reflectionId}/`,
      data: { content },
      headers: headers(),
    })
      .then(res => res.data)
  }

  // 내 감상을 지운다 (API 명세 ⑭)
  const deleteReflection = function (reflectionId) {
    return axios({
      method: 'DELETE',
      url: `${API_URL}/api/v1/reflections/${reflectionId}/`,
      headers: headers(),
    })
  }

  // 공감하거나 취소한다 (API 명세 ⑯) -> { likes, liked }
  const setLike = function (reflectionId, liked) {
    return axios({
      method: liked ? 'POST' : 'DELETE',
      url: `${API_URL}/api/v1/reflections/${reflectionId}/likes/`,
      headers: headers(),
    })
      .then(res => res.data)
  }

  // 감상 모음 한 쪽 (API 명세 ⑮) -> { count, next, previous, results }. ordering: 'recent' 또는 'likes'
  const getFeed = function (ordering, page) {
    return axios({
      method: 'GET',
      url: `${API_URL}/api/v1/reflections/`,
      params: { ordering, page },
      headers: headers(),
    })
      .then(res => res.data)
  }

  return {
    getReflections,
    createReflection,
    updateReflection,
    deleteReflection,
    setLike,
    getFeed,
  }
})
