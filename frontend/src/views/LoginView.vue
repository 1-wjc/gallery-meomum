<template>
  <main class="page">
    <form
      class="form"
      @submit.prevent="logIn"
    >
      <header class="intro">
        <h1 class="title">
          로그인
        </h1>
        <p class="sub">
          감상을 남기고, 다녀간 전시를 모아 볼 수 있어요.
        </p>
      </header>

      <TextField
        id="username"
        v-model="username"
        label="아이디"
        autocomplete="username"
        :maxlength="150"
      />
      <TextField
        id="password"
        v-model="password"
        label="비밀번호"
        type="password"
        autocomplete="current-password"
      />

      <p
        v-if="errorMessage"
        class="error"
        role="alert"
      >
        {{ errorMessage }}
      </p>

      <button
        class="primary"
        type="submit"
        :disabled="!canSubmit"
      >
        로그인
      </button>

      <p class="switch">
        처음이신가요?
        <RouterLink :to="{ name: 'SignupView', query: route.query }">
          회원가입
        </RouterLink>
      </p>
    </form>
  </main>
</template>

<script setup>
import { computed, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import TextField from '@/components/TextField.vue'
import { backTarget } from '@/router/back'
import { useAccountStore } from '@/stores/accounts'

const route = useRoute()
const router = useRouter()
const accountStore = useAccountStore()

const username = ref('')
const password = ref('')
const isSending = ref(false)
const errorMessage = ref('')

const canSubmit = computed(() => username.value.trim() !== '' && password.value !== '' && !isSending.value)

// 실패 응답 코드 -> 안내 문구
const errorMessageFor = function (status) {
  if (status === 400) return '아이디나 비밀번호가 맞지 않아요.'
  if (status === 429) return '여러 번 시도했어요. 잠시 쉬었다가 다시 해 주세요.'
  return '로그인하지 못했어요. 잠시 후 다시 해 주세요.'
}

const logIn = function () {
  if (!canSubmit.value) return
  isSending.value = true
  errorMessage.value = ''

  accountStore.logIn({ username: username.value.trim(), password: password.value })
    .then(() => {
      // 로그인 전에 보던 화면으로 돌아간다. 뒤로 가기에 로그인 화면이 남지 않게 replace
      router.replace(backTarget(route))
    })
    .catch(err => {
      // 에러를 콘솔에 통째로 찍지 않는다 // => 요청 내용에 비밀번호가 들어 있다
      errorMessage.value = errorMessageFor(err.response && err.response.status)
      isSending.value = false
    })
}
</script>

<style scoped>
.page {
  min-height: 100vh;
  min-height: 100dvh;   /* 휴대폰 주소창 높이를 뺀 실제 화면 높이 */
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 80px 24px 24px;   /* 위쪽은 상단 메뉴 자리 */
}

.form {
  display: flex;
  flex-direction: column;
  gap: 20px;
  width: 100%;
  max-width: 400px;
}

.intro {
  text-align: center;
}

.title {
  margin: 0;
  font-size: 32px;
  font-weight: 600;
  letter-spacing: -0.02em;
}

.sub {
  margin: 8px 0 0;
  color: var(--color-sub);
}

.error {
  margin: 0;
  text-align: center;
  font-size: 15px;
}

.primary {
  margin-top: 4px;
  padding: 14px 40px;
  border: none;
  border-radius: 999px;
  background: var(--color-text);
  color: var(--color-bg);
  font-size: 17px;
  transition: opacity 0.2s;
}

.primary:disabled {
  opacity: 0.25;
  cursor: default;
}

.switch {
  margin: 0;
  text-align: center;
  font-size: 15px;
  color: var(--color-sub);
}

.switch a {
  color: var(--color-text);
}

/* 휴대폰: 주 버튼을 화면 아래쪽에 (계획서 4-4 편안한 조작) */
@media (max-width: 767px) {
  .page {
    align-items: stretch;
  }

  .form {
    min-height: 100%;
  }

  .intro {
    margin-top: 6vh;
  }

  .primary {
    margin-top: auto;
  }
}
</style>
