<template>
  <div class="field">
    <label
      class="label"
      :for="id"
    >
      {{ label }}
    </label>
    <!-- v-model 대신 :value + @input // => 한글은 v-model 이 글자 조합이 끝나야 값을 바꿔서, 버튼이 늦게 켜진다 -->
    <input
      :id="id"
      class="input"
      :class="{ invalid: errors.length > 0 }"
      :type="type"
      :value="modelValue"
      :maxlength="maxlength"
      :autocomplete="autocomplete"
      :aria-invalid="errors.length > 0"
      autocapitalize="off"
      spellcheck="false"
      @input="emit('update:modelValue', $event.target.value)"
    >
    <!-- 오류가 있으면 도움말 자리에 오류를 보인다 -->
    <p
      v-for="message in errors"
      :key="message"
      class="note error"
      role="alert"
    >
      {{ message }}
    </p>
    <p
      v-if="hint && errors.length === 0"
      class="note"
    >
      {{ hint }}
    </p>
  </div>
</template>

<script setup>
// 이름표·입력창·도움말(또는 오류)을 묶은 입력 한 칸. 부모는 v-model 로 값을 받는다
defineProps({
  id: String,
  label: String,
  modelValue: String,
  type: { type: String, default: 'text' },
  maxlength: Number,
  autocomplete: String,
  hint: String,
  errors: { type: Array, default: () => [] },   // 이 칸에 보일 오류 문구들
})

const emit = defineEmits(['update:modelValue'])
</script>

<style scoped>
.field {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.label {
  padding: 0 4px;
  font-size: 14px;
  color: var(--color-sub);
}

.input {
  width: 100%;
  padding: 14px 18px;
  border: 1px solid var(--color-line);
  border-radius: 14px;
  background: var(--color-surface);
  color: var(--color-text);
  font: inherit;
  font-size: 17px;   /* 16px 보다 작으면 아이폰이 입력할 때 화면을 확대한다 */
  outline: none;
  transition: border-color 0.2s;
}

.input:focus,
.input.invalid {
  border-color: var(--color-text);
}

.note {
  margin: 0;
  padding: 0 4px;
  font-size: 13px;
  color: var(--color-sub);
}

.note.error {
  color: var(--color-text);
}
</style>
