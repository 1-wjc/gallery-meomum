// look.js

// 서비스 전체의 색·빛·재질 기준표 (룩 고정)
// => 2D 화면(CSS), 카드 이미지(canvas), 3D 전시실이 모두 여기 값을 쓴다. 색을 바꿀 때는 이 파일만 고친다
// 2D 화면은 앱을 시작할 때 applyLook() 이 CSS 변수(--color-...)로 넣는다

// ------------------------------------------------------------
// 글꼴
// ------------------------------------------------------------

// 애플 기기는 시스템 글꼴, 그 밖은 Pretendard·Noto Sans KR
export const FONT_FAMILY = "-apple-system, BlinkMacSystemFont, 'Apple SD Gothic Neo', 'Pretendard', 'Noto Sans KR', sans-serif"

// 입장 화면, 전시실 뼈대, 오늘의 한 점의 제목·안내·버튼은 HS활공굴림 보통 (제목의 '갤러리'와 같은 글꼴, style.css 의 @font-face)
// => 작품·작가 이름에는 쓰지 않는다. é, ö 같은 글자가 없어 그 글자만 다른 글꼴로 보인다
export const ENTRANCE_FONT_FAMILY = `'HS Hwalgong Gulim', ${FONT_FAMILY}`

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

  // 리퀴드 글래스 (입장 화면, GlassPanel.vue)
  glassFill: 'rgba(255, 255, 255, 0.14)',     // 유리 판 색 // => 진할수록 글자가 잘 읽히고, 옅을수록 뒤가 잘 비친다
  glassSolid: 'rgba(226, 214, 197, 0.93)',    // 느린 기기의 유리 판 // => 흐림 없이도 글자가 읽히게, 비치던 벽 색으로
  glassInner: 'rgba(255, 255, 255, 0.28)',    // 유리 위의 입력창·감정 카드
  glassText: '#3a3a3d',                       // 유리 위의 보조 글자 // => sub 는 비치는 색 위에서 흐려 보인다
  glassLine: 'rgba(0, 0, 0, 0.14)',           // 유리 위의 가는 선
  glassRim: 'rgba(255, 255, 255, 0.95)',      // 빛을 받은 가장자리
  glassGlow: 'rgba(255, 255, 255, 0.28)',     // 가장자리 안쪽에 번지는 빛
  glassShadow: 'rgba(20, 40, 70, 0.16)',      // 유리 아래 그림자
  // 흰 화면 위의 유리 (오늘의 한 점 버튼) // => 비칠 것이 없어 두께를 그려 준다
  glassTop: 'rgba(250, 251, 253, 0.9)',
  glassBottom: 'rgba(222, 228, 236, 0.75)',
  glassEdge: 'rgba(60, 80, 110, 0.13)',       // 바깥 테두리
  glassDepth: 'rgba(60, 85, 120, 0.3)',       // 안쪽 그늘

  // 3D 전시실 (메트로폴리탄 미술관 전시실 참고: 아이보리 벽, 그레이지 판넬, 밝은 오크 헤링본, 짙은 회색 조명기구)
  wall: '#ece6d6',        // 벽: 따뜻한 아이보리
  ceiling: '#f3efe6',     // 천장
  dim: '#54483b',         // 3D 화면 바탕: 조명 켜진 천장의 어두운 색 // => 방을 불러오는 동안 밝은 바탕이 번쩍이지 않게
  floorTint: '#ffffff',   // 바닥 텍스처(밝은 오크 판자 색)에 곱하는 색 // => 흰색이면 텍스처 색 그대로
  trim: '#d6cebd',        // 웨인스코팅·걸레받이: 벽보다 한 톤 어두운 그레이지
  gap: '#c9c0ad',         // 천장과 벽 사이 띠: 그레이지 몰딩
  fixture: '#2b2b2d',     // 천장 레일·조명 머리·벤치 다리
  steel: '#8a7b68',       // 작품 앞 차단봉: 방의 빛에 물든 어두운 스테인리스
  cord: '#4a453f',        // 차단봉 사이의 가는 줄
  wood: '#3e2c23',        // 벤치 (짙은 호두나무색, 메트 전시실 벤치 참고)
  warmLight: '#fff1dc',   // 할로겐 빛: 조명 렌즈
  paper: '#fbfaf7',       // 캡션 판
  mat: '#f3f1ea',         // 액자 매트 종이
  shadow: '#000000',      // 그림자 (투명도로 세기를 정한다)
}

// 전시실 뼈대 (GallerySkeleton.vue): 3D 전시실을 불러오는 동안 같은 자리에 보이는 면
// [밝을 때, 어두울 때] // => 햇살 드는 입장 화면에서 어두운 전시실로 넘어가도록, 기다리는 동안 왼쪽 색에서 오른쪽 색으로 바뀐다
export const SKELETON = {
  ceiling: ['#fbf7ef', '#3f362c'],
  back: ['#f7f0e4', '#55493d'],
  side: ['#f1e8d9', '#4d4237'],
  trim: ['#e9dfcd', '#463c32'],        // 벽 아래 판넬, 천장 몰딩
  floor: ['#e3d5be', '#392f26'],
  frame: ['#cdbda3', '#efe6d6'],       // 액자·캡션 자리 // => 어두워지면 흰빛으로 뒤집혀 그림이 걸릴 곳만 남는다
  frameDim: ['#ddd0ba', '#b9ad9b'],    // 깜빡일 때 frame 과 오가는 색
  bench: ['#cdbda3', '#8c7f6e'],       // 벤치 윗면, 천장 레일
  benchDark: ['#bcab90', '#716556'],   // 벤치 앞면·다리
  text: [PALETTE.text, '#f3ebdd'],
  shade: '#75695a',                    // 작품 조명이 켜지기 전의 벽 // => 구운 빛에서 조명이 안 닿은 벽의 색과 맞춘다
}

// ------------------------------------------------------------
// 빛 (3D) // => 방은 블렌더로 미리 계산한 빛 이미지(textures/light_*.webp)로 밝힌다. 웹에서 켜는 조명은 없다
// 조명 위치·세기는 pipeline/blender/gallery_light.py 에서 바꾸고 다시 굽는다
// ------------------------------------------------------------

export const LIGHTING = {
  // 구운 빛의 세기 // => 1 이면 조명 바로 아래 벽이 PALETTE 색 그대로. 방 전체를 밝히거나 어둡게 할 때 바꾼다
  baked: 1,
  bench: 1.6,   // 벤치만 더 밝게 // => 짙은 나무라 그대로 두면 까맣게 뭉쳐 결이 안 보인다
  // 구운 방을 비추는 반사 세기 (바닥·벤치의 은은한 광택)
  reflection: 0.5,
  // 액자가 받는 빛 // => 액자는 전시마다 달라 빛을 구울 수 없어서 환경맵으로 밝힌다
  frame: 0.6,

  // 아래는 회색 모드와, 구운 빛을 불러오지 못했을 때만 쓴다
  // 반구광: 위는 흰빛, 아래는 바닥에서 반사된 따뜻한 빛
  hemisphere: { sky: '#ffffff', ground: '#d6cfc4', intensity: 2.0 },
  // 방향광: 거의 바로 위에서 조금 앞쪽으로 기울여 // => 정면 벽만 하얗게 뜨지 않게
  directional: { position: [0, 8, 3], intensity: 0.6 },
  environment: 0.25,   // 환경맵 세기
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
  steel: { color: PALETTE.steel, roughness: 0.35, metalness: 0.9 },
  cord: { color: PALETTE.cord, roughness: 0.9 },
  wood: { color: PALETTE.wood, roughness: 0.45 },   // 칠한 원목처럼 은은한 광택
  paper: { color: PALETTE.paper, roughness: 0.9, shade: '#d2ccc0' },   // shade: 어두운 방에서 캡션만 하얗게 뜨지 않게 곱하는 색
  // 매트는 구운 빛을 받지 못한다 -> glow 만큼 스스로 빛나게 (1 이면 종이 색 그대로)
  mat: { color: PALETTE.mat, roughness: 0.95, glow: 0.72 },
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
  // 동양 족자·두루마리: 액자 없이 벽에 바로 건다 (아래 isScroll)
  Scroll: { border: 0, depth: 0, mat: 0 },
}

// 블렌더 액자 28종 (pipeline/blender/frames.py) // => 색은 텍스처에 들어 있고 tint 를 곱한다. '#ffffff' = 텍스처 색 그대로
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
  // 아래 18종은 12/22 추가
  bologna: { tint: '#ffffff', normalScale: 1 },             // 비탈을 덮은 아칸서스 리버스 (볼로냐)
  lombard: { tint: '#ffffff', normalScale: 1 },             // 덩굴 소용돌이 조각 (롬바르디아)
  barbizon: { tint: '#ffffff', normalScale: 1 },            // 바깥에 두꺼운 잎 (바르비종)
  louis14: { tint: '#ffffff', normalScale: 1 },             // 모서리·가운데 카르투슈 (영국)
  rosewood: { tint: '#ffffff', normalScale: 1 },            // 자단 무늬목 오지 (남독일)
  sienese: { tint: '#ffffff', normalScale: 1 },             // 점을 찍은 작은 금박 (시에나)
  flemish: { tint: '#ffffff', normalScale: 1 },             // 빗금 바탕 + C자 소용돌이 (플랑드르)
  florentine: { tint: '#ffffff', normalScale: 1 },          // 찍은 바탕 + 덩굴 (피렌체)
  empire: { tint: '#ffffff', normalScale: 1 },              // 종려잎 띠 + 오목면 (영국 엠파이어)
  milan: { tint: '#ffffff', normalScale: 1 },               // 윤을 낸 흑단 (밀라노)
  german: { tint: '#ffffff', normalScale: 1 },              // 리본 감은 몰딩 + 구슬 (독일)
  emilia: { tint: '#ffffff', normalScale: 1 },              // 월계수·달걀과 화살촉·구슬 (에밀리아)
  ovolo: { tint: '#ffffff', normalScale: 1 },               // 큰 볼록 몰딩의 소용돌이 잎 (프랑스)
  rope: { tint: '#ffffff', normalScale: 1 },                // 아케이드 테두리 + 높은 꼰 밧줄 (남프랑스)
  laurel: { tint: '#ffffff', normalScale: 1 },              // 호두나무 + 월계수 다발 (로마)
  provence: { tint: '#ffffff', normalScale: 1 },            // 잔 홈줄 + 구슬, 은금박 (남프랑스)
  reverse_corner: { tint: '#ffffff', normalScale: 1 },      // 모서리에 그은 잎, 은박 리버스 (남이탈리아)
  twisted: { tint: '#ffffff', normalScale: 1 },             // 감아 도는 아칸서스 (베네치아)
}

// 작품 종류별로 어울리는 액자 // => 종류마다 6종 이상이라 같은 종류로만 6점이 걸려도 겹치지 않는다
const PAPER_FRAMES = ['biedermeier', 'sienese', 'astragal', 'rosewood', 'ebony', 'provence', 'cassetta', 'milan', 'ripple', 'german', 'salvator', 'laurel']
export const FRAME_CHOICES = {
  Paintings: ['swept', 'bologna', 'salvator', 'barbizon', 'lombard', 'leaf', 'louis14', 'flemish', 'ripple', 'florentine', 'empire',
    'ogee', 'emilia', 'ebony', 'ovolo', 'rope', 'neoclassical', 'reverse_corner', 'twisted', 'cassetta'],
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

// 족자·두루마리인지 (기법·재료에 'scroll') // => 비단 표구가 이미 테두리 역할을 해서, 금박 액자를 씌우면 어색하다
// => 분류만으로는 못 가린다: 족자도 분류가 Paintings 다
export const isScroll = function (artwork) {
  return /scroll/i.test(artwork.medium || '')
}

// ------------------------------------------------------------
// CSS 변수로 넣기
// ------------------------------------------------------------

// CSS 에서 쓰는 이름 -> 값 // => 컴포넌트 <style> 은 var(--color-text) 처럼 쓴다
const CSS_VARIABLES = {
  '--font-family': FONT_FAMILY,
  '--font-family-entrance': ENTRANCE_FONT_FAMILY,
  '--color-bg': PALETTE.bg,
  '--color-surface': PALETTE.surface,
  '--color-text': PALETTE.text,
  '--color-sub': PALETTE.sub,
  '--color-line': PALETTE.line,
  '--glass-fill': PALETTE.glassFill,
  '--glass-solid': PALETTE.glassSolid,
  '--glass-inner': PALETTE.glassInner,
  '--glass-text': PALETTE.glassText,
  '--glass-line': PALETTE.glassLine,
  '--glass-rim': PALETTE.glassRim,
  '--glass-glow': PALETTE.glassGlow,
  '--glass-shadow': PALETTE.glassShadow,
  '--glass-top': PALETTE.glassTop,
  '--glass-bottom': PALETTE.glassBottom,
  '--glass-edge': PALETTE.glassEdge,
  '--glass-depth': PALETTE.glassDepth,
}

// 앱을 시작할 때 한 번 부른다 (main.js) // => <html> 에 변수를 넣어 모든 화면이 같은 값을 쓴다
export const applyLook = function () {
  const root = document.documentElement
  for (const [name, value] of Object.entries(CSS_VARIABLES)) {
    root.style.setProperty(name, value)
  }
}
