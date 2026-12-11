import { fileURLToPath, URL } from 'node:url'
import vue from '@vitejs/plugin-vue'
import { templateCompilerOptions } from '@tresjs/core'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [
    // TresJS 태그(<TresMesh> 등)를 Vue 가 모르는 태그로 경고하지 않게 한다
    vue({ ...templateCompilerOptions }),
  ],
  resolve: {
    alias: {
      // import '@/stores/exhibition' -> src/stores/exhibition
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
})
