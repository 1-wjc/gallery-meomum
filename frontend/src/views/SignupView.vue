<template>
  <main class="page">
    <form
      class="form"
      @submit.prevent="signUp"
    >
      <header class="intro">
        <h1 class="title">
          회원가입
        </h1>
        <p class="sub">
          아이디, 비밀번호, 닉네임만 받아요.
        </p>
      </header>

      <TextField
        id="username"
        v-model="username"
        label="아이디"
        autocomplete="username"
        :maxlength="150"
        :errors="fieldErrors.username"
      />
      <TextField
        id="password1"
        v-model="password1"
        label="비밀번호"
        type="password"
        autocomplete="new-password"
        hint="8자 이상, 숫자로만은 만들 수 없어요"
        :errors="fieldErrors.password1"
      />
      <TextField
        id="password2"
        v-model="password2"
        label="비밀번호 확인"
        type="password"
        autocomplete="new-password"
        :errors="password2Errors"
      />
      <TextField
        id="nickname"
        v-model="nickname"
        label="닉네임"
        autocomplete="nickname"
        :maxlength="NICKNAME_MAX"
        hint="남긴 감상 옆에 보이는 이름이에요"
        :errors="fieldErrors.nickname"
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
        가입하기
      </button>

      <p class="switch">
        이미 가입하셨나요?
        <RouterLink :to="{ name: 'LoginView', query: route.query }">
          로그인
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

const NICKNAME_MAX = 20   // 닉네임 최대 글자 수 (API 명세 ⑥: 1~20자)

const route = useRoute()
const router = useRouter()
const accountStore = useAccountStore()

const username = ref('')
const password1 = ref('')
const password2 = ref('')
const nickname = ref('')
const isSending = ref(false)
const errorMessage = ref('')    // 칸 하나에 묶이지 않는 오류
const fieldErrors = ref({})     // 서버가 칸마다 돌려준 오류 { username: ['...'], password1: ['...'] }

// 두 비밀번호가 다르면 보내기 전에 바로 알려 준다
const isMismatch = computed(() => password2.value !== '' && password1.value !== password2.value)
const password2Errors = computed(() => {
  if (isMismatch.value) return ['비밀번호가 서로 달라요.']
  return fieldErrors.value.password2 || []
})

const canSubmit = computed(() => (
  username.value.trim() !== ''
  && password1.value !== ''
  && password2.value !== ''
  && nickname.value.trim() !== ''
  && !isMismatch.value
  && !isSending.value
))

const signUp = function () {
  if (!canSubmit.value) return
  isSending.value = true
  errorMessage.value = ''
  fieldErrors.value = {}

  accountStore.signUp({
    username: username.value.trim(),
    password1: password1.value,
    password2: password2.value,
    nickname: nickname.value.trim(),
  })
    .then(() => {
      // 가입하면 바로 로그인 상태다. 가입 전에 보던 화면으로 돌아간다
      router.replace(backTarget(route))
    })
    .catch(err => {
      // 에러를 콘솔에 통째로 찍지 않는다 // => 요청 내용에 비밀번호가 들어 있다
      const response = err.response || {}
      if (response.status === 400 && response.data) {
        // 서버가 한국어로 돌려준 문구를 칸 아래에 그대로 보인다 (중복 아이디, 비밀번호 규칙 등)
        fieldErrors.value = response.data
        errorMessage.value = (response.data.non_field_errors || []).join(' ')
      } else if (response.status === 429) {
        errorMessage.value = '여러 번 시도했어요. 잠시 쉬었다가 다시 해 주세요.'
      } else {
        errorMessage.value = '가입하지 못했어요. 잠시 후 다시 해 주세요.'
      }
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

  .primary {
    margin-top: auto;
  }
}
</style>
