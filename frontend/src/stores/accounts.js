// stores/accounts.js

import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import axios from 'axios'
import { useExhibitionStore } from '@/stores/exhibition'

export const useAccountStore = defineStore('accounts', () => {
  const { API_URL } = useExhibitionStore()

  const token = ref(null)   // 로그인 토큰. 없으면 비회원
  const user = ref(null)    // 내 정보 { id, username, nickname } (API 명세 ⑨)

  const isLogin = computed(() => token.value !== null)
  // 요청에 붙이는 인증 헤더. 비회원이면 빈 객체 // => 로그인해도 되고 안 해도 되는 요청(전시·카드 만들기)에 그대로 쓴다
  const authHeaders = computed(() => (token.value ? { Authorization: `Token ${token.value}` } : {}))

  // 토큰과 내 정보를 지워 비회원으로 돌아간다
  const clear = function () {
    token.value = null
    user.value = null
  }

  // 내 정보를 불러온다 (API 명세 ⑨, Promise)
  // 토큰이 서버에서 지워졌으면 401 이 오고, main.js 의 응답 처리기가 clear() 를 부른다
  const getUser = function () {
    return axios({
      method: 'GET',
      url: `${API_URL}/api/v1/accounts/user/`,
      headers: authHeaders.value,
    })
      .then(res => {
        user.value = res.data
        return res.data
      })
  }

  // 가입하고 바로 로그인 상태가 된다 (API 명세 ⑥, Promise). 실패하면 axios 에러를 돌려준다
  // payload: { username, password1, password2, nickname }
  const signUp = function (payload) {
    return axios({
      method: 'POST',
      url: `${API_URL}/api/v1/accounts/signup/`,
      data: payload,
    })
      .then(res => {
        token.value = res.data.key
        return getUser()
      })
  }

  // 로그인한다 (API 명세 ⑦, Promise). 실패하면 axios 에러를 돌려준다
  // payload: { username, password }
  const logIn = function (payload) {
    return axios({
      method: 'POST',
      url: `${API_URL}/api/v1/accounts/login/`,
      data: payload,
    })
      .then(res => {
        token.value = res.data.key
        return getUser()
      })
  }

  // 로그아웃한다 (API 명세 ⑧, Promise)
  // 서버가 답하지 않아도 이 기기에서는 로그아웃한다 // => 토큰이 브라우저에 남지 않게
  const logOut = function () {
    return axios({
      method: 'POST',
      url: `${API_URL}/api/v1/accounts/logout/`,
      headers: authHeaders.value,
    })
      .catch(() => {})
      .then(() => clear())
  }

  // 날짜별 관람 기록을 돌려준다 (API 명세 ⑩, Promise). 화면마다 따로 갖는 목록이라 스토어에 담지 않는다
  const getHistory = function () {
    return axios({
      method: 'GET',
      url: `${API_URL}/api/v1/accounts/history/`,
      headers: authHeaders.value,
    })
      .then(res => res.data)
  }

  // 탈퇴한다 (API 명세 ⑨, Promise). 성공하면 이 기기에서도 로그아웃한다
  // 서버가 회원 정보와 전시·카드·감상·공감을 함께 지운다. 실패하면 로그인 상태를 그대로 둔다
  const withdraw = function () {
    return axios({
      method: 'DELETE',
      url: `${API_URL}/api/v1/accounts/user/`,
      headers: authHeaders.value,
    })
      .then(() => clear())
  }

  return {
    token,
    user,
    isLogin,
    authHeaders,
    clear,
    getUser,
    signUp,
    logIn,
    logOut,
    getHistory,
    withdraw,
  }
}, {
  // 새로고침해도 로그인이 유지된다 (F28). 비밀번호는 어디에도 담지 않는다
  persist: true,
})
