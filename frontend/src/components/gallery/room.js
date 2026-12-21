// components/gallery/room.js

// 전시실 치수 (3D 단위 1 = 약 1m) // => 방 껍데기(RoomShell)와 카메라·액자 배치(GalleryRoom)가 함께 쓴다
export const ROOM = {
  width: 8,          // x: -4 ~ 4
  depth: 12,         // z: -5 ~ 7
  height: 3.5,
  backZ: -5,         // 안쪽 벽 위치
  frontZ: 7,         // 입구 (열려 있다)
  depthCenter: 1,    // 바닥 가운데
}

export const ART_HEIGHT = 1.6   // 작품 가운데 높이 (사람 눈높이)
export const WAINSCOT_HEIGHT = 0.8   // 벽 아래 판넬(웨인스코팅) 높이 // => 액자 아래 끝(0.85m 이상)보다 낮게
export const WALL_GAP = 0.03    // 작품을 벽에서 띄우는 거리 // => 벽과 겹쳐 깜빡이지 않게

// 걸리는 순서(1~6)별 벽 자리 // => 왼쪽 벽 공감 2점 → 안쪽 벽 전환 2점 → 오른쪽 벽 평온 2점 (입구에서 볼 때 왼쪽부터 차례로)
// normal: 벽에서 방 안쪽을 향하는 방향. 카메라는 작품에서 이 방향으로 물러난 곳에 선다
const LEFT_X = -ROOM.width / 2 + WALL_GAP
const RIGHT_X = ROOM.width / 2 - WALL_GAP
const BACK_X = 1.7   // 안쪽 벽 두 작품이 가운데에서 떨어진 거리 // => 최대 폭 액자(2.2m)와 캡션 판이 서로 겹치지 않게
export const WALL_SLOTS = {
  1: { position: [LEFT_X, ART_HEIGHT, 0], rotation: [0, Math.PI / 2, 0], normal: [1, 0, 0] },
  2: { position: [LEFT_X, ART_HEIGHT, -3], rotation: [0, Math.PI / 2, 0], normal: [1, 0, 0] },
  3: { position: [-BACK_X, ART_HEIGHT, ROOM.backZ + WALL_GAP], rotation: [0, 0, 0], normal: [0, 0, 1] },
  4: { position: [BACK_X, ART_HEIGHT, ROOM.backZ + WALL_GAP], rotation: [0, 0, 0], normal: [0, 0, 1] },
  5: { position: [RIGHT_X, ART_HEIGHT, -3], rotation: [0, -Math.PI / 2, 0], normal: [-1, 0, 0] },
  6: { position: [RIGHT_X, ART_HEIGHT, 0], rotation: [0, -Math.PI / 2, 0], normal: [-1, 0, 0] },
}
