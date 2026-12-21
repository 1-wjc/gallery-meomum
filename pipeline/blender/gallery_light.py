"""gallery_light.py : 3D 전시실의 빛과 그림자를 블렌더로 미리 계산해(굽기) 이미지로 저장한다

사용 예시 (저장소 맨 위 폴더에서, bench.py · wainscot.py · cornice.py · barrier.py 를 돌린 뒤):
    blender -b -P pipeline/blender/gallery_light.py                 # 완성본
    blender -b -P pipeline/blender/gallery_light.py -- 시험폴더      # 빠르게, 시험폴더에 저장
    -> frontend/public/textures/light_{floor,ceiling,back,side,bench}.webp

- 웹에서는 조명을 켜지 않고 이 이미지를 면의 색에 곱한다(lightMap) -> 그림자 계산이 없어 저사양 기기에서도 가볍다
- 이미지의 값: 그 자리가 받는 빛의 세기. 흰색이면 look.js 의 색 그대로, 검정이면 빛이 없다
- 찍는 방법: 면을 정면에서 원근 없이(직교 카메라) 찍는다. 카메라에 보이는 면만 흰색으로 바꿔 빛만 남긴다
  벤치는 평평하지 않아 두 번째 UV(bench.py 의 'light')에 굽는다
- 방은 좌우가 같아 옆 벽은 왼쪽만 굽는다. 웹이 뒤집어서 오른쪽에 쓴다
- 조명 위치: 작품 가운데를 수직에서 30도로 비춘다 (미술관 조명의 일반적인 기준. 액자 그림자가 짧고 유리 반사가 적다)
- 치수는 frontend/src/components/gallery/room.js 와 같아야 한다
- 좌표: 웹 (x, y, z) = 블렌더 (x, z, -y). 블렌더는 z가 위쪽이다
"""
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / 'frontend' / 'public'

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
IS_TEST = bool(args)
OUT_DIR = Path(args[0]).resolve() if IS_TEST else PUBLIC / 'textures'
SAMPLES = 96 if IS_TEST else 256
PIXELS_PER_METER = 64 if IS_TEST else 170   # 옆 벽 12m -> 2040px (2048px 이하)

# 방 (room.js 의 ROOM)
WIDTH, DEPTH, HEIGHT = 8, 12, 3.5
BACK_Y = 5              # 웹 z -5
FRONT_Y = -7            # 웹 z 7
CENTER_Y = -1

# 작품 자리 (room.js 의 WALL_SLOTS): 벽 위의 점과 조명이 달린 곳
ART_HEIGHT = 1.6
AIM_HEIGHT = 1.4        # 빛은 작품 가운데보다 조금 아래를 겨눈다 -> 조명에 가까운 위쪽만 밝아지지 않게
RAIL_X = 3.0            # room.js 의 RAIL.x
RAIL_BACK_Y = 4.0       # room.js 의 RAIL.backZ
RAIL_FRONT_Y = -6.0
RAIL_SIZE = 0.035
HEAD_Z = HEIGHT - RAIL_SIZE - 0.14
DOWNLIGHT_GAP = 1.6     # 벤치 가운데에서 매입등까지 (RoomShell.vue 의 DOWNLIGHT_Z)
SPOTS = [
    # (조명 x, y), (비추는 점 x, y, z), 세기(W), 빛이 퍼지는 각도
    *[((side * RAIL_X, y), (side * WIDTH / 2, y, AIM_HEIGHT), 150, 78) for side in (-1, 1) for y in (0, 3)],
    *[((x, RAIL_BACK_Y), (x, BACK_Y, AIM_HEIGHT), 150, 78) for x in (-1.7, 1.7)],
    # 벤치: 앞뒤 끝 바로 위 천장의 매입등에서 -> 어느 쪽 빛도 벤치 밑으로 들어가지 않아 밑이 가장 어둡다
    # (옆에서 비추면 밑바닥이 밝아지고 그림자는 옆으로 밀려나 벤치가 떠 보인다)
    *[((0, CENTER_Y + side * DOWNLIGHT_GAP), (0, CENTER_Y + side * 0.9, 0), 110, 85) for side in (-1, 1)],
]
LIGHT_COLOR = (1.0, 0.94, 0.86)   # 따뜻한 흰빛 -> 벽·바닥에 되튀면서 더 노래지므로 전구색보다 옅게
LENS_RADIUS = 0.05                # 렌즈 크기 -> 클수록 그림자 가장자리가 부드럽다

# 차단봉 그림자: 작품 조명은 차단봉 거의 바로 위라 그림자가 받침 밑에 숨는다
# -> 매입등에서 옆으로 퍼진 빛이 만드는 그림자만 따로 계산해 바닥에 곱한다. 방의 밝기는 그대로다
CAST_STRENGTH = 2.2     # 그림자의 진하기 (0 이면 없음, 1 이면 계산한 그대로) -> 가는 기둥이라 1 이면 멀리서 보이지 않는다
CAST_RADIUS = 0.07      # 그림자용 조명의 크기 -> 클수록 가장자리가 부드럽다
CONTACT_STRENGTH = 0.65 # 받침 둘레에 번지는 그늘의 진하기 -> 바닥에 붙어 보인다
CONTACT_SPREAD = 0.05   # 그늘이 번지는 폭 (m)
BASE_RADIUS = 0.11      # 받침 반지름 (barrier.py 의 PROFILE)

# 이미지로 저장할 때의 밝기 -> 조명 바로 아래 벽이 거의 흰색(= 벽 색 그대로)이 되게
EXPOSURE = 1.15
COLOR_KEEP = 0.45       # 빛의 색을 얼마나 남길지. 1 이면 계산한 그대로 -> 마루에 되튄 빛 때문에 방 전체가 갈색이 된다
SHOULDER = 0.7          # 이보다 밝은 곳은 하얗게 날아가지 않게 부드럽게 눌러 준다

# 면 색 (look.js 의 PALETTE) -> 벽끼리 주고받는 빛의 색이 된다
COLORS = {'wall': '#ece6d6', 'ceiling': '#f3efe6', 'floor': '#cfb08a', 'trim': '#d6cebd', 'wood': '#3e2c23', 'fixture': '#2b2b2d', 'steel': '#8d877d'}


# ------------------------------------------------------------
# 재질
# ------------------------------------------------------------

def linear(hex_color):
    """'#ece6d6' 을 받아 블렌더가 쓰는 선형 색을 돌려준다"""
    values = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return (*[v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in values], 1)


def make_material(name):
    """평소에는 제 색, 카메라에 바로 보일 때만 흰색인 무광 재질 -> 찍힌 값이 곧 빛의 세기가 된다"""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()
    output = nodes.new('ShaderNodeOutputMaterial')
    mix = nodes.new('ShaderNodeMixShader')
    paint = nodes.new('ShaderNodeBsdfDiffuse')
    paint.inputs['Color'].default_value = linear(COLORS[name])
    white = nodes.new('ShaderNodeBsdfDiffuse')
    white.inputs['Color'].default_value = (1, 1, 1, 1)
    path = nodes.new('ShaderNodeLightPath')
    links.new(path.outputs['Is Camera Ray'], mix.inputs[0])
    links.new(paint.outputs[0], mix.inputs[1])
    links.new(white.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], output.inputs['Surface'])
    return material


# ------------------------------------------------------------
# 모양
# ------------------------------------------------------------

def add_box(name, center, size, material):
    """가운데 위치와 크기로 상자를 만든다"""
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    box = bpy.context.object
    box.name = name
    box.scale = size
    box.data.materials.append(material)
    return box


def load_glb(name):
    """public/models 의 glb 를 불러와 {이름: 물체} 로 돌려준다"""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(PUBLIC / 'models' / f'{name}.glb'))
    return {item.name: item for item in set(bpy.data.objects) - before if item.type == 'MESH'}


# 1. 빈 장면에 방을 짓는다. 입구 쪽(웹에서는 열려 있다)도 벽으로 막는다 -> 빛이 새지 않고 되튄다
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
materials = {name: make_material(name) for name in COLORS}
T = 0.2   # 벽 두께
floor = add_box('floor', (0, CENTER_Y, -T / 2), (WIDTH + 1, DEPTH + 1, T), materials['floor'])
ceiling = add_box('ceiling', (0, CENTER_Y, HEIGHT + T / 2), (WIDTH + 1, DEPTH + 1, T), materials['ceiling'])
back = add_box('back', (0, BACK_Y + T / 2, HEIGHT / 2), (WIDTH + 1, T, HEIGHT), materials['wall'])
left = add_box('left', (-WIDTH / 2 - T / 2, CENTER_Y, HEIGHT / 2), (T, DEPTH + 1, HEIGHT), materials['wall'])
add_box('right', (WIDTH / 2 + T / 2, CENTER_Y, HEIGHT / 2), (T, DEPTH + 1, HEIGHT), materials['wall'])
add_box('front', (0, FRONT_Y - T / 2, HEIGHT / 2), (WIDTH + 1, T, HEIGHT), materials['wall'])

# 2. 벽 아래 판넬과 천장 몰딩을 웹(RoomShell.vue 의 hangOnWalls)과 같은 자리에 건다
trims = {'back': [], 'left': [], 'right': []}
for model in ('wainscot', 'cornice'):
    strips = load_glb(model)
    for wall, (location, turn, length) in {
        'back': ((0, BACK_Y, 0), 0, 'short'),
        'left': ((-WIDTH / 2, CENTER_Y, 0), 90, 'long'),
        'right': ((WIDTH / 2, CENTER_Y, 0), -90, 'long'),
    }.items():
        copy = strips[f'{model}_{length}'].copy()
        copy.data = copy.data.copy()
        copy.rotation_mode = 'XYZ'
        copy.location = location
        copy.rotation_euler = (0, 0, math.radians(turn))
        copy.data.materials.clear()
        copy.data.materials.append(materials['trim'])
        scene.collection.objects.link(copy)
        trims[wall].append(copy)
    for strip in strips.values():
        bpy.data.objects.remove(strip)

# 3. 벤치 (웹 z 1)
bench = next(iter(load_glb('bench').values()))
bench.location.y += CENTER_Y   # 합친 벤치는 기준점이 다리에 있다 -> 덮어쓰지 않고 더한다
bench.data.materials.clear()
bench.data.materials.append(materials['wood'])

# 작품 앞 차단봉과 줄 -> 바닥에 그림자를 드리운다 (자리는 barrier.py 가 이미 정해 두었다)
barrier = next(iter(load_glb('barrier').values()))
barrier.data.materials.clear()
barrier.data.materials.append(materials['steel'])

# 4. 레일과 조명
rail_z = HEIGHT - RAIL_SIZE / 2
for side in (-1, 1):
    add_box('rail', (side * RAIL_X, (RAIL_BACK_Y + RAIL_FRONT_Y) / 2, rail_z), (RAIL_SIZE, RAIL_BACK_Y - RAIL_FRONT_Y, RAIL_SIZE), materials['fixture'])
add_box('rail', (0, RAIL_BACK_Y, rail_z), (RAIL_X * 2, RAIL_SIZE, RAIL_SIZE), materials['fixture'])
for (x, y), target, power, angle in SPOTS:
    lamp = bpy.data.lights.new('spot', 'SPOT')
    lamp.energy = power
    lamp.color = LIGHT_COLOR
    lamp.spot_size = math.radians(angle)
    lamp.spot_blend = 1.0          # 가장자리로 갈수록 서서히 어두워진다
    lamp.shadow_soft_size = LENS_RADIUS
    item = bpy.data.objects.new('spot', lamp)
    item.location = (x, y, HEAD_Z)
    item.rotation_euler = (Vector(target) - item.location).to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(item)

# ------------------------------------------------------------
# 5. 렌더링 설정
# ------------------------------------------------------------

scene.render.engine = 'CYCLES'
preferences = bpy.context.preferences.addons['cycles'].preferences
for kind in ('OPTIX', 'CUDA', 'NONE'):   # 그래픽카드가 없으면 CPU 로 느리게 계산한다
    try:
        preferences.compute_device_type = kind
    except TypeError:
        continue
    preferences.refresh_devices()
    if any(device.type == kind for device in preferences.devices):
        for device in preferences.devices:
            device.use = device.type == kind
        scene.cycles.device = 'GPU'
        break
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 12
scene.cycles.diffuse_bounces = 12   # 직접 빛이 닿지 않는 천장·구석은 되튄 빛만으로 밝아진다
scene.render.image_settings.file_format = 'OPEN_EXR'   # 밝기를 잘라내지 않고 그대로 받는다
scene.render.image_settings.color_mode = 'RGB'
world = bpy.data.worlds.new('dark')
world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0
scene.world = world

camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
camera.data.type = 'ORTHO'
scene.collection.objects.link(camera)
scene.camera = camera
OUT_DIR.mkdir(parents=True, exist_ok=True)


def save(name, light, width, height):
    """빛의 세기(선형, 아래 줄부터)를 받아 웹용 이미지로 저장한다"""
    gray = light @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    value = (gray[..., None] + (light - gray[..., None]) * COLOR_KEEP) * EXPOSURE
    over = np.maximum(value - SHOULDER, 0)
    room = 1 - SHOULDER
    value = np.where(value > SHOULDER, SHOULDER + room * (1 - np.exp(-over / room)), value)
    print(f'[빛] {name}: 평균 {value.mean():.3f}, 가장 어두운 곳 {np.percentile(value, 1):.3f}, 가장 밝은 곳 {np.percentile(value, 99):.3f}')
    encoded = np.where(value <= 0.0031308, value * 12.92, 1.055 * np.maximum(value, 1e-6) ** (1 / 2.4) - 0.055)
    # 어두운 곳의 색 단계가 줄무늬로 보이지 않게 아주 작은 잡음을 섞는다
    encoded += np.random.default_rng(0).uniform(-0.5, 0.5, encoded.shape[:2] + (1,)) / 255
    image = bpy.data.images.new(f'light_{name}', width, height, alpha=False)
    image.colorspace_settings.name = 'sRGB'
    pixels = np.ones((height, width, 4), dtype=np.float32)
    pixels[..., :3] = np.clip(encoded, 0, 1)
    image.pixels.foreach_set(pixels.ravel())
    path = OUT_DIR / f'light_{name}.webp'
    image.filepath_raw = str(path)
    image.file_format = 'WEBP'
    image.save(quality=97)   # 낮추면 어두운 천장에 줄무늬가 보인다
    print(f'[저장] {path.name} {width}×{height}, {path.stat().st_size / 1024:.0f} KB')


def shoot(name, visible, location, rotation, size, scale=1.0):
    """visible 물체만 카메라에 보이게 하고 면을 정면에서 찍어 빛의 세기를 돌려준다 (size: 가로·세로 m)"""
    width, height = (round(length * PIXELS_PER_METER * scale) for length in size)
    scene.render.resolution_x, scene.render.resolution_y = width, height
    camera.data.ortho_scale = max(size)
    camera.location = location
    camera.rotation_euler = [math.radians(angle) for angle in rotation]
    for item in scene.objects:
        if item.type == 'MESH':
            item.visible_camera = item in visible
    path = Path(bpy.app.tempdir) / f'{name}.exr'
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path))
    pixels = np.empty(width * height * image.channels, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    return pixels.reshape(height, width, image.channels)[..., :3]


def shoot_and_save(name, *view):
    """면을 찍어 바로 저장한다"""
    light = shoot(name, *view)
    save(name, light, light.shape[1], light.shape[0])


def barrier_shade(*view):
    """바닥에 곱할 차단봉 그늘(1 이면 그대로)을 돌려준다"""
    # 1. 매입등 자리에 옆으로 퍼지는 빛만 켜고, 차단봉이 있을 때와 없을 때를 비교한다
    lamps = [item for item in scene.objects if item.type == 'LIGHT']
    for lamp in lamps:
        lamp.hide_render = True
    wide = []
    for side in (-1, 1):
        lamp = bpy.data.lights.new('wide', 'POINT')
        lamp.energy = 100
        lamp.shadow_soft_size = CAST_RADIUS
        item = bpy.data.objects.new('wide', lamp)
        item.location = (0, CENTER_Y + side * DOWNLIGHT_GAP, HEAD_Z)
        scene.collection.objects.link(item)
        wide.append(item)
    bench.hide_render = True          # 벤치 그림자는 이미 바닥 빛에 들어 있다
    bounces, scene.cycles.max_bounces = scene.cycles.max_bounces, 0   # 직접 빛만
    lit = {}
    for hidden in (False, True):
        barrier.hide_render = hidden
        lit[hidden] = shoot('barrier', *view).mean(axis=2)
    cast = np.clip(lit[False] / np.maximum(lit[True], 1e-4), 0, 1)
    # 2. 원래대로 돌려놓는다
    scene.cycles.max_bounces = bounces
    bench.hide_render = barrier.hide_render = False
    for lamp in lamps:
        lamp.hide_render = False
    for item in wide:
        bpy.data.objects.remove(item)
    # 3. 받침 둘레의 그늘: 받침 가장자리에서 멀어질수록 옅어진다
    height, width = cast.shape
    x = (np.arange(width) + 0.5) / width * WIDTH - WIDTH / 2
    y = (np.arange(height) + 0.5) / height * DEPTH - DEPTH / 2 + CENTER_Y
    grid_x, grid_y = np.meshgrid(x, y)
    contact = np.zeros_like(cast)
    for post_x, post_y in barrier_posts():
        away = np.maximum(np.hypot(grid_x - post_x, grid_y - post_y) - BASE_RADIUS, 0)
        contact = np.maximum(contact, np.exp(-away / CONTACT_SPREAD))
    return cast ** CAST_STRENGTH * (1 - CONTACT_STRENGTH * contact)


def barrier_posts():
    """차단봉 모델에서 받침이 바닥에 닿는 자리의 가운데들을 찾아 돌려준다"""
    rim = [barrier.matrix_world @ vertex.co for vertex in barrier.data.vertices]
    rim = {(round(point.x, 3), round(point.y, 3)) for point in rim if point.z < 0.001}
    posts = []
    while rim:
        seed = next(iter(rim))
        near = [point for point in rim if math.dist(point, seed) < BASE_RADIUS * 2.1]
        posts.append(tuple(sum(values) / len(near) for values in zip(*near)))
        rim -= set(near)
    print(f'[차단봉] {len(posts)}개')
    return posts


# ------------------------------------------------------------
# 6. 면마다 찍기. 방향은 웹의 PlaneGeometry UV 와 같게 맞춘다
# ------------------------------------------------------------

floor_view = ([floor], (0, CENTER_Y, 1), (0, 0, 0), (WIDTH, DEPTH))   # 가는 차단봉의 그림자가 뭉개지지 않게 벽과 같은 해상도로
floor_light = shoot('floor', *floor_view) * barrier_shade(*floor_view)[..., None]
save('floor', floor_light, floor_light.shape[1], floor_light.shape[0])
shoot_and_save('ceiling', [ceiling], (0, CENTER_Y, HEIGHT - 1), (180, 0, 0), (WIDTH, DEPTH), 0.5)
shoot_and_save('back', [back, *trims['back']], (0, BACK_Y - 0.5, HEIGHT / 2), (90, 0, 0), (WIDTH, HEIGHT))
shoot_and_save('side', [left, *trims['left']], (-WIDTH / 2 + 0.5, CENTER_Y, HEIGHT / 2), (90, 0, 90), (DEPTH, HEIGHT))

# 벤치는 두 번째 UV 에 굽는다
SIDE = 256 if IS_TEST else 512
target = bpy.data.images.new('bench_bake', SIDE, SIDE, alpha=False, float_buffer=True)
target.colorspace_settings.name = 'Non-Color'
node = materials['wood'].node_tree.nodes.new('ShaderNodeTexImage')
node.image = target
materials['wood'].node_tree.nodes.active = node
bench.data.uv_layers.active_index = 1
bpy.ops.object.select_all(action='DESELECT')
bench.select_set(True)
bpy.context.view_layer.objects.active = bench
bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=6)
pixels = np.empty(SIDE * SIDE * 4, dtype=np.float32)
target.pixels.foreach_get(pixels)
save('bench', pixels.reshape(SIDE, SIDE, 4)[..., :3], SIDE, SIDE)
