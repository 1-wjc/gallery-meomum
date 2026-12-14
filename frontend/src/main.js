// main.js
import piniaPluginPersistedstate from 'pinia-plugin-persistedstate'
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'
import { applyLook } from './look'
import './style.css'

// 색·글꼴 기준표(look.js)를 CSS 변수로 넣는다 // => 화면이 그려지기 전에
applyLook()

const app = createApp(App)
const pinia = createPinia()

pinia.use(piniaPluginPersistedstate)
app.use(pinia)
app.use(router)

app.mount('#app')
