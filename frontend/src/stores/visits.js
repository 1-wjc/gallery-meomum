// stores/visits.js

import { ref } from 'vue'
import { defineStore } from 'pinia'
import axios from 'axios'
import { useExhibitionStore } from '@/stores/exhibition'

// 임의의 UUID(v4)를 만든다
// => crypto.randomUUID 는 https·localhost 에서만 된다. 휴대폰으로 http://192.168.x.x 에 접속해도 되게 직접 만든다
const makeUuid = function () {
  const bytes = crypto.getRandomValues(new Uint8Array(16))
  bytes[6] = (bytes[6] & 0x0f) | 0x40   // 버전 4 표시
  bytes[8] = (bytes[8] & 0x3f) | 0x80   // 형식(variant) 표시
  const hex = [...bytes].map(byte => byte.toString(16).padStart(2, '0')).join('')
  return hex.replace(/(.{8})(.{4})(.{4})(.{4})(.{12})/, '$1-$2-$3-$4-$5')
}

export const useVisitStore = defineStore('visits', () => {
  const { API_URL } = useExhibitionStore()

  // 관람자 수를 셀 때만 쓰는 임의 값. 회원 정보와 연결하지 않는다
  const clientId = ref(null)

  // "지금 이 작품 앞에 있음"을 알린다 (API 명세 ③, Promise)
  const sendHeartbeat = function (exhibitionId, artworkId) {
    if (!clientId.value) clientId.value = makeUuid()
    return axios({
      method: 'POST',
      url: `${API_URL}/api/v1/visits/heartbeat/`,
      data: { client_id: clientId.value, exhibition_id: exhibitionId, artwork_id: artworkId },
    })
  }

  // 최근 30초 안에 이 작품 앞에 머문 사람 수를 돌려준다 (API 명세 ④, Promise)
  const getViewers = function (artworkId) {
    return axios({
      method: 'GET',
      url: `${API_URL}/api/v1/artworks/${artworkId}/viewers/`,
    })
      .then(res => res.data.viewers)
  }

  return {
    clientId,
    sendHeartbeat,
    getViewers,
  }
}, {
  // 탭마다 따로, 탭을 닫으면 지워진다 // => 새로고침해도 같은 사람 1명으로 세고, 브라우저에 오래 남기지 않는다
  persist: { storage: sessionStorage },
})
