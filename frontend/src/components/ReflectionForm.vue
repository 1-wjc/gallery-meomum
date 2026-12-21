<template>
  <form
    class="form"
    @submit.prevent="submit"
  >
    <label
      class="visually-hidden"
      :for="id"
    >
      감상
    </label>
    <!-- v-model 대신 :value + @input // => 한글은 v-model 이 글자 조합이 끝나야 값을 바꿔서, 글자 수가 늦게 보인다 -->
    <textarea
      :id="id"
      class="input"
      rows="3"
      :value="content"
      :maxlength="CONTENT_MAX"
      :placeholder="placeholder"
      @input="content = $event.target.value"
    />
    <div class="foot">
      <!-- 감상은 공개를 전제로 쓰는 글이다 (US4) -->
      <p class="note">
        모두에게 공개됩니다
      </p>
      <p
        class="count"
        :class="{ full: length >= CONTENT_MAX }"
      >
        {{ length }} / {{ CONTENT_MAX }}
      </p>
    </div>

    <p
      v-if="error"
      class="error"
      role="alert"
    >
      {{ error }}
    </p>

    <div class="actions">
      <button
        v-if="cancelable"
        class="secondary"
        type="button"
        @click="emit('cancel')"
      >
        그만두기
      </button>
      <button
        class="primary"
        type="submit"
        :disabled="!canSubmit"
      >
        {{ submitLabel }}
      </button>
    </div>
  </form>
</template>

<script setup>
import { computed, ref, watch } from 'vue'

const CONTENT_MAX = 200   // 감상 최대 글자 수 (API 명세 ⑬: 1~200자)

const props = defineProps({
  id: { type: String, default: 'reflection' },
  initial: { type: String, default: '' },          // 고칠 때의 원래 글
  submitLabel: { type: String, default: '감상 남기기' },
  placeholder: { type: String, default: '이 작품 앞에서 떠오른 한 줄을 남겨 보세요' },
  cancelable: Boolean,                             // 고칠 때는 그만두기 버튼을 보인다
  busy: Boolean,                                   // 보내는 중이면 버튼을 끈다
  error: String,                                   // 보내지 못한 이유
  resetKey: Number,                                // 값이 바뀌면 입력을 비운다 (저장에 성공했을 때 부모가 올린다)
})

const emit = defineEmits(['submit', 'cancel'])

const content = ref(props.initial)
const length = computed(() => content.value.trim().length)
const canSubmit = computed(() => length.value >= 1 && length.value <= CONTENT_MAX && !props.busy)

watch(() => props.resetKey, () => {
  content.value = props.initial
})

const submit = function () {
  if (!canSubmit.value) return
  emit('submit', content.value.trim())
}
</script>

<style scoped>
.form {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.input {
  width: 100%;
  padding: 14px 18px;
  border: 1px solid var(--color-line);
  border-radius: 16px;
  background: var(--color-surface);
  color: var(--color-text);
  font: inherit;
  font-size: 17px;   /* 16px 보다 작으면 아이폰이 입력할 때 화면을 확대한다 */
  line-height: 1.6;
  outline: none;
  resize: vertical;
  transition: border-color 0.2s;
}

.input:focus {
  border-color: var(--color-text);
}

.foot {
  display: flex;
  justify-content: space-between;
  padding: 0 4px;
  font-size: 13px;
  color: var(--color-sub);
}

.foot p,
.error {
  margin: 0;
}

.count {
  font-variant-numeric: tabular-nums;
}

.count.full {
  color: var(--color-text);
}

.error {
  padding: 0 4px;
  font-size: 14px;
}

.actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 4px;
}

.primary,
.secondary {
  padding: 12px 28px;
  border-radius: 999px;
  font-size: 16px;
  transition: opacity 0.2s;
}

.primary {
  border: none;
  background: var(--color-text);
  color: var(--color-bg);
}

.primary:disabled {
  opacity: 0.25;
  cursor: default;
}

.secondary {
  border: 1px solid var(--color-line);
  background: var(--color-surface);
  color: var(--color-text);
}

/* 화면에는 안 보이고 화면 읽기 프로그램만 읽는 글자 */
.visually-hidden {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
}

/* 휴대폰: 버튼을 넓게 */
@media (max-width: 767px) {
  .primary {
    flex: 1;
  }
}
</style>
