// components/gallery/textures.js

// 전시실 텍스처 // => 사진 텍스처는 바닥 헤링본·벽 회벽 결·벤치 원목뿐이고, 나머지는 canvas 로 그려 파일 없이 만든다
import { CanvasTexture, RepeatWrapping, SRGBColorSpace, TextureLoader } from 'three'
import { FONT_FAMILY, PALETTE } from '@/look'

// 바닥 헤링본 원목: ambientCG 'WoodFloor012' (CC0) 의 판자 틈(그늘 지도)으로 새로 만든 결 없는 텍스처 // => public/textures/ 에서 제공한다
// 색은 밝은 오크(판자마다 밝기 ±12%) + 판자 틈 (나뭇결 없음). look.js 의 floorTint(흰색 = 그대로)와 곱해 쓴다
const FLOOR_URL = {
  color: '/textures/floor_color.jpg',
  normal: '/textures/floor_normal.jpg',
  roughness: '/textures/floor_roughness.jpg',
}
const FLOOR_TILE = { width: 2.4, height: 2.4 }   // 텍스처 한 장이 덮는 크기(m) // => 판자 배치 2×2 라 판자 한 장은 약 38×6cm (사진 속 마루처럼 촘촘하게)

// 벽 회벽 결: ambientCG 'Concrete034' (CC0) 의 노멀 지도만 약하게 쓴다
const PLASTER_URL = { normal: '/textures/plaster_normal.jpg' }
const PLASTER_TILE = { width: 2, height: 1 }     // 이미지 비율 2:1 과 맞춘다

// 벤치 원목: ambientCG 'Wood051' (CC0) // => 색은 흑백 결 무늬라 look.js 의 wood 색과 곱해 쓴다
// 반복 크기(한 장이 덮는 길이)는 블렌더가 펴 둔 UV 가 정한다 (pipeline/blender/bench.py 의 TILE)
const WOOD_URL = {
  color: '/textures/wood_color.jpg',
  normal: '/textures/wood_normal.jpg',
  roughness: '/textures/wood_roughness.jpg',
}
const MAX_ANISOTROPY = 8   // 비스듬히 본 바닥이 뭉개지지 않게. 이보다 높여도 차이가 작고 느려진다

// ------------------------------------------------------------
// 사진 텍스처 (바닥, 벽, 벤치)
// ------------------------------------------------------------

// 색·노멀·거칠기 지도를 다 불러온 뒤 { color, normal, roughness } 로 돌려준다 (Promise, urls 에 있는 것만)
// => 이미지가 오기 전에 clone 하면 빈 텍스처를 올리려다 경고가 난다. 다 받은 뒤에 복사본을 만든다
const loadMaps = async function (renderer, urls) {
  const loader = new TextureLoader()
  const anisotropy = Math.min(MAX_ANISOTROPY, renderer.capabilities.getMaxAnisotropy())
  const textures = {}
  const entries = Object.entries(urls)
  const loaded = await Promise.all(entries.map(([, url]) => loader.loadAsync(url)))
  for (const [index, [key]] of entries.entries()) {
    const texture = loaded[index]
    texture.wrapS = RepeatWrapping   // 넓은 면에 바둑판처럼 반복해서 깐다
    texture.wrapT = RepeatWrapping
    texture.anisotropy = anisotropy
    textures[key] = texture
  }
  // 색 사진만 sRGB // => 노멀·거칠기는 색이 아니라 숫자라서 그대로 읽어야 한다
  if (textures.color) textures.color.colorSpace = SRGBColorSpace
  return textures
}

// 바닥 헤링본 3장 + 벽 회벽 노멀 1장 -> { floor: { color, normal, roughness }, plaster: { normal } }
export const loadRoomMaps = async function (renderer) {
  const [floor, plaster] = await Promise.all([loadMaps(renderer, FLOOR_URL), loadMaps(renderer, PLASTER_URL)])
  return { floor, plaster }
}

export const loadWood = function (renderer) {
  return loadMaps(renderer, WOOD_URL)
}

// 구운 빛 (pipeline/blender/gallery_light.py) // => 면마다 받는 빛의 세기. 색 텍스처와 달리 면 전체에 한 번만 펼친다
const LIGHT_NAMES = ['floor', 'ceiling', 'back', 'side', 'bench']

// 빛 이미지를 모두 불러와 { floor, ceiling, back, left, right, bench } 로 돌려준다. 하나라도 실패하면 null
export const loadLightMaps = async function (renderer) {
  try {
    const loader = new TextureLoader()
    const loaded = await Promise.all(LIGHT_NAMES.map(name => loader.loadAsync(`/textures/light_${name}.webp`)))
    const maps = {}
    LIGHT_NAMES.forEach((name, index) => {
      maps[name] = loaded[index]
      maps[name].colorSpace = SRGBColorSpace   // 어두운 단계를 촘촘히 담으려고 sRGB 로 저장했다
    })
    // 바닥은 비스듬히 보여서 그대로 두면 차단봉의 가는 그림자가 뭉개진다
    maps.floor.anisotropy = Math.min(MAX_ANISOTROPY, renderer.capabilities.getMaxAnisotropy())
    maps.bench.flipY = false   // glb 모델의 UV 는 위아래가 반대다
    maps.bench.channel = 1     // 첫 번째 UV 는 나뭇결, 두 번째가 빛
    // 방은 좌우가 같다 // => 왼쪽 벽 이미지를 뒤집어 오른쪽 벽에 쓴다
    maps.left = maps.side
    maps.right = maps.side.clone()
    maps.right.wrapS = RepeatWrapping
    maps.right.repeat.x = -1
    maps.right.offset.x = 1
    delete maps.side
    return maps
  } catch (err) {
    console.log('[구운 빛 불러오기 실패]', err)
    return null
  }
}

// 면 크기(m)에 맞게 반복 횟수를 정한 복사본을 돌려준다
// => clone 은 이미지(source)를 함께 쓰므로 그래픽 메모리에는 한 번만 올라간다
const tiled = function (texture, width, height, tile) {
  const copy = texture.clone()
  copy.repeat.set(width / tile.width, height / tile.height)
  return copy
}

export const tiledFloor = function (texture, width, height) {
  return tiled(texture, width, height, FLOOR_TILE)
}

export const tiledPlaster = function (texture, width, height) {
  return tiled(texture, width, height, PLASTER_TILE)
}

// ------------------------------------------------------------
// canvas 로 그리는 텍스처
// ------------------------------------------------------------

const makeCanvas = function (width, height) {
  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  return canvas
}

// 모서리 그늘 (앰비언트 오클루전) // => 벽과 바닥이 만나는 곳은 빛이 덜 들어 살짝 어둡다
// edges: { top, bottom, left, right } 각 가장자리의 어둡기(0~1). size: 그늘이 번지는 폭(0~0.5, 면 크기 대비)
export const makeEdgeShade = function (edges, size = 0.12) {
  const SIDE = 256
  const canvas = makeCanvas(SIDE, SIDE)
  const ctx = canvas.getContext('2d')
  ctx.fillStyle = '#ffffff'   // aoMap 은 흰색 = 그늘 없음, 검은색 = 빛이 전혀 안 듦
  ctx.fillRect(0, 0, SIDE, SIDE)

  const spread = SIDE * size
  // [가장자리, 그라데이션 시작점, 끝점, 칠할 영역]
  const sides = [
    ['top', [0, 0, 0, spread], [0, 0, SIDE, spread]],
    ['bottom', [0, SIDE, 0, SIDE - spread], [0, SIDE - spread, SIDE, spread]],
    ['left', [0, 0, spread, 0], [0, 0, spread, SIDE]],
    ['right', [SIDE, 0, SIDE - spread, 0], [SIDE - spread, 0, spread, SIDE]],
  ]
  for (const [side, line, rect] of sides) {
    const strength = edges[side]
    if (!strength) continue
    const gradient = ctx.createLinearGradient(...line)
    gradient.addColorStop(0, `rgba(0, 0, 0, ${strength})`)
    gradient.addColorStop(0.35, `rgba(0, 0, 0, ${strength * 0.4})`)   // 모서리 바로 옆에서 빠르게 옅어진다
    gradient.addColorStop(1, 'rgba(0, 0, 0, 0)')
    ctx.fillStyle = gradient
    ctx.fillRect(...rect)
  }
  return new CanvasTexture(canvas)
}

// 부드러운 그림자 // => 그림자 계산(shadow map) 없이 물건 아래·뒤에 흐린 사각형을 깐다
// 흐림은 shadowBlur 로 낸다 // => ctx.filter 는 사파리 일부 버전이 지원하지 않는다
export const makeSoftShadow = function (blur = 18) {
  const SIDE = 128
  const canvas = makeCanvas(SIDE, SIDE)
  const ctx = canvas.getContext('2d')
  // 사각형은 canvas 밖에 그리고 그림자만 안쪽으로 옮겨 온다 // => 흐린 그림자만 남는다
  ctx.shadowColor = 'rgba(0, 0, 0, 1)'
  ctx.shadowBlur = blur
  ctx.shadowOffsetX = SIDE * 2
  ctx.fillRect(blur * 1.5 - SIDE * 2, blur * 1.5, SIDE - blur * 3, SIDE - blur * 3)
  return new CanvasTexture(canvas)
}

// 캡션 판 // => 미술관 작품 옆 흰 판처럼 제목·작가·연도를 적는다
export const LABEL_SIZE = { width: 0.26, height: 0.13 }   // 판 크기(m)
export const LABEL_GAP = 0.14   // 액자 오른쪽 끝과 판 사이(m)
const LABEL_PX = 512                                       // 판 가로 해상도 // => 다가가서 읽을 만큼만

// 긴 제목을 maxWidth 안에서 줄바꿈하고, maxLines 를 넘으면 말줄임표로 자른다
const wrapText = function (ctx, text, maxWidth, maxLines) {
  const lines = []
  let line = ''
  for (const word of text.split(' ')) {
    const next = line ? `${line} ${word}` : word
    if (ctx.measureText(next).width <= maxWidth) {
      line = next
      continue
    }
    if (line) lines.push(line)
    line = word
  }
  if (line) lines.push(line)
  if (lines.length <= maxLines) return lines
  const kept = lines.slice(0, maxLines)
  let last = kept[maxLines - 1]
  while (last && ctx.measureText(`${last}…`).width > maxWidth) last = last.slice(0, -1)
  kept[maxLines - 1] = `${last}…`
  return kept
}

// 캡션 판 텍스처. artwork 가 null 이면 글자 없는 빈 판 // => 처음 1분은 작품 정보를 보이지 않는다
export const makeLabel = function (artwork) {
  const width = LABEL_PX
  const height = Math.round(LABEL_PX * LABEL_SIZE.height / LABEL_SIZE.width)
  const canvas = makeCanvas(width, height)
  const ctx = canvas.getContext('2d')
  const PAD = 34

  ctx.fillStyle = PALETTE.paper
  ctx.fillRect(0, 0, width, height)
  if (!artwork) return makeTexture(canvas)

  // 작가 (작자 미상이면 빈 문자열이 오므로 줄을 비운다)
  ctx.fillStyle = PALETTE.text
  ctx.textBaseline = 'top'
  ctx.font = `600 28px ${FONT_FAMILY}`
  ctx.fillText(artwork.artist_name || 'Unknown artist', PAD, PAD, width - PAD * 2)

  // 제목 (기울임, 최대 2줄)
  ctx.font = `italic 400 26px ${FONT_FAMILY}`
  const titleLines = wrapText(ctx, artwork.title || '', width - PAD * 2, 2)
  titleLines.forEach((text, index) => ctx.fillText(text, PAD, PAD + 44 + index * 34))

  // 연도 · 분류
  ctx.fillStyle = PALETTE.sub
  ctx.font = `400 22px ${FONT_FAMILY}`
  const meta = [artwork.year, artwork.classification].filter(Boolean).join(' · ')
  ctx.fillText(meta, PAD, height - PAD - 22, width - PAD * 2)
  return makeTexture(canvas)
}

const makeTexture = function (canvas) {
  const texture = new CanvasTexture(canvas)
  texture.colorSpace = SRGBColorSpace
  return texture
}
