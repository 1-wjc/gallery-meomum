// main.js
import piniaPluginPersistedstate from 'pinia-plugin-persistedstate'
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import axios from 'axios'
import App from './App.vue'
import router from './router'
import { applyLook } from './look'
import { useAccountStore } from './stores/accounts'
import './style.css'

// 색·글꼴 기준표(look.js)를 CSS 변수로 넣는다 // => 화면이 그려지기 전에
applyLook()

const app = createApp(App)
const pinia = createPinia()

pinia.use(piniaPluginPersistedstate)
app.use(pinia)

// 저장해 둔 토큰이 서버에서 지워졌으면(다른 기기에서 로그아웃·탈퇴) 어느 API 든 401 을 돌려준다
// => 토큰을 지워 비회원으로 돌아간다. 그대로 두면 전시 만들기처럼 누구나 쓰는 기능까지 계속 막힌다
axios.interceptors.response.use(
  res => res,
  err => {
    if (err.response && err.response.status === 401) useAccountStore().clear()
    return Promise.reject(err)
  },
)

app.use(router)

app.mount('#app')
