// look.js

// 서비스 전체의 색·빛·재질 기준표 (룩 고정)
// => 2D 화면(CSS), 카드 이미지(canvas), 3D 전시실이 모두 여기 값을 쓴다. 색을 바꿀 때는 이 파일만 고친다
// 2D 화면은 앱을 시작할 때 applyLook() 이 CSS 변수(--color-...)로 넣는다

// ------------------------------------------------------------
// 글꼴
// ------------------------------------------------------------

// 애플 기기는 시스템 글꼴, 그 밖은 Pretendard·Noto Sans KR
export const FONT_FAMILY = "-apple-system, BlinkMacSystemFont, 'Apple SD Gothic Neo', 'Pretendard', 'Noto Sans KR', sans-serif"

// ------------------------------------------------------------
// 팔레트
// ------------------------------------------------------------

export const PALETTE = {
  // 2D 화면 (따뜻한 흰색 바탕 + 애플식 검정·회색 글자)
  bg: '#fbfbfa',          // 화면 바탕
  surface: '#ffffff',     // 입력창·보조 버튼처럼 바탕 위에 올라온 면
  text: '#1d1d1f',        // 본문, 주 버튼
  sub: '#6e6e73',         // 보조 글자
  line: '#e5e5e7',        // 선, 테두리

  // 3D 전시실 (메트로폴리탄 미술관 전시실 참고: 아이보리 벽, 그레이지 판넬, 밝은 오크 헤링본, 짙은 회색 조명기구)
  wall: '#ece6d6',        // 벽: 따뜻한 아이보리
  ceiling: '#f3efe6',     // 천장 = 3D 화면 바탕 (방 밖이 보여도 튀지 않게)
  floorTint: '#ffffff',   // 바닥 텍스처(밝은 오크 판자 색)에 곱하는 색 // => 흰색이면 텍스처 색 그대로
  trim: '#d6cebd',        // 웨인스코팅·걸레받이: 벽보다 한 톤 어두운 그레이지
  gap: '#c9c0ad',         // 천장과 벽 사이 띠: 그레이지 몰딩
  fixture: '#2b2b2d',     // 천장 레일·조명 머리·벤치 다리
  wood: '#3e2c23',        // 벤치 (짙은 호두나무색, 메트 전시실 벤치 참고)
  warmLight: '#fff1dc',   // 할로겐 빛: 빛 웅덩이, 조명 렌즈
  paper: '#fbfaf7',       // 캡션 판
  mat: '#f3f1ea',         // 액자 매트 종이
  shadow: '#000000',      // 그림자 (투명도로 세기를 정한다)
}

// ------------------------------------------------------------
// 빛 (3D) // => 조명은 2개(반구광 + 방향광), 그림자 계산 없음. 나머지 빛은 환경맵과 그려 넣은 빛 웅덩이
// ------------------------------------------------------------

export const LIGHTING = {
  // 반구광: 위는 흰빛, 아래는 바닥에서 반사된 따뜻한 빛
  hemisphere: { sky: '#ffffff', ground: '#d6cfc4', intensity: 2.0 },
  // 방향광: 거의 바로 위에서 조금 앞쪽으로 기울여 // => 정면 벽만 하얗게 뜨지 않게
  directional: { position: [0, 8, 3], intensity: 0.6 },
  // 환경맵 세기 // => 세면 벽이 하얗게 뜨고 바닥이 거울처럼 번들거린다
  environment: 0.25,
  // 작품 둘레 빛 웅덩이
  pool: { color: PALETTE.warmLight, opacity: 0.34 },
}

// ------------------------------------------------------------
// 재질 (3D) // => roughness 1 = 무광, 0 = 거울. metalness 1 = 금속
// ------------------------------------------------------------

export const MATERIALS = {
  floor: { color: PALETTE.floorTint, roughness: 1.6, normalScale: 0.6 },   // 거칠기 지도(평균 약 0.3)에 곱한다 -> 약 0.5, 칠한 마루의 은은한 광택
  wall: { color: PALETTE.wall, roughness: 0.95, normalScale: 0.25 },   // 노멀이 크면 콘크리트처럼 거칠어 보인다 (plaster_normal)
  ceiling: { color: PALETTE.ceiling, roughness: 1 },
  trim: { roughness: 0.7 },   // 칠한 나무 판넬
  fixture: { color: PALETTE.fixture, roughness: 0.5, metalness: 0.4 },
  wood: { color: PALETTE.wood, roughness: 0.45 },   // 칠한 원목처럼 은은한 광택
  paper: { color: PALETTE.paper, roughness: 0.9 },
  // 매트는 빛 웅덩이(벽에 붙은 평면)보다 앞에 있어 그 빛을 못 받는다 -> 스스로 조금 빛나게 (emissive)
  mat: { color: PALETTE.mat, roughness: 0.95, glow: 0.3 },
}

// 작품 분류(classification)별 액자 // => 실제 미술관처럼 유화는 두꺼운 테두리, 종이 작품은 얇은 테두리 + 흰 매트
// 블렌더 액자(아래 FRAME_MODELS)를 못 불러왔을 때와 회색 모드의 단순한 테두리에도 쓴다
// border: 테두리 폭(m), depth: 벽에서 튀어나온 두께, mat: 그림 둘레 매트 폭 (0이면 없음)
export const FRAMES = {
  // 유화: 차분한 금박 테두리, 매트 없음
  Paintings: { border: 0.09, depth: 0.07, mat: 0, color: '#a88a55', metalness: 0.7, roughness: 0.45 },
  // 소묘: 밝은 원목 + 넓은 매트
  Drawings: { border: 0.035, depth: 0.04, mat: 0.12, color: '#b89b74', metalness: 0, roughness: 0.65 },
  // 판화: 짙은 원목 + 넓은 매트
  Prints: { border: 0.035, depth: 0.04, mat: 0.12, color: '#4a3a2e', metalness: 0, roughness: 0.6 },
  // 사진: 얇은 검정 금속 + 매트
  Photographs: { border: 0.022, depth: 0.035, mat: 0.1, color: PALETTE.text, metalness: 0.5, roughness: 0.4 },
}

// 블렌더 액자 10종 (pipeline/blender/frames.py) // => 색은 텍스처에 들어 있고 tint 를 곱한다. '#ffffff' = 텍스처 색 그대로
export const FRAME_MODELS = {
  leaf: { tint: '#ffffff', normalScale: 1 },           // 넓은 잎 조각 금박
  ogee: { tint: '#ffffff', normalScale: 1 },           // 덩굴 조각 + 모서리 장식 금박
  swept: { tint: '#ffffff', normalScale: 1 },          // 조개 모서리, 물결 외곽선
  neoclassical: { tint: '#ffffff', normalScale: 1 },   // 잎 띠 + 구슬 줄
  cassetta: { tint: '#ffffff', normalScale: 1 },       // 꼬인 끈 두 줄 + 평평한 띠
  salvator: { tint: '#ffffff', normalScale: 1 },       // 갈색 몰딩 + 금빛 안쪽
  ripple: { tint: '#ffffff', normalScale: 1 },         // 흑단 잔물결 + 거북 등딱지 무늬
  ebony: { tint: '#ffffff', normalScale: 1 },          // 검은 흑단 + 금빛 안쪽 테두리
  astragal: { tint: '#ffffff', normalScale: 1 },       // 긴 구슬·짧은 구슬의 가는 금빛
  biedermeier: { tint: '#ffffff', normalScale: 1 },    // 단풍나무 무늬목
}

// 작품 종류별로 어울리는 액자 // => 종류마다 6종 이상이라 같은 종류로만 6점이 걸려도 겹치지 않는다
const PAPER_FRAMES = ['biedermeier', 'astragal', 'ebony', 'cassetta', 'ripple', 'salvator']
export const FRAME_CHOICES = {
  Paintings: ['swept', 'salvator', 'leaf', 'ripple', 'ogee', 'ebony', 'neoclassical', 'cassetta'],
  Drawings: PAPER_FRAMES,
  Prints: PAPER_FRAMES,
  Photographs: PAPER_FRAMES,
}
export const PAPER_FRAME_SCALE = 0.6   // 매트가 있는 종이 작품은 테두리를 가늘게

// 회색 모드 (/exhibitions/:id?look=gray) // => 재질·색·그려 넣은 빛을 끄고 구도와 가독성만 본다. 작품 그림은 그대로
export const GRAYBOX = {
  floor: '#9c9c9c',
  wall: '#c9c9c9',
  ceiling: '#d9d9d9',
  trim: '#b0b0b0',
  object: '#7a7a7a',    // 액자 테두리, 조명기구, 벤치
  mat: '#e0e0e0',
}

// 회색 모드에서 쓰는 무광 재질
export const grayMaterial = function (color) {
  return { color, roughness: 1, metalness: 0 }
}

// 작품 분류를 액자 종류로 바꾼다. 모르는 분류는 판화와 같게
// => Met 는 미국 유화의 분류를 비워 둔다. 패널화도 유화와 같은 액자를 쓴다
export const frameKind = function (classification) {
  if (!classification || classification === 'Paintings-Panels') return 'Paintings'
  return FRAMES[classification] ? classification : 'Prints'
}

// 분류에 맞는 액자를 돌려준다
export const frameFor = function (classification) {
  return FRAMES[frameKind(classification)]
}

// ------------------------------------------------------------
// CSS 변수로 넣기
// ------------------------------------------------------------

// CSS 에서 쓰는 이름 -> 값 // => 컴포넌트 <style> 은 var(--color-text) 처럼 쓴다
const CSS_VARIABLES = {
  '--font-family': FONT_FAMILY,
  '--color-bg': PALETTE.bg,
  '--color-surface': PALETTE.surface,
  '--color-text': PALETTE.text,
  '--color-sub': PALETTE.sub,
  '--color-line': PALETTE.line,
}

// 앱을 시작할 때 한 번 부른다 (main.js) // => <html> 에 변수를 넣어 모든 화면이 같은 값을 쓴다
export const applyLook = function () {
  const root = document.documentElement
  for (const [name, value] of Object.entries(CSS_VARIABLES)) {
    root.style.setProperty(name, value)
  }
}
