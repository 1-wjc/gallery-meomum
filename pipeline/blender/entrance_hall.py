"""entrance_hall.py : 입장 화면 배경(미술관 복도)을 블렌더로 만들어 이미지로 렌더링한다

사용 예시 (저장소 맨 위 폴더에서, 블렌더 설치 후):
    blender -b -P pipeline/blender/entrance_hall.py                 # 완성본
    blender -b -P pipeline/blender/entrance_hall.py -- 시험폴더      # 작고 빠르게, 시험폴더에 저장
    -> frontend/public/images/hall_{wide,tall}_{back,front}.webp

- 모양: 아치 문이 겹겹이 이어지는 전시실. 왼쪽 창으로 햇빛이 들고, 받침대에 석고 도형이 놓여 있다 (작품 이미지는 쓰지 않는다)
- wide 는 노트북(16:9), tall 은 휴대폰 세로 화면(9:16)
- 두 겹으로 나눠 렌더링한다: front = 맨 앞 아치 벽만(문 자리는 투명), back = 그 뒤의 모든 것
  -> 화면에서 front 를 더 빨리 키우면 문을 지나 안으로 들어가는 것처럼 보인다 (EntranceView.vue)
- 바닥은 3D 전시실과 같은 헤링본 마루다 (floor_color.jpg)
- 블렌더는 z가 위쪽이다. 카메라는 +y 쪽을 바라본다
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / 'frontend' / 'public'

# 공간 치수 (m)
HALF_WIDTH = 5.2        # 방 너비의 절반
HEIGHT = 6.2            # 천장 높이
BAY = 7.0               # 아치 벽 사이 거리 (방 하나의 깊이)
BAYS = 4                # 이어지는 방 수
WALL_THICK = 0.55       # 아치 벽 두께
DOOR = (1.75, 2.45)     # 가운데 아치 문: 반 너비, 둥근 부분이 시작되는 높이
WINDOW = (0.95, 3.0)    # 왼쪽 벽 아치 창: 반 너비, 둥근 부분이 시작되는 높이
WINDOW_SILL = 0.9       # 창 아래 끝 높이

# 카메라
EYE = 1.75              # 눈높이 = 소실점 높이
CAMERAS = {             # 이름: (가로 px, 세로 px, 맨 앞 벽까지 거리 m, 초점 거리 mm, 화면을 위로 올리는 정도)
    'wide': (2560, 1440, 7.6, 27, 0.07),
    'tall': (1260, 2240, 7.0, 27, 0.1),
}

# 색 (sRGB) -> look.js 의 wall, trim 과 같은 계열
PLASTER = '#ece6d6'
TRIM = '#e2dac9'
STONE = '#f1ede4'

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
IS_TEST = bool(args)
OUT_DIR = Path(args[0]).resolve() if IS_TEST else PUBLIC / 'images'
SAMPLES = 48 if IS_TEST else 128


# ------------------------------------------------------------
# 재질
# ------------------------------------------------------------

def linear(hex_color):
    """'#ece6d6' 을 받아 블렌더가 쓰는 선형 색 (r, g, b, 1) 을 돌려준다"""
    values = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return (*[v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in values], 1)


def plain_material(name, color, roughness):
    """색과 거칠기를 받아 재질을 돌려준다"""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = material.node_tree.nodes['Principled BSDF']
    shader.inputs['Base Color'].default_value = linear(color)
    shader.inputs['Roughness'].default_value = roughness
    return material


def floor_material():
    """3D 전시실과 같은 헤링본 마루 재질을 돌려준다"""
    material = plain_material('floor', '#cfb08a', 0.3)
    nodes, links = material.node_tree.nodes, material.node_tree.links
    shader = nodes['Principled BSDF']
    where = nodes.new('ShaderNodeTexCoord')
    scale = nodes.new('ShaderNodeMapping')
    scale.inputs['Scale'].default_value = (1 / 2.4, 1 / 2.4, 1)   # 텍스처 한 장이 2.4m 를 덮는다
    links.new(where.outputs['Object'], scale.inputs['Vector'])
    color = nodes.new('ShaderNodeTexImage')
    color.image = bpy.data.images.load(str(FLOOR_COLOR))
    links.new(scale.outputs['Vector'], color.inputs['Vector'])
    links.new(color.outputs['Color'], shader.inputs['Base Color'])
    return material


# ------------------------------------------------------------
# 모양
# ------------------------------------------------------------

def arch_points(half, spring, bottom=0.0, center=0.0, steps=48):
    """아치 구멍의 외곽선 점 [(가로, 높이), ...] 을 돌려준다"""
    points = [(center + half, bottom)]
    for i in range(steps + 1):
        angle = math.pi * i / steps
        points.append((center + half * math.cos(angle), spring + half * math.sin(angle)))
    points.append((center - half, bottom))
    return points


def add_plate(name, outlines, thick, material, bevel=0.012):
    """외곽선들(첫째는 바깥, 나머지는 구멍)을 받아 xz 평면에 선 두께 있는 판을 만든다"""
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '2D'
    curve.fill_mode = 'BOTH'
    curve.extrude = thick / 2 - bevel
    curve.bevel_depth = bevel
    curve.bevel_resolution = 2
    for outline in outlines:
        spline = curve.splines.new('POLY')
        spline.points.add(len(outline) - 1)
        for point, (x, z) in zip(spline.points, outline):
            point.co = (x, z, 0, 1)
        spline.use_cyclic_u = True
    plate = bpy.data.objects.new(name, curve)
    plate.rotation_euler = (math.pi / 2, 0, 0)
    plate.location.z = 0.016   # 깎은 모서리만큼 외곽선이 커진다 -> 바닥 밑으로 파고들어 검은 선이 되지 않게 올린다
    plate.data.materials.append(material)
    bpy.context.collection.objects.link(plate)
    return plate


def add_box(name, center, size, material, bevel=0.0):
    """가운데 위치와 크기를 받아 상자를 만든다"""
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    box = bpy.context.object
    box.name = name
    box.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        modifier = box.modifiers.new('bevel', 'BEVEL')
        modifier.width = bevel
        modifier.segments = 3
    box.data.materials.append(material)
    return box


def arch_band(half, spring, width):
    """아치 문을 두르는 띠의 외곽선을 돌려준다 (바깥 아치 + 안쪽 아치)"""
    return [arch_points(half + width, spring) + arch_points(half, spring)[::-1]]


def add_arch_wall(y, name):
    """가운데에 아치 문이 뚫린 벽과 문 둘레 몰딩을 만들어 목록으로 돌려준다"""
    half, spring = DOOR
    # 문이 바닥까지 뚫려 있어 구멍 대신 외곽선 하나로 그린다: 바깥 네 모서리 -> 아치를 따라 되돌아온다
    side = HALF_WIDTH + 3
    outline = [(side, 0), (side, HEIGHT), (-side, HEIGHT), (-side, 0), *arch_points(half, spring)[::-1]]
    parts = [add_plate(name, [outline], WALL_THICK, plaster)]
    parts[0].location.y = y
    for width, out in ((0.3, 0.05), (0.2, 0.09), (0.07, 0.13)):   # 세 단으로 튀어나온 몰딩
        band = add_plate(f'{name}_band', arch_band(half - 0.002, spring, width), WALL_THICK + out * 2, trim, 0.015)
        band.location.y = y
        parts.append(band)
    # 둥근 부분이 시작되는 곳의 받침돌
    for side in (-1, 1):
        parts.append(add_box(f'{name}_impost', (side * (half + 0.17), y, spring), (0.42, WALL_THICK + 0.32, 0.13), trim, 0.02))
        parts.append(add_box(f'{name}_plinth', (side * (half + 0.17), y, 0.16), (0.4, WALL_THICK + 0.3, 0.32), trim, 0.02))
        parts.append(add_box(f'{name}_skirt', (side * (half + 4), y, 0.12), (7.3, WALL_THICK + 0.06, 0.24), trim, 0.012))
    # 천장과 만나는 곳의 몰딩 (카메라 쪽)
    for drop, out in ((0.12, 0.3), (0.26, 0.2), (0.42, 0.1)):
        parts.append(add_box(f'{name}_cornice', (0, y - WALL_THICK / 2 - out / 2, HEIGHT - drop / 2), (HALF_WIDTH * 2, out, drop), trim, 0.015))
    return parts


def add_solid(kind, x, y, height, size, turn=0.0):
    """받침대와 그 위의 석고 도형을 만든다"""
    width = 0.62
    add_box('pedestal', (x, y, height / 2), (width, width, height), trim, 0.012)
    if kind == 'sphere':
        bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=size, location=(x, y, height + size))
    elif kind == 'cube':
        bpy.ops.mesh.primitive_cube_add(size=size * 1.6, location=(x, y, height + size * 0.8), rotation=(0, 0, turn))
    elif kind == 'cylinder':
        bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=size * 0.62, depth=size * 2.6, location=(x, y, height + size * 1.3))
    solid = bpy.context.object
    if kind in ('cube', 'cylinder'):
        modifier = solid.modifiers.new('bevel', 'BEVEL')
        modifier.width = 0.008
        modifier.segments = 3
    bpy.ops.object.shade_auto_smooth()
    solid.data.materials.append(stone)


# ------------------------------------------------------------
# 1. 장면 만들기
# ------------------------------------------------------------

FLOOR_COLOR = PUBLIC / 'textures' / 'floor_color.jpg'

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
plaster = plain_material('plaster', PLASTER, 0.9)
trim = plain_material('trim', TRIM, 0.7)
stone = plain_material('stone', STONE, 0.75)

length = BAY * BAYS
start = -10.0   # 카메라 뒤까지 방을 이어 둔다

# 바닥, 천장
floor = add_box('floor', (0, (start + length) / 2, -0.05), (HALF_WIDTH * 2 + 6, length - start, 0.1), floor_material())
add_box('ceiling', (0, (start + length) / 2, HEIGHT + 0.05), (HALF_WIDTH * 2 + 6, length - start, 0.1), plaster)
add_box('right', (HALF_WIDTH + 0.2, (start + length) / 2, HEIGHT / 2), (0.4, length - start, HEIGHT), plaster)

# 왼쪽 벽: 방마다 아치 창 두 개 -> 햇빛이 바닥과 오른쪽 벽에 아치 모양으로 떨어진다
half, spring = WINDOW
outer = [(start, -0.3), (length, -0.3), (length, HEIGHT), (start, HEIGHT)]
centers = [BAY * bay + offset for bay in range(-1, BAYS) for offset in (BAY * 0.3, BAY * 0.7)]
holes = [arch_points(half, spring, WINDOW_SILL, center) for center in centers]
left = add_plate('left', [outer, *holes], 0.4, plaster)
left.rotation_euler = (math.pi / 2, 0, math.pi / 2)
left.location.x = -HALF_WIDTH - 0.2

# 벽과 천장이 만나는 곳의 몰딩, 걸레받이
for side in (-1, 1):
    for drop, out in ((0.12, 0.3), (0.26, 0.2), (0.42, 0.1)):
        add_box('cornice', (side * (HALF_WIDTH - out / 2), (start + length) / 2, HEIGHT - drop / 2), (out, length - start, drop), trim, 0.015)
    add_box('skirt', (side * (HALF_WIDTH - 0.02), (start + length) / 2, 0.12), (0.06, length - start, 0.24), trim, 0.01)

# 겹겹이 이어지는 아치 벽과 맨 끝 벽
front = add_arch_wall(0, 'front')
for bay in range(1, BAYS):
    add_arch_wall(BAY * bay, f'arch{bay}')
add_box('end', (0, length + 0.2, HEIGHT / 2), (HALF_WIDTH * 2 + 6, 0.4, HEIGHT), plaster)

# 석고 도형
# => 첫 방의 구는 입력 판(가운데 약 4.6m)에 가리지 않게 오른쪽 벽으로 붙인다. 왼쪽은 햇빛만 보이게 비워 둔다
add_solid('sphere', 3.25, 4.6, 1.0, 0.42)
add_solid('cube', 2.35, 11.4, 1.0, 0.36, 0.5)
add_solid('cylinder', -2.35, 12.2, 0.9, 0.36)
add_solid('sphere', 0, length - 1.6, 1.15, 0.5)

# ------------------------------------------------------------
# 2. 빛: 왼쪽 창으로 드는 햇빛 + 하늘빛
# ------------------------------------------------------------

sun = bpy.data.lights.new('sun', 'SUN')
sun.energy = 9
sun.angle = math.radians(1.2)
sun.color = (1.0, 0.91, 0.79)
sun_object = bpy.data.objects.new('sun', sun)
# 해의 높이 27도, 안쪽으로 40도 비껴 든다 -> 창 모양 햇빛이 바닥을 지나 아치 벽 오른쪽까지 올라간다
height, turn = math.radians(27), math.radians(40)
direction = Vector((math.cos(turn) * math.cos(height), math.sin(turn) * math.cos(height), -math.sin(height)))
sun_object.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
scene.collection.objects.link(sun_object)

world = bpy.data.worlds.new('sky')
world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.8, 0.9, 1.0, 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.6
scene.world = world


def add_area(name, location, rotation, size, energy, color=(1, 0.98, 0.95)):
    """부드러운 면 조명을 더한다 (카메라에는 보이지 않는다)"""
    light = bpy.data.lights.new(name, 'AREA')
    light.shape = 'RECTANGLE'
    light.size, light.size_y = size
    light.energy = energy
    light.color = color
    item = bpy.data.objects.new(name, light)
    item.location = location
    item.rotation_euler = rotation
    item.visible_camera = False
    item.visible_glossy = False
    scene.collection.objects.link(item)


# 천장에서 고르게 내려오는 빛 -> 안쪽 방이 어두워지지 않게. 가장 안쪽을 가장 밝게 해 눈이 그리로 간다
for bay, energy in enumerate((70, 90, 120, 300)):
    add_area('ceiling_light', (0, BAY * (bay + 0.5), HEIGHT - 0.5), (0, 0, 0), (5, 5), energy)
# 맨 앞 벽을 비추는 빛 (카메라 쪽 방)
add_area('front_light', (0, -5.5, HEIGHT - 0.6), (math.radians(35), 0, 0), (8, 3), 110)

# ------------------------------------------------------------
# 3. 렌더링
# ------------------------------------------------------------

scene.render.engine = 'CYCLES'
preferences = bpy.context.preferences.addons['cycles'].preferences
for kind in ('OPTIX', 'CUDA', 'NONE'):   # 그래픽카드가 없으면 CPU 로 느리게 렌더링한다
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
print(f'[렌더링] {scene.cycles.device} / {preferences.compute_device_type}')
scene.cycles.samples = SAMPLES
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 10
scene.cycles.diffuse_bounces = 6
scene.render.film_transparent = True
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Base Contrast'
scene.view_settings.exposure = 1.1
scene.render.image_settings.file_format = 'WEBP'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.image_settings.quality = 86

camera = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
camera.rotation_euler = (math.pi / 2, 0, 0)
scene.collection.objects.link(camera)
scene.camera = camera

others = [item for item in scene.objects if item.type in ('MESH', 'CURVE') and item not in front]
OUT_DIR.mkdir(parents=True, exist_ok=True)
for name, (width, height, distance, lens, shift) in CAMERAS.items():
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 50 if IS_TEST else 100
    camera.location = (0, -distance, EYE)
    camera.data.lens = lens
    camera.data.shift_y = shift
    for layer in ('back', 'front'):
        # 카메라에만 숨긴다 -> 그림자와 반사된 빛은 그대로 남는다
        for item in front:
            item.visible_camera = layer == 'front'
            # 뒤를 찍을 때는 앞 벽을 종이처럼 얇게 한다 -> 벽에 깔려 까맣게 된 바닥이 남지 않는다
            thin = 0.01 if layer == 'back' else 1
            item.scale = (1, 1, thin) if item.type == 'CURVE' else (1, thin, 1)
        for item in others:
            item.visible_camera = layer == 'back'
        scene.render.filepath = str(OUT_DIR / f'hall_{name}_{layer}.webp')
        bpy.ops.render.render(write_still=True)
        print(f'[저장] {scene.render.filepath}')
    # 소실점(눈높이)이 화면 위에서 몇 %에 있는지 -> EntranceView.vue 의 transform-origin 과 같아야 한다
    print(f'[소실점] {name}: {50 + shift * max(width, height) / height * 100:.1f}%')
