<template>
  <figure class="today-card">
    <!-- 캔버스에 그린 카드를 이미지로 보여 준다 // => 화면에 보이는 카드와 저장되는 이미지가 똑같다 -->
    <img
      v-if="imageUrl"
      class="image"
      :src="imageUrl"
      :alt="altText"
    >
    <div
      v-else
      class="placeholder"
      aria-hidden="true"
    />
  </figure>
</template>

<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'

// 카드 크기 (px) // => 휴대폰 사진·SNS 에 맞는 세로 4:5
const CARD_WIDTH = 1080
const CARD_HEIGHT = 1350
const PADDING = 96
const IMAGE_BOTTOM = 860             // 작품 이미지 영역의 아래 끝
const TEXT_TOP = 940                 // 카드 한 줄이 시작하는 높이
const FONT_FAMILY = "-apple-system, BlinkMacSystemFont, 'Apple SD Gothic Neo', 'Pretendard', 'Noto Sans KR', sans-serif"
const COLORS = {
  background: '#fbfbfa',
  text: '#1d1d1f',
  sub: '#6e6e73',
  line: '#e5e5e7',
}
const JPEG_QUALITY = 0.92            // 저장 이미지 품질 // => PNG 보다 훨씬 가벼워 공유하기 좋다

const props = defineProps({
  card: Object,      // API 명세 ⑤ 응답 { exhibition_title, line, artwork: { title, artist_name, year, image_url } }
  apiUrl: String,    // 이미지 앞에 붙일 백엔드 주소
})
const emit = defineEmits(['rendered'])   // 다 그리면 이미지 파일(Blob)을 알린다 // => 저장·공유에 쓴다

const imageUrl = ref('')

const altText = computed(() => {
  const { title, artist_name } = props.card.artwork
  return `오늘의 한 점 카드: ${title}, ${artist_name || '작가 미상'}. ${props.card.line}`
})

// ------------------------------------------------------------
// 그리기 도우미
// ------------------------------------------------------------

// 이미지 주소를 불러와 다 받으면 돌려준다 (Promise)
const loadImage = function (src) {
  return new Promise((resolve, reject) => {
    const image = new Image()
    // 다른 주소(8000)의 이미지를 캔버스에 그리고 파일로 꺼내려면 CORS 요청으로 받아야 한다
    // => 안 하면 캔버스가 '오염'되어 toBlob 이 막힌다
    image.crossOrigin = 'anonymous'
    image.onload = () => resolve(image)
    image.onerror = reject
    image.src = src
  })
}

// 글을 maxWidth 안에 들어가게 줄로 나눈다. maxLines 를 넘으면 마지막 줄 끝을 '…'로 줄인다
// 띄어쓰기 단위로 나눈다 // => 한국어가 글자 중간에서 갈라지지 않게 (화면의 word-break: keep-all 과 같다)
const wrapText = function (ctx, text, maxWidth, maxLines) {
  const lines = []
  let current = ''
  for (const word of text.split(' ')) {
    const next = current ? `${current} ${word}` : word
    if (ctx.measureText(next).width <= maxWidth || !current) {
      current = next
    } else {
      lines.push(current)
      current = word
    }
  }
  if (current) lines.push(current)

  if (lines.length <= maxLines) return lines
  const kept = lines.slice(0, maxLines)
  let last = kept[maxLines - 1]
  while (last && ctx.measureText(`${last}…`).width > maxWidth) {
    last = last.slice(0, -1)
  }
  kept[maxLines - 1] = `${last}…`
  return kept
}

// 오늘 날짜 '2026. 12. 11.'
const todayText = function () {
  return new Date().toLocaleDateString('ko-KR')
}

// ------------------------------------------------------------
// 카드 그리기
// ------------------------------------------------------------

const drawCard = function (artworkImage) {
  const canvas = document.createElement('canvas')
  canvas.width = CARD_WIDTH
  canvas.height = CARD_HEIGHT
  const ctx = canvas.getContext('2d')
  const contentWidth = CARD_WIDTH - PADDING * 2
  const { title, artist_name, year } = props.card.artwork

  // 1. 배경
  ctx.fillStyle = COLORS.background
  ctx.fillRect(0, 0, CARD_WIDTH, CARD_HEIGHT)

  // 2. 작품 이미지: 비율을 지키며 영역 안에 맞추고 가운데에 둔다
  const areaHeight = IMAGE_BOTTOM - PADDING
  const scale = Math.min(contentWidth / artworkImage.width, areaHeight / artworkImage.height)
  const drawWidth = artworkImage.width * scale
  const drawHeight = artworkImage.height * scale
  const drawX = (CARD_WIDTH - drawWidth) / 2
  const drawY = PADDING + (areaHeight - drawHeight) / 2
  ctx.drawImage(artworkImage, drawX, drawY, drawWidth, drawHeight)

  // 3. 카드 한 줄 (가장 크게)
  ctx.fillStyle = COLORS.text
  ctx.font = `600 52px ${FONT_FAMILY}`
  ctx.textBaseline = 'top'
  let y = TEXT_TOP
  for (const line of wrapText(ctx, props.card.line, contentWidth, 3)) {
    ctx.fillText(line, PADDING, y)
    y += 72
  }

  // 4. 작품 정보 (작게, 회색)
  ctx.fillStyle = COLORS.sub
  ctx.font = `400 30px ${FONT_FAMILY}`
  y += 16
  const meta = [title, artist_name || '작가 미상', year].filter(Boolean).join(', ')
  for (const line of wrapText(ctx, meta, contentWidth, 2)) {
    ctx.fillText(line, PADDING, y)
    y += 44
  }

  // 5. 맨 아래: 구분선, 서비스 이름 · 전시 제목, 날짜
  const footerY = CARD_HEIGHT - PADDING
  ctx.fillStyle = COLORS.line
  ctx.fillRect(PADDING, footerY - 56, contentWidth, 2)
  ctx.fillStyle = COLORS.sub
  ctx.font = `400 26px ${FONT_FAMILY}`
  ctx.textBaseline = 'bottom'
  const date = todayText()
  const dateWidth = ctx.measureText(date).width
  const footer = wrapText(ctx, `갤러리 머묾 · ${props.card.exhibition_title}`, contentWidth - dateWidth - 32, 1)[0]
  ctx.fillText(footer, PADDING, footerY)
  ctx.textAlign = 'right'
  ctx.fillText(date, CARD_WIDTH - PADDING, footerY)

  return canvas
}

const render = function () {
  // 글꼴을 다 불러온 뒤에 그린다 // => 먼저 그리면 기본 글꼴로 그려진다
  Promise.all([document.fonts.ready, loadImage(`${props.apiUrl}${props.card.artwork.image_url}`)])
    .then(([, artworkImage]) => {
      const canvas = drawCard(artworkImage)
      canvas.toBlob(blob => {
        if (imageUrl.value) URL.revokeObjectURL(imageUrl.value)
        imageUrl.value = URL.createObjectURL(blob)   // Blob 을 <img> 에 쓸 수 있는 임시 주소로
        emit('rendered', blob)
      }, 'image/jpeg', JPEG_QUALITY)
    })
    .catch(err => console.log('[카드] 그리기 실패', err))
}

watch(() => props.card, render, { immediate: true })

onBeforeUnmount(() => {
  // 임시 주소를 풀어 메모리를 돌려준다
  if (imageUrl.value) URL.revokeObjectURL(imageUrl.value)
})
</script>

<style scoped>
.today-card {
  margin: 0;
  width: 100%;
  aspect-ratio: 4 / 5;
}

.image,
.placeholder {
  display: block;
  width: 100%;
  height: 100%;
  border-radius: 16px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.08);
}

.placeholder {
  background: var(--color-line);
  animation: shimmer 1.6s ease-in-out infinite;
}

@keyframes shimmer {
  0%,
  100% {
    opacity: 0.5;
  }

  50% {
    opacity: 1;
  }
}

@media (prefers-reduced-motion: reduce) {
  .placeholder {
    animation: none;
  }
}
</style>
