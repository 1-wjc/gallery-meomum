// components/gallery/frameStyles.js

// 작품 분류(classification)별 액자 // => 실제 미술관처럼 유화는 두꺼운 테두리, 종이 작품은 얇은 테두리 + 흰 매트
// border: 테두리 폭(m), depth: 벽에서 튀어나온 두께, mat: 그림 둘레 흰 종이(매트) 폭 (0이면 없음)
// color·metalness·roughness: 테두리 재질
export const FRAME_STYLES = {
  // 유화: 차분한 금박 테두리, 매트 없음
  Paintings: {
    border: 0.09,
    depth: 0.07,
    mat: 0,
    color: '#a88a55',
    metalness: 0.7,
    roughness: 0.45,
  },
  // 소묘: 밝은 원목 + 넓은 매트
  Drawings: {
    border: 0.035,
    depth: 0.04,
    mat: 0.12,
    color: '#b89b74',
    metalness: 0,
    roughness: 0.65,
  },
  // 판화: 짙은 원목 + 넓은 매트
  Prints: {
    border: 0.035,
    depth: 0.04,
    mat: 0.12,
    color: '#4a3a2e',
    metalness: 0,
    roughness: 0.6,
  },
  // 사진: 얇은 검정 금속 + 매트
  Photographs: {
    border: 0.022,
    depth: 0.035,
    mat: 0.1,
    color: '#1d1d1f',
    metalness: 0.5,
    roughness: 0.4,
  },
}

export const MAT_COLOR = '#f3f1ea'   // 매트 종이 색 (살짝 따뜻한 흰색)

// 분류에 맞는 액자를 돌려준다. 모르는 분류는 판화와 같게
export const frameStyleFor = function (classification) {
  return FRAME_STYLES[classification] || FRAME_STYLES.Prints
}
