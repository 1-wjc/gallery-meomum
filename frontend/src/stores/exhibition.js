// stores/exhibition.js

import { ref } from 'vue'
import { defineStore } from 'pinia'
import axios from 'axios'
import { useAccountStore } from '@/stores/accounts'

export const useExhibitionStore = defineStore('exhibition', () => {
  // 백엔드 주소는 이 한 곳에만 둔다. 값은 frontend/.env.local 에서 읽는다 (예시는 .env.example)
  const API_URL = import.meta.env.VITE_API_URL

  const exhibition = ref(null)   // API 명세 ①② 응답
  const loadError = ref('')      // 전시를 못 불러온 이유: '' 없음 / 'notFound' 없는 전시 / 'failed' 그 밖의 실패
  let requestedId = null         // 마지막으로 요청한 전시 id
  // 작품마다 해설 없이 작품만 본 시간(ms) { '전시id-작품id': ms } // => 보다가 옮겨 가도 돌아오면 이어서 잰다. 새로고침하면 처음부터
  const firstLookTimes = ref({})

  const firstLookTime = function (exhibitionId, artworkId) {
    return firstLookTimes.value[`${exhibitionId}-${artworkId}`] || 0
  }

  const addFirstLookTime = function (exhibitionId, artworkId, ms) {
    const key = `${exhibitionId}-${artworkId}`
    firstLookTimes.value = { ...firstLookTimes.value, [key]: firstLookTime(exhibitionId, artworkId) + ms }
  }

  // 전시 1개를 불러와 exhibition 에 담는다. 이미 담겨 있는 전시면 다시 요청하지 않는다 // => 전시실 → 카드 화면이 바로 뜬다
  const getExhibition = function (exhibitionId) {
    const id = Number(exhibitionId)
    requestedId = id
    loadError.value = ''
    if (exhibition.value && exhibition.value.id === id) return
    axios({
      method: 'GET',
      url: `${API_URL}/api/v1/exhibitions/${exhibitionId}/`,
    })
      .then(res => {
        // 늦게 온 이전 요청의 응답은 버린다 // => 그 사이 다른 전시를 열었을 수 있다
        if (requestedId === id) exhibition.value = res.data
      })
      .catch(err => {
        if (requestedId !== id) return
        loadError.value = err.response && err.response.status === 404 ? 'notFound' : 'failed'
      })
  }

  // 마음 한 줄로 전시를 만든다. 성공하면 전시를, 실패하면 axios 에러를 돌려준다 (Promise)
  // mood 원문은 스토어에 담지 않는다 // => 새로고침 저장(persist)이나 개발 도구에 남지 않게
  const createExhibition = function (mood) {
    return axios({
      method: 'POST',
      url: `${API_URL}/api/v1/exhibitions/`,
      data: { mood },
      // 로그인 상태면 토큰을 붙인다 // => 만든 전시가 마이페이지 기록으로 남는다. 비회원이면 빈 헤더
      headers: useAccountStore().authHeaders,
    })
      .then(res => {
        exhibition.value = res.data
        return res.data
      })
  }

  // 전시 작품 1점으로 오늘의 한 점 카드를 만든다. 성공하면 카드를, 실패하면 axios 에러를 돌려준다 (Promise)
  const createCard = function (exhibitionId, artworkId) {
    return axios({
      method: 'POST',
      url: `${API_URL}/api/v1/exhibitions/${exhibitionId}/card/`,
      data: { artwork_id: artworkId },
      headers: useAccountStore().authHeaders,   // 로그인 상태면 오늘의 한 점도 마이페이지 기록으로 남는다
    })
      .then(res => res.data)
  }

  return {
    API_URL,
    exhibition,
    loadError,
    firstLookTime,
    addFirstLookTime,
    getExhibition,
    createExhibition,
    createCard,
  }
})
