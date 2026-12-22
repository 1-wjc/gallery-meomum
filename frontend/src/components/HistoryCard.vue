<template>
  <section
    class="day"
    :aria-labelledby="`day-${day.date}`"
  >
    <h2
      :id="`day-${day.date}`"
      class="date"
    >
      {{ formatDay(day.date) }}
    </h2>

    <!-- 그날 다녀간 전시 -->
    <article
      v-for="exhibition in day.exhibitions"
      :key="exhibition.id"
      class="card"
    >
      <header class="head">
        <div class="heading">
          <h3 class="title">
            {{ exhibition.title }}
          </h3>
          <!-- 마음 입력 원문은 저장하지 않으므로 분위기 키워드만 보인다 -->
          <p class="keywords">
            {{ exhibition.mood_keywords.join(' · ') }}
          </p>
        </div>
        <RouterLink
          class="again"
          :to="{ name: 'GalleryView', params: { id: exhibition.id } }"
        >
          다시 보기
        </RouterLink>
      </header>

      <!-- 걸렸던 순서대로 작품 썸네일 -->
      <ul
        class="thumbs"
        aria-label="전시 작품"
      >
        <li
          v-for="(url, index) in exhibition.thumbnails"
          :key="index"
        >
          <img
            class="thumb"
            :src="artworkStore.imageSrc(url)"
            alt=""
            loading="lazy"
          >
        </li>
      </ul>

      <!-- 오늘의 한 점: 그 전시에서 고른 작품과 카드 한 줄. 누르면 작품 상세로 -->
      <RouterLink
        v-if="exhibition.card"
        class="pick"
        :to="{ name: 'ArtworkDetailView', params: { id: exhibition.card.artwork_id } }"
      >
        <img
          v-if="exhibition.card.image_url"
          class="pick-image"
          :src="artworkStore.imageSrc(exhibition.card.image_url)"
          alt=""
          loading="lazy"
        >
        <span class="pick-text">
          <span class="label">오늘의 한 점</span>
          <span class="line">{{ exhibition.card.line }}</span>
          <span class="pick-title">{{ exhibition.card.artwork_title }}</span>
        </span>
      </RouterLink>
    </article>

    <!-- 그날 남긴 감상 -->
    <article
      v-if="day.reflections.length > 0"
      class="card"
    >
      <h3 class="label">
        남긴 감상
      </h3>
      <ul class="reflections">
        <li
          v-for="reflection in day.reflections"
          :key="reflection.id"
          class="reflection"
        >
          <p class="content">
            {{ reflection.content }}
          </p>
          <p class="meta">
            <RouterLink
              class="artwork"
              :to="{ name: 'ArtworkDetailView', params: { id: reflection.artwork_id } }"
            >
              {{ reflection.artwork_title }}
            </RouterLink>
            <span class="likes">공감 {{ reflection.likes }}</span>
          </p>
        </li>
      </ul>
    </article>
  </section>
</template>

<script setup>
import { RouterLink } from 'vue-router'
import { formatDay } from '@/format'
import { useArtworkStore } from '@/stores/artworks'

// 마이페이지의 하루치 기록: 그날 다녀간 전시(작품 썸네일, 오늘의 한 점)와 남긴 감상
defineProps({
  day: Object,   // API 명세 ⑩ 의 하루 { date, exhibitions, reflections }
})

const artworkStore = useArtworkStore()
</script>

<style scoped>
.day {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.date {
  margin: 0 0 4px;
  padding: 0 4px;
  font-size: 17px;
  font-weight: 600;
}

.card {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 24px;
  border: 1px solid var(--color-line);
  border-radius: 20px;
  background: var(--color-surface);
}

.head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
}

.heading {
  min-width: 0;
}

.title {
  margin: 0;
  font-size: 20px;
  font-weight: 600;
  letter-spacing: -0.01em;
  overflow-wrap: anywhere;
}

.keywords {
  margin: 4px 0 0;
  font-size: 14px;
  color: var(--color-sub);
}

.again {
  flex: none;
  padding: 8px 16px;
  border: 1px solid var(--color-line);
  border-radius: 999px;
  color: var(--color-text);
  font-size: 14px;
  text-decoration: none;
}

/* 작품 6점을 한 줄에. 작품을 자르더라도 칸 크기를 맞춰 가지런히 보인다 */
.thumbs {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 8px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.thumb {
  display: block;
  width: 100%;
  aspect-ratio: 1;
  border-radius: 8px;
  object-fit: cover;
  background: var(--color-line);
}

.pick {
  display: flex;
  align-items: center;
  gap: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--color-line);
  color: var(--color-text);
  text-decoration: none;
}

.pick-image {
  flex: none;
  width: 72px;
  height: 72px;
  border-radius: 12px;
  object-fit: cover;
  background: var(--color-line);
}

.pick-text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.label {
  margin: 0;
  font-size: 13px;
  font-weight: 400;
  color: var(--color-sub);
}

.line {
  font-size: 17px;
  line-height: 1.5;
}

.pick-title {
  font-size: 13px;
  color: var(--color-sub);
  /* 긴 제목은 한 줄로 줄인다 */
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.reflections {
  display: flex;
  flex-direction: column;
  gap: 16px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.reflection + .reflection {
  padding-top: 16px;
  border-top: 1px solid var(--color-line);
}

.content {
  margin: 0;
  font-size: 17px;
  line-height: 1.7;
  white-space: pre-line;      /* 줄을 바꿔 쓴 감상은 그대로 보인다 */
  overflow-wrap: anywhere;
}

.meta {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  margin: 6px 0 0;
  font-size: 14px;
  color: var(--color-sub);
}

.artwork {
  min-width: 0;
  color: var(--color-sub);
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.likes {
  flex: none;
  font-variant-numeric: tabular-nums;
}

@media (max-width: 767px) {
  .card {
    padding: 20px;
  }

  .thumbs {
    gap: 6px;
  }
}
</style>
