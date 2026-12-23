<template>
  <main class="page">
    <header class="intro">
      <h1 class="title">
        마이페이지
      </h1>
      <p class="sub">
        {{ nickname }}님이 다녀간 전시와 남긴 감상이에요.
      </p>
    </header>

    <!-- 불러오는 중, 실패, 빈 기록 -->
    <p
      v-if="isLoading"
      class="status"
    >
      기록을 불러오고 있어요
    </p>
    <div
      v-else-if="loadFailed"
      class="status"
      role="alert"
    >
      <p>기록을 불러오지 못했어요.</p>
      <button
        class="secondary"
        type="button"
        @click="load"
      >
        다시 불러오기
      </button>
    </div>
    <div
      v-else-if="history.length === 0"
      class="status"
    >
      <p>아직 남은 기록이 없어요. 마음 한 줄로 첫 전시를 열어 보세요.</p>
      <RouterLink
        class="primary"
        :to="{ name: 'EntranceView' }"
      >
        전시 열러 가기
      </RouterLink>
    </div>

    <!-- 달력에서 날짜를 골라 바로 가는 링크, 그 아래에 날짜별 기록 카드 (최근 날짜가 먼저) -->
    <div
      v-else
      class="days"
    >
      <HistoryCalendar :history="history" />
      <HistoryCard
        v-for="day in history"
        :key="day.date"
        :day="day"
      />
    </div>

    <!-- 계정: 자주 쓰지 않는 일이라 화면 맨 아래에 작게 둔다 -->
    <footer class="account">
      <p class="who">
        {{ accountStore.user ? accountStore.user.username : '' }}
      </p>
      <div class="account-actions">
        <button
          class="text-button"
          type="button"
          @click="logOut"
        >
          로그아웃
        </button>
        <button
          class="text-button"
          type="button"
          :disabled="isWithdrawing"
          @click="withdraw"
        >
          회원 탈퇴
        </button>
      </div>
      <p
        v-if="accountError"
        class="error"
        role="alert"
      >
        {{ accountError }}
      </p>
    </footer>
  </main>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import HistoryCalendar from '@/components/HistoryCalendar.vue'
import HistoryCard from '@/components/HistoryCard.vue'
import { useAccountStore } from '@/stores/accounts'

const router = useRouter()
const accountStore = useAccountStore()

const history = ref([])          // API 명세 ⑩ 응답: 날짜별 기록
const isLoading = ref(true)
const loadFailed = ref(false)
const isWithdrawing = ref(false)
const accountError = ref('')

// 내 정보를 아직 못 받았으면 이름 자리를 비워 둔다 ('님이 다녀간…'으로 읽힌다)
const nickname = computed(() => (accountStore.user ? accountStore.user.nickname : ''))

const load = function () {
  isLoading.value = true
  loadFailed.value = false
  accountStore.getHistory()
    .then(data => {
      history.value = data
      isLoading.value = false
    })
    .catch(err => {
      isLoading.value = false
      // 토큰이 폐기됐으면(401) main.js 가 로그아웃시킨다 -> 로그인 화면으로 보내고, 로그인하면 여기로 돌아온다
      if (err.response && err.response.status === 401) {
        router.replace({ name: 'LoginView', query: { redirect: '/mypage' } })
        return
      }
      loadFailed.value = true
    })
}

onMounted(load)

const logOut = function () {
  accountStore.logOut()
    .then(() => router.push({ name: 'EntranceView' }))
}

const withdraw = function () {
  // 되돌릴 수 없는 일이라 무엇이 지워지는지 알리고 한 번 묻는다
  if (!window.confirm('정말 탈퇴할까요?\n다녀간 전시와 오늘의 한 점, 남긴 감상과 공감이 모두 지워지고 되돌릴 수 없어요.')) return
  isWithdrawing.value = true
  accountError.value = ''
  accountStore.withdraw()
    .then(() => router.push({ name: 'EntranceView' }))
    .catch(() => {
      accountError.value = '탈퇴하지 못했어요. 잠시 후 다시 해 주세요.'
      isWithdrawing.value = false
    })
}
</script>

<style scoped>
.page {
  display: flex;
  flex-direction: column;
  width: 100%;
  max-width: 640px;
  margin: 0 auto;
  padding: 96px 24px 64px;   /* 위쪽은 상단 메뉴 자리 */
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

.status {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 20px;
  margin: 48px 0 0;
  text-align: center;
  color: var(--color-sub);
}

.status p {
  margin: 0;
}

.days {
  display: flex;
  flex-direction: column;
  gap: 40px;
  margin-top: 40px;
}

.primary,
.secondary {
  padding: 12px 28px;
  border-radius: 999px;
  font-size: 16px;
  text-decoration: none;
}

.primary {
  border: none;
  background: var(--color-text);
  color: var(--color-bg);
}

.secondary {
  border: 1px solid var(--color-line);
  background: var(--color-surface);
  color: var(--color-text);
}

.account {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  margin-top: 72px;
  padding-top: 32px;
  border-top: 1px solid var(--color-line);
}

.who,
.error {
  margin: 0;
  font-size: 14px;
  color: var(--color-sub);
}

.error {
  color: var(--color-text);
}

.account-actions {
  display: flex;
  gap: 24px;
}

.text-button {
  padding: 8px 0;   /* 누르는 영역을 넓힌다 */
  border: none;
  background: none;
  color: var(--color-sub);
  font-size: 14px;
  text-decoration: underline;
  text-underline-offset: 3px;
}

.text-button:disabled {
  opacity: 0.4;
  cursor: default;
}
</style>
