"""barrier.py : 작품 앞 차단봉과 줄을 블렌더로 만들어 glb 파일로 내보낸다

사용 예시 (저장소 맨 위 폴더에서):
    blender -b -P pipeline/blender/barrier.py
    -> frontend/public/models/barrier.glb
    blender -b -P pipeline/blender/gallery_light.py      # 자리나 크기를 바꾸면 그림자도 다시 굽는다

- 모양: 둥글납작한 받침 + 가는 기둥 + 기둥 사이의 가는 줄 (미술관 전시실의 낮은 차단봉 참고)
- 왼쪽 벽 -> 안쪽 벽 -> 오른쪽 벽을 따라 ㄷ자로 한 줄. 모두 한 물체로 합친다 -> 웹에서 그리기 1번
- 색은 웹에서 look.js 값으로 바꿔 끼운다 -> 여기서는 모양과 재질 '이름'(steel, cord)만 정한다
- 좌표: 웹 (x, y, z) = 블렌더 (x, z, -y). 방 치수는 frontend/src/components/gallery/room.js 와 같아야 한다
"""
import math
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = ROOT / 'frontend' / 'public' / 'models' / 'barrier.glb'

# 자리 (m)
WALL_X = 4.0            # 옆 벽
BACK_Y = 5.0            # 안쪽 벽 (웹 z -5)
GAP = 0.8               # 벽에서 떨어진 거리 -> 카메라가 가장 가까이 서는 1.5m 보다 짧게
FRONT_Y = -6.0          # 입구 쪽 끝 (웹 z 6)
SIDE_SPANS = 6          # 옆 벽을 나누는 칸 수 (한 칸 1.7m) -> 기둥이 작품 정면을 비켜 선다
BACK_SPANS = 3          # 안쪽 벽을 나누는 칸 수 (한 칸 약 2.1m) -> 작품이 칸 가운데에 온다

# 차단봉 크기 (m)
POST_HEIGHT = 0.42
CORD_HEIGHT = 0.395     # 줄이 걸리는 높이
CORD_SAG = 0.012        # 줄 가운데가 처지는 깊이
CORD_RADIUS = 0.003
CORD_STEPS = 8          # 처진 줄을 나누는 수
SEGMENTS = 24           # 둥근 면을 나누는 수
# 옆모습 (반지름, 높이): 받침 -> 기둥 -> 줄을 거는 머리
PROFILE = [
    (0.110, 0.000), (0.110, 0.006), (0.106, 0.010), (0.030, 0.015), (0.014, 0.018), (0.009, 0.026),
    (0.009, 0.380), (0.013, 0.384), (0.013, 0.412), (0.010, POST_HEIGHT),
]


def add_mesh(name, points, faces, material):
    """점과 면으로 물체를 만든다"""
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    mesh.materials.append(material)
    item = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(item)
    return item


def add_post(x, y, material):
    """옆모습을 한 바퀴 돌려 차단봉 하나를 세운다"""
    points, faces = [], []
    for radius, z in PROFILE:
        for i in range(SEGMENTS):
            angle = 2 * math.pi * i / SEGMENTS
            points.append((x + radius * math.cos(angle), y + radius * math.sin(angle), z))
    for ring in range(len(PROFILE) - 1):
        for i in range(SEGMENTS):
            a, b = ring * SEGMENTS + i, ring * SEGMENTS + (i + 1) % SEGMENTS
            faces.append((a, b, b + SEGMENTS, a + SEGMENTS))
    faces.append(tuple(range(len(points) - SEGMENTS, len(points))))   # 윗면. 바닥에 닿는 면은 보이지 않아 뺀다
    return add_mesh('post', points, faces, material)


def add_cord(start, end, material):
    """두 기둥 사이에 살짝 처진 줄을 건다 (단면은 육각형)"""
    (x0, y0), (x1, y1) = start, end
    length = math.hypot(x1 - x0, y1 - y0)
    side_x, side_y = -(y1 - y0) / length, (x1 - x0) / length   # 줄의 옆 방향
    points, faces = [], []
    for step in range(CORD_STEPS + 1):
        t = step / CORD_STEPS
        z = CORD_HEIGHT - CORD_SAG * 4 * t * (1 - t)
        for i in range(6):
            angle = 2 * math.pi * i / 6
            out = CORD_RADIUS * math.cos(angle)
            points.append((x0 + (x1 - x0) * t + side_x * out, y0 + (y1 - y0) * t + side_y * out, z + CORD_RADIUS * math.sin(angle)))
    for step in range(CORD_STEPS):
        for i in range(6):
            a, b = step * 6 + i, step * 6 + (i + 1) % 6
            faces.append((a, a + 6, b + 6, b))
    return add_mesh('cord', points, faces, material)


# 1. 빈 장면
bpy.ops.wm.read_factory_settings(use_empty=True)
steel, cord = bpy.data.materials.new('steel'), bpy.data.materials.new('cord')

# 2. 기둥 자리: 왼쪽 벽 입구 쪽에서 시작해 안쪽 벽을 지나 오른쪽 벽 입구 쪽까지
line_x, line_y = WALL_X - GAP, BACK_Y - GAP
side = [FRONT_Y + (line_y - FRONT_Y) * i / SIDE_SPANS for i in range(SIDE_SPANS + 1)]
inner = [-line_x + 2 * line_x * i / BACK_SPANS for i in range(1, BACK_SPANS)]
spots = [(-line_x, y) for y in side] + [(x, line_y) for x in inner] + [(line_x, y) for y in reversed(side)]
parts = [add_post(x, y, steel) for x, y in spots]
parts += [add_cord(start, end, cord) for start, end in zip(spots, spots[1:])]

# 3. 하나로 합치고, 꺾인 모서리만 또렷하게 나머지는 매끈하게
for part in parts:
    part.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
barrier = bpy.context.active_object
barrier.name = barrier.data.name = 'barrier'
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))

# 4. 내보내기
bpy.ops.export_scene.gltf(filepath=str(OUT_PATH), export_format='GLB', export_apply=True, export_yup=True, export_texcoords=False)
triangles = sum(len(face.vertices) - 2 for face in barrier.data.polygons)
print(f'[저장] {OUT_PATH.name} 기둥 {len(spots)}개, 삼각형 {triangles}개, {OUT_PATH.stat().st_size / 1024:.1f} KB')
