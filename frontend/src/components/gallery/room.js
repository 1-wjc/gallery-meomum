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

// 천장 레일 조명 // => 작품 가운데를 수직에서 약 30도로 비추는 자리: 높이 차 1.7m × tan 30° ≒ 벽에서 1m
// 이 값을 바꾸면 pipeline/blender/gallery_light.py 의 RAIL_ 값도 바꾸고 빛을 다시 굽는다
export const RAIL = {
  x: 3,              // 양옆 레일 (벽에서 1m 안쪽)
  backZ: -4,         // 안쪽 가로 레일
  frontZ: 6,         // 레일이 끝나는 곳 (입구 쪽)
  size: 0.035,
  drop: 0.14,        // 레일에서 조명 머리까지 내려온 길이
}

export const ART_HEIGHT = 1.6   // 작품 가운데 높이 (사람 눈높이)

// 카메라의 처음 자리: 입구에서 안쪽 벽을 정면으로 // => 3D(GalleryRoom)와 뼈대 화면(GallerySkeleton)이 함께 써서 두 화면이 겹친다
export const HOME_POSITION = [0, ART_HEIGHT, 6.5]   // 양옆 벽 작품까지 다 보이게

// 시야각(세로, 도) // => 세로로 긴 화면에서는 넓혀서 양옆이 덜 잘리게 한다
export const BASE_FOV = 50        // 가로로 넓은 화면의 시야각
const MAX_FOV = 70                // 이보다 넓히면 가장자리가 휘어 보인다
const MIN_HALF_HFOV = 36          // 가로 시야를 한쪽으로 최소 이만큼은 확보하려 한다

// 화면 비율(가로 ÷ 세로)에 맞는 세로 시야각
export const fovForAspect = function (aspect) {
  const needed = 2 * Math.atan(Math.tan(MIN_HALF_HFOV * Math.PI / 180) / aspect) * 180 / Math.PI
  return Math.min(Math.max(needed, BASE_FOV), MAX_FOV)
}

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
