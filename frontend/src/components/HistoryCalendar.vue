<template>
  <section
    class="calendar"
    aria-label="기록 달력"
  >
    <header class="head">
      <button
        class="move"
        type="button"
        aria-label="이전 달"
        :disabled="month <= firstMonth"
        @click="month = moveMonth(month, -1)"
      >
        ‹
      </button>
      <h2
        class="month"
        aria-live="polite"
      >
        {{ monthTitle }}
      </h2>
      <button
        class="move"
        type="button"
        aria-label="다음 달"
        :disabled="month >= lastMonth"
        @click="month = moveMonth(month, 1)"
      >
        ›
      </button>
    </header>

    <div class="grid">
      <span
        v-for="name in WEEKDAYS"
        :key="name"
        class="weekday"
      >{{ name }}</span>

      <!-- 1일의 요일까지 빈칸 -->
      <span
        v-for="blank in blanks"
        :key="`blank-${blank}`"
      />

      <!-- 기록이 있는 날만 누를 수 있다 -->
      <template
        v-for="cell in cells"
        :key="cell.date"
      >
        <button
          v-if="cell.record"
          class="cell recorded"
          type="button"
          :class="{ selected: cell.date === selectedDate, today: cell.date === today }"
          :aria-label="cellLabel(cell)"
          :aria-pressed="cell.date === selectedDate"
          @click="selectedDate = cell.date"
        >
          {{ cell.day }}
        </button>
        <span
          v-else
          class="cell"
          :class="{ today: cell.date === today }"
        >{{ cell.day }}</span>
      </template>
    </div>

    <!-- 고른 날의 링크 모음 -->
    <div
      class="links"
      aria-live="polite"
    >
      <h3 class="date">
        {{ formatDay(selectedDate) }}
      </h3>
      <ul class="list">
        <li
          v-for="link in links"
          :key="link.key"
        >
          <RouterLink
            class="link"
            :class="{ wide: link.images.length > 1 }"
            :to="link.to"
          >
            <!-- 전시는 걸린 순서대로 6점, 오늘의 한 점과 감상은 그 작품 1점 -->
            <span
              v-if="link.images.length > 0"
              class="thumbs"
            >
              <img
                v-for="(url, index) in link.images"
                :key="index"
                class="thumb"
                :src="artworkStore.imageSrc(url)"
                alt=""
                loading="lazy"
              >
            </span>
            <span class="words">
              <span class="kind">{{ link.kind }}</span>
              <span class="text">{{ link.text }}</span>
            </span>
            <span
              class="arrow"
              aria-hidden="true"
            >›</span>
          </RouterLink>
        </li>
      </ul>
    </div>
  </section>
</template>

<script setup>
import { computed, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { formatDay } from '@/format'
import { useArtworkStore } from '@/stores/artworks'

// 마이페이지 위쪽의 달력: 기록이 있는 날을 누르면 그날의 전시·오늘의 한 점·감상으로 가는 링크를 모아 보인다
const props = defineProps({
  history: Array,   // API 명세 ⑩ 응답. 최근 날짜가 먼저이고, 비어 있지 않을 때만 이 달력을 보인다
})

const artworkStore = useArtworkStore()

const WEEKDAYS = ['일', '월', '화', '수', '목', '금', '토']

// (2026, 12, 5) -> '2026-12-05'. 날짜는 API 와 같은 글자로 다룬다 // => 크기 비교도 글자 그대로 된다
const dateText = function (year, month, day) {
  return `${year}-${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}`
}

// '2026-12', 1 -> '2027-01'
const moveMonth = function (monthText, step) {
  const [year, month] = monthText.split('-').map(Number)
  const moved = new Date(year, month - 1 + step, 1)
  return dateText(moved.getFullYear(), moved.getMonth() + 1, 1).slice(0, 7)
}

const now = new Date()
const today = dateText(now.getFullYear(), now.getMonth() + 1, now.getDate())

// 가장 최근 기록을 먼저 펼쳐 둔다 // => 들어오자마자 최근 링크가 보인다
const selectedDate = ref(props.history[0].date)
const month = ref(selectedDate.value.slice(0, 7))   // 보고 있는 달 '2026-12'

// 첫 기록이 있는 달부터 이번 달까지만 넘긴다
const firstMonth = computed(() => props.history[props.history.length - 1].date.slice(0, 7))
const lastMonth = computed(() => [props.history[0].date, today].sort()[1].slice(0, 7))

const monthTitle = computed(() => {
  const [year, monthNumber] = month.value.split('-').map(Number)
  return `${year}년 ${monthNumber}월`
})

const recordByDate = computed(() => Object.fromEntries(props.history.map(day => [day.date, day])))

// 1일이 수요일(3)이면 빈칸 3개
const blanks = computed(() => {
  const [year, monthNumber] = month.value.split('-').map(Number)
  return new Date(year, monthNumber - 1, 1).getDay()
})

const cells = computed(() => {
  const [year, monthNumber] = month.value.split('-').map(Number)
  const lastDay = new Date(year, monthNumber, 0).getDate()   // 다음 달 0일 = 이번 달 마지막 날
  return Array.from({ length: lastDay }, (_, index) => {
    const date = dateText(year, monthNumber, index + 1)
    return { day: index + 1, date, record: recordByDate.value[date] }
  })
})

const cellLabel = function (cell) {
  return `${formatDay(cell.date)}, 전시 ${cell.record.exhibitions.length}개, 감상 ${cell.record.reflections.length}개`
}

const links = computed(() => {
  const day = recordByDate.value[selectedDate.value]
  if (!day) return []
  const list = []
  // 전시마다 전시실 링크, 이어서 그 전시에서 고른 오늘의 한 점
  day.exhibitions.forEach(exhibition => {
    list.push({
      key: `exhibition-${exhibition.id}`,
      kind: '전시',
      text: exhibition.title,
      images: exhibition.thumbnails,
      to: { name: 'GalleryView', params: { id: exhibition.id } },
    })
    if (exhibition.card) {
      list.push({
        key: `card-${exhibition.id}`,
        kind: '오늘의 한 점',
        text: exhibition.card.artwork_title,
        images: [exhibition.card.image_url].filter(Boolean),   // 화면에 쓸 수 없는 이미지면 빈 문자열이 온다
        to: { name: 'ArtworkDetailView', params: { id: exhibition.card.artwork_id } },
      })
    }
  })
  day.reflections.forEach(reflection => {
    list.push({
      key: `reflection-${reflection.id}`,
      kind: '남긴 감상',
      text: reflection.content,
      images: [reflection.image_url].filter(Boolean),
      to: { name: 'ArtworkDetailView', params: { id: reflection.artwork_id } },
    })
  })
  return list
})
</script>

<style scoped>
.calendar {
  padding: 24px;
  border: 1px solid var(--color-line);
  border-radius: 20px;
  background: var(--color-surface);
}

.head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.month {
  margin: 0;
  font-size: 17px;
  font-weight: 600;
}

.move {
  width: 44px;
  height: 44px;
  border: none;
  background: none;
  color: var(--color-text);
  font-size: 24px;
  line-height: 1;
}

.move:disabled {
  opacity: 0.25;
  cursor: default;
}

.grid {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  row-gap: 4px;
  justify-items: center;
  margin-top: 8px;
}

.weekday {
  padding: 4px 0;
  font-size: 13px;
  color: var(--color-sub);
}

.cell {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  max-width: 44px;
  aspect-ratio: 1;
  padding: 0;
  border: none;
  border-radius: 50%;
  background: none;
  color: var(--color-sub);
  font-size: 15px;
  font-variant-numeric: tabular-nums;
}

.today {
  box-shadow: inset 0 0 0 1px var(--color-line);
}

.recorded {
  color: var(--color-text);
  font-weight: 600;
}

/* 기록이 있는 날의 점 */
.recorded::after {
  content: '';
  position: absolute;
  bottom: 8%;   /* 작은 화면에서 칸이 줄어도 숫자에 닿지 않게 */
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: currentColor;
}

.recorded:hover {
  background: var(--color-line);
}

.recorded.selected {
  background: var(--color-text);
  color: var(--color-bg);
}

.links {
  margin-top: 16px;
  padding-top: 20px;
  border-top: 1px solid var(--color-line);
}

.date {
  margin: 0 0 4px;
  font-size: 15px;
  font-weight: 600;
}

.list {
  margin: 0;
  padding: 0;
  list-style: none;
}

.link {
  display: flex;
  align-items: center;
  gap: 12px;
  min-height: 44px;   /* 누르는 영역 */
  padding: 10px 0;
  color: var(--color-text);
  font-size: 15px;
  text-decoration: none;
}

.link:hover .text {
  text-decoration: underline;
  text-underline-offset: 3px;
}

/* 전시: 제목 아래에 작품 6점을 한 줄로 */
.link.wide {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
}

.thumbs {
  flex: none;
}

.wide .thumbs {
  grid-row: 2;
  grid-column: 1 / -1;
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 48px));
  gap: 6px;
}

.thumb {
  display: block;
  width: 48px;
  max-width: 100%;
  aspect-ratio: 1;
  border-radius: 8px;
  object-fit: cover;
  background: var(--color-line);
}

.words {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.kind {
  font-size: 13px;
  color: var(--color-sub);
}

.text {
  /* 긴 제목과 감상은 한 줄로 줄인다 */
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.arrow {
  flex: none;
  color: var(--color-sub);
}

@media (max-width: 767px) {
  .calendar {
    padding: 16px;
  }
}
</style>
