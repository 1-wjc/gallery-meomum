// components/gallery/quality.js
// 기기 성능에 맞춰 그리는 양을 정한다 // => 저사양 노트북·휴대폰에서도 부드럽게 (NF04)

export const MAX_RATIO = 2   // 화면 1px 을 그리는 점의 최대 배율 // => 3배 화면(휴대폰)도 2배면 충분히 선명하다

// 지금 화면의 배율 (1 ~ MAX_RATIO)
export const fullRatio = () => Math.min(Math.max(window.devicePixelRatio, 1), MAX_RATIO)

// ------------------------------------------------------------
// 움직이는 동안의 해상도
// ------------------------------------------------------------

const STEPS = [1, 0.75, 0.55]   // 전체 해상도에 곱하는 값. 느리면 한 단계씩 내린다
const SLOW_FRAME = 1 / 38       // 한 장을 그리는 데 이보다 오래 걸리면(초당 38장 미만) 느린 것으로 본다
const SAMPLE = 8                // 몇 장의 평균으로 판단할지 // => 한두 번 끊긴 것으로 낮추지 않게
const HICCUP = 0.25             // 이보다 긴 간격은 다른 탭에 다녀온 것이라 세지 않는다 (초)

let step = 0   // 전시실을 나갔다 와도 기억한다 // => 같은 기기에서 다시 재지 않게

export const movingScale = () => STEPS[step]

// 움직이는 동안 매 장마다 걸린 시간을 받아, 느리면 단계를 내린다. 내렸으면 true
export const makeSpeedWatch = function () {
  let total = 0
  let count = 0
  return {
    reset() {
      total = 0
      count = 0
    },
    add(delta) {
      if (delta > HICCUP) return false
      total += delta
      count += 1
      if (count < SAMPLE) return false
      const isSlow = total / count > SLOW_FRAME
      this.reset()
      if (!isSlow || step === STEPS.length - 1) return false
      step += 1
      // 해상도를 끝까지 낮춰도 모자라면 유리 판의 흐림도 끈다 (GlassPanel) // => 느린 기기에서는 3D 보다 흐림이 더 무겁다
      if (step === STEPS.length - 1) document.documentElement.classList.add('slow-device')
      return true
    },
  }
}

// ------------------------------------------------------------
// 작품 이미지 크기
// ------------------------------------------------------------

const SOURCE_MAX = 2048   // 서버가 주는 이미지의 최대 크기
const ART_MARGIN = 1.5    // 작품은 화면 짧은 변보다 작게 보인다. 가로로 긴 작품까지 여유를 둔 배율

// 작품 이미지의 긴 변을 몇 px 까지 쓸지 // => 휴대폰(390px, 2배)은 1170px. 2048px 그대로 올리면 그래픽 메모리를 3배 쓴다
// 창이 아니라 기기 화면으로 정한다 // => 창을 키워도 흐려지지 않게
const imageLimit = function () {
  const short = Math.min(window.screen.width, window.screen.height)
  return Math.min(SOURCE_MAX, Math.round(short * fullRatio() * ART_MARGIN))
}

// 이미지가 기기에 필요한 것보다 크면 줄인 canvas 를, 아니면 그대로 돌려준다
export const fitImage = function (image) {
  const scale = imageLimit() / Math.max(image.width, image.height)
  if (scale > 0.9) return image   // 조금 큰 정도면 그대로 // => 다시 그리느라 흐려지지 않게
  const canvas = document.createElement('canvas')
  canvas.width = Math.round(image.width * scale)
  canvas.height = Math.round(image.height * scale)
  const ctx = canvas.getContext('2d')
  ctx.imageSmoothingQuality = 'high'
  ctx.drawImage(image, 0, 0, canvas.width, canvas.height)
  return canvas
}
