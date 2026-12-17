// components/gallery/models.js
// 블렌더로 만든 소품(glb)을 불러온다 // => 만드는 스크립트는 pipeline/blender/

import { MeshStandardMaterial } from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'

const loader = new GLTFLoader()

// glb 를 불러와 재질을 이름별로 바꿔 끼운다
// materials: { wood: { color, roughness, map, ... } } // => 색·나뭇결은 블렌더가 아니라 웹(look.js, 텍스처)이 정한다
// 실패하면 null // => 부르는 쪽이 기본 도형으로 대신 그린다
export const loadModel = async function (url, materials) {
  try {
    const gltf = await loader.loadAsync(url)
    const made = {}
    gltf.scene.traverse(object => {
      if (!object.isMesh) return
      const name = object.material.name
      object.material.dispose()
      made[name] ??= new MeshStandardMaterial(materials[name] || {})
      object.material = made[name]
    })
    return gltf.scene
  } catch (err) {
    console.log(`[모델 불러오기 실패] ${url}`, err)
    return null
  }
}

// 다 쓴 모델의 그래픽 메모리를 돌려준다
export const disposeModel = function (model) {
  if (!model) return
  model.traverse(object => {
    if (!object.isMesh) return
    object.geometry.dispose()
    object.material.dispose()
  })
}
