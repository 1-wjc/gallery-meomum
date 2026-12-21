"""bench.py : 전시실 벤치를 블렌더로 만들어 glb 파일로 내보낸다

사용 예시 (저장소 맨 위 폴더에서, 블렌더 설치 후):
    blender -b -P pipeline/blender/bench.py
    -> frontend/public/models/bench.glb

- 모양: 짙은 원목 트레슬 벤치 (메트로폴리탄 미술관 전시실 벤치 사진 참고)
  두꺼운 상판 + 아래 한 단 들어간 턱, 가운데가 오목하게 잘록한 판재 다리 2개
- 블렌더에 들어 있는 파이썬(bpy)으로 돌린다. 우리 가상환경(venv)으로는 돌지 않는다
- 색·재질은 웹에서 look.js 값으로 바꿔 끼운다 -> 여기서는 모양, 재질 '이름'(wood), 나뭇결 방향(UV)만 정한다
- 블렌더는 z가 위쪽이다. 내보낼 때 웹(three.js)의 y가 위쪽인 좌표로 바뀐다
"""
from pathlib import Path

import bmesh
import bpy

# 저장소 맨 위 폴더 (pipeline/blender/bench.py 에서 두 단계 위)
ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = ROOT / 'frontend' / 'public' / 'models' / 'bench.glb'

# 벤치 치수 (m) -> RoomShell.vue 의 BENCH 와 같은 크기
SEAT_WIDTH = 0.55       # 상판 너비 (x)
SEAT_LENGTH = 2.4       # 상판 길이 (블렌더 y -> 웹 z)
SEAT_THICK = 0.06       # 상판 두께
HEIGHT = 0.46           # 바닥에서 앉는 면까지
SEAT_BEVEL = 0.01       # 상판 모서리를 둥글게 깎는 폭
LIP_INSET = 0.018       # 상판 아래 턱이 안쪽으로 들어간 폭
LIP_THICK = 0.025       # 턱 두께
LEG_Y = 0.85            # 다리 두 개의 위치 (가운데에서 ±) -> 양 끝에 상판이 약 0.35m 튀어나온다
LEG_THICK = 0.08        # 다리 판재 두께
LEG_BEVEL = 0.008       # 다리 모서리를 둥글게 깎는 폭
FOOT_HALF = 0.24        # 다리 발(바닥 쪽)의 반 너비
TOP_HALF = 0.23         # 다리 머리(상판 쪽)의 반 너비
WAIST_HALF = 0.09       # 가장 잘록한 곳의 반 너비
FOOT_HEIGHT = 0.05      # 발 받침 높이
CAP_HEIGHT = 0.04       # 다리 머리 받침 높이
CURVE_STEPS = 14        # 오목한 옆선을 나누는 점 수 (많을수록 부드럽고 무겁다)
CURVE_POWER = 2.2       # 옆선이 오목한 정도 (2 = 포물선, 클수록 가운데가 길게 잘록)
TILE = 1.2              # 나뭇결 텍스처 한 장이 덮는 길이 (m) -> 웹은 UV 를 그대로 쓴다
X, Y, Z = 0, 1, 2       # 축 번호: x 너비, y 길이, z 위


# ------------------------------------------------------------
# 도우미
# ------------------------------------------------------------

def make_material(name, color):
    """이름과 색으로 재질을 만들어 돌려준다 (웹에서 이름으로 찾아 바꾼다)"""
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1)
    return material


def add_box(name, size, location, material, bevel):
    """크기·위치로 상자를 만들고 모서리를 둥글게 깎아 돌려준다"""
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    box = bpy.context.active_object
    box.name = name
    box.scale = size
    bpy.ops.object.transform_apply(scale=True)   # 늘린 크기를 확정해야 모서리가 고르게 깎인다
    modifier = box.modifiers.new('bevel', 'BEVEL')
    modifier.width = bevel
    modifier.segments = 3
    box.data.materials.append(material)
    return box


def leg_profile():
    """다리 판재의 옆모습 점 목록 (x, z)을 돌려준다 -> 바닥에서 위로 오른쪽 선, 위에서 아래로 왼쪽 선"""
    leg_top = HEIGHT - SEAT_THICK - LIP_THICK
    curve_bottom = FOOT_HEIGHT
    curve_top = leg_top - CAP_HEIGHT
    right = [(FOOT_HALF, 0), (FOOT_HALF, curve_bottom)]
    for i in range(1, CURVE_STEPS):
        t = i / CURVE_STEPS                       # 0 (아래) -> 1 (위)
        edge = FOOT_HALF + (TOP_HALF - FOOT_HALF) * t
        # 가운데(t=0.5)에서 가장 잘록하고 위아래 끝으로 갈수록 넓어진다
        half = WAIST_HALF + (edge - WAIST_HALF) * abs(2 * t - 1) ** CURVE_POWER
        z = curve_bottom + (curve_top - curve_bottom) * t
        right.append((half, z))
    right += [(TOP_HALF, curve_top), (TOP_HALF, leg_top)]
    left = [(-x, z) for x, z in reversed(right)]
    return right + left


def add_leg(name, y, material):
    """옆모습을 판으로 만들고 두께를 줘서 다리 하나를 만든다"""
    points = leg_profile()
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x, 0, z) for x, z in points], [], [list(range(len(points)))])
    leg = bpy.data.objects.new(name, mesh)
    leg.location = (0, y, 0)
    bpy.context.collection.objects.link(leg)
    solid = leg.modifiers.new('solid', 'SOLIDIFY')   # 평면에 두께를 준다
    solid.thickness = LEG_THICK
    solid.offset = 0                                  # 평면 양쪽으로 반씩
    bevel = leg.modifiers.new('bevel', 'BEVEL')
    bevel.width = LEG_BEVEL
    bevel.segments = 2
    bevel.limit_method = 'ANGLE'                      # 꺾인 모서리만 깎는다 (곡선의 작은 꺾임은 그대로)
    leg.data.materials.append(material)
    return leg


def unwrap(obj, grain):
    """모디파이어를 확정하고, 나뭇결이 grain 축을 따라 흐르도록 UV 를 편다"""
    # 1) 모디파이어(모서리 깎기·두께)를 실제 면으로 확정 -> 깎인 면까지 UV 가 생긴다
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.convert(target='MESH')
    # 2) 면마다 바라보는 축을 빼고 남은 두 축으로 펼친다 (상자 투영)
    #    결 축이 남아 있으면 그 축을 u(이미지 가로 = 결 방향)로 -> 결이 판을 따라 길게 흐른다
    mesh = obj.data
    while mesh.uv_layers:   # 상자에 딸려 온 기본 UV 는 지운다 -> 합칠 때 이름이 달라 빈 UV 가 끼어들지 않게
        mesh.uv_layers.remove(mesh.uv_layers[0])
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        facing = max((X, Y, Z), key=lambda axis: abs(face.normal[axis]))
        rest = [axis for axis in (X, Y, Z) if axis != facing]
        u_axis = grain if grain in rest else rest[0]
        v_axis = rest[1] if u_axis == rest[0] else rest[0]
        for loop in face.loops:
            point = obj.matrix_world @ loop.vert.co   # 방 좌표 -> 조각끼리 결이 이어진다
            loop[uv_layer].uv = (point[u_axis] / TILE, point[v_axis] / TILE)
    bm.to_mesh(mesh)
    bm.free()
    mesh.uv_layers[0].name = 'grain'


# ------------------------------------------------------------
# 만들기
# ------------------------------------------------------------

# 1. 빈 장면에서 시작 (기본 상자·카메라·조명을 지운다)
bpy.ops.wm.read_factory_settings(use_empty=True)
wood = make_material('wood', (0.23, 0.15, 0.1))

# 2. 상판과 그 아래 한 단 들어간 턱 -> 사진의 두툼한 판 테두리
seat = add_box('seat', (SEAT_WIDTH, SEAT_LENGTH, SEAT_THICK), (0, 0, HEIGHT - SEAT_THICK / 2), wood, SEAT_BEVEL)
lip_z = HEIGHT - SEAT_THICK - LIP_THICK / 2
lip = add_box('lip', (SEAT_WIDTH - LIP_INSET * 2, SEAT_LENGTH - LIP_INSET * 2, LIP_THICK), (0, 0, lip_z), wood, 0.004)
unwrap(seat, Y)   # 상판 결은 길이 방향
unwrap(lip, Y)

# 3. 다리 두 개: 가운데가 잘록한 판재
for index, leg_y in enumerate((-LEG_Y, LEG_Y)):
    leg = add_leg(f'leg{index}', leg_y, wood)
    unwrap(leg, Z)   # 다리 결은 세로 방향 (판재를 세워 쓴 것처럼)

# 4. 하나로 합치고, 구운 빛(gallery_light.py)을 입힐 두 번째 UV 를 편다
#    나뭇결 UV 는 면끼리 겹치지만, 빛은 면마다 다르므로 겹치지 않게 따로 펴야 한다
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.join()
bench = bpy.context.active_object
bench.name = bench.data.name = 'bench'
bench.data.uv_layers.active = bench.data.uv_layers.new(name='light')
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.012)
bpy.ops.object.mode_set(mode='OBJECT')
bench.data.uv_layers.active_index = 0

# 5. glb 로 내보내기 (y가 위쪽인 좌표. 모디파이어는 unwrap 에서 이미 확정)
OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=str(OUT_PATH),
    export_format='GLB',
    export_apply=True,
    export_yup=True,
)
print(f'[저장] {OUT_PATH} ({OUT_PATH.stat().st_size / 1024:.1f} KB)')
