// components/gallery/frames.js
// 블렌더로 만든 액자 10종을 고르고, 작품 크기에 맞게 조립한다 // => 만드는 스크립트는 pipeline/blender/frames.py

import { Matrix4 } from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { FRAME_CHOICES, FRAME_MODELS, frameKind, isScroll } from '@/look'

const loader = new GLTFLoader()

// ------------------------------------------------------------
// 고르기
// ------------------------------------------------------------

// 전시 작품들에 액자를 하나씩 정해 준다. 작품 id -> 액자 이름 (Map)
// => 한 전시(6점) 안에서는 같은 액자를 쓰지 않고, 같은 전시를 다시 열면 늘 같은 액자가 걸린다
export const assignFrames = function (items, exhibitionId = 0) {
  const used = new Set()
  const names = new Map()
  // 종이 작품부터 고른다 // => 어울리는 액자가 6종뿐이라, 유화가 먼저 가져가면 모자랄 수 있다
  const isPainting = item => frameKind(item.artwork.classification) === 'Paintings'
  const ordered = [...items].sort((a, b) => isPainting(a) - isPainting(b) || a.position - b.position)
  for (const item of ordered) {
    if (isScroll(item.artwork)) continue   // 족자는 액자 없이 건다
    const choices = FRAME_CHOICES[frameKind(item.artwork.classification)]
    // 전시마다 시작 위치를 옮긴다 // => 전시가 바뀌면 액자 구성도 바뀐다
    const start = (exhibitionId + item.position) % choices.length
    const rotated = [...choices.slice(start), ...choices.slice(0, start)]
    const name = rotated.find(choice => !used.has(choice)) || rotated[0]
    used.add(name)
    names.set(item.artwork.id, name)
  }
  return names
}

// ------------------------------------------------------------
// 불러오기
// ------------------------------------------------------------

// 액자 조각(corner·tile·center)과 재질을 불러온다. 실패하면 null // => 부르는 쪽이 단순한 테두리로 대신 그린다
export const loadFrame = async function (name) {
  try {
    const gltf = await loader.loadAsync(`/models/frames/${name}.glb`)
    const parts = {}
    let material = null
    gltf.scene.traverse(object => {
      if (!object.isMesh) return
      parts[object.name] = { geometry: object.geometry, length: object.userData.length }
      parts.width = object.userData.width
      material = object.material
    })
    const { tint, normalScale } = FRAME_MODELS[name]
    material.color.set(tint)   // 텍스처 색에 곱한다
    material.normalScale.multiplyScalar(normalScale)
    return { parts, material }
  } catch (err) {
    console.log(`[액자 불러오기 실패] ${name}`, err)
    return null
  }
}

export const disposeFrame = function ({ parts, material }) {
  for (const part of [parts.corner, parts.tile, parts.center]) {
    if (part) part.geometry.dispose()
  }
  for (const map of [material.map, material.normalMap, material.roughnessMap, material.metalnessMap]) {
    if (map) map.dispose()
  }
  material.dispose()
}

// ------------------------------------------------------------
// 조립하기
// ------------------------------------------------------------

// 단면을 몇 배로 줄여야 모서리 장식 두 개가 짧은 변 안에 들어가는지 돌려준다 (최대 1)
export const fitScale = function (parts, shortSide) {
  return Math.min(1, shortSide / (parts.corner.length * 2.1))
}

// 바깥 크기(width x height)에 맞는 액자 모양 하나를 만든다 (가운데가 원점, 뒷면이 z = 0)
// scale: 단면을 줄이는 배율 // => 조각을 하나로 합쳐 액자 1개 = 그리기 1번
export const buildFrame = function (parts, width, height, scale) {
  const pieces = []

  // 조각을 '위쪽 변'의 자리에 놓고 가운데를 축으로 90도씩 돌린다
  const place = function (part, side, x, stretch) {
    const alongX = side % 2 === 0 ? width : height
    const alongY = side % 2 === 0 ? height : width
    const matrix = new Matrix4()
      .makeRotationZ(-side * Math.PI / 2)
      .multiply(new Matrix4().makeTranslation(x - alongX / 2, alongY / 2, 0))
      .multiply(new Matrix4().makeScale(scale * stretch, scale, scale))
    pieces.push(part.geometry.clone().applyMatrix4(matrix))
  }

  // from ~ to 를 반복 조각으로 채운다 // => 개수를 반올림하고 조금만 늘이거나 줄여 딱 맞춘다
  const fill = function (side, from, to) {
    const length = parts.tile.length * scale
    const count = Math.max(1, Math.round((to - from) / length))
    const step = (to - from) / count
    for (let i = 0; i < count; i++) place(parts.tile, side, from + step * i, step / length)
  }

  const corner = parts.corner.length * scale
  for (let side = 0; side < 4; side++) {
    const length = side % 2 === 0 ? width : height
    place(parts.corner, side, 0, 1)
    const center = parts.center ? parts.center.length * scale : 0
    const gap = (length - corner * 2 - center) / 2
    // 가운데 장식은 양옆에 자리가 남을 때만 넣는다
    if (center && gap > parts.tile.length * scale * 0.3) {
      place(parts.center, side, corner + gap, 1)
      fill(side, corner, corner + gap)
      fill(side, corner + gap + center, length - corner)
    } else {
      fill(side, corner, length - corner)
    }
  }

  const merged = mergeGeometries(pieces)
  pieces.forEach(piece => piece.dispose())
  return merged
}
