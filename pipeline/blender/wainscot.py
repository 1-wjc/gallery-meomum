"""wainscot.py : 벽 아래 판넬(웨인스코팅)을 블렌더로 만들어 glb 파일로 내보낸다

사용 예시 (저장소 맨 위 폴더에서, 블렌더 설치 후):
    blender -b -P pipeline/blender/wainscot.py
    -> frontend/public/models/wainscot.glb

- 모양: 메트로폴리탄 미술관 전시실 벽 참고. 높은 걸레받이 + 판자 벽 + 몰딩 사각 틀(판넬) + 위쪽 둥근 난간 몰딩
- 벽 길이별로 한 줄씩: wainscot_long (옆 벽 12m), wainscot_short (안쪽 벽 8m). 웹이 벽마다 복사해 건다
- 조각을 모두 하나로 합쳐 벽 한 면 = 그리기 1번 -> 저사양에서도 가볍다
- 색은 웹에서 look.js 의 trim 으로 바꿔 끼운다 -> 여기서는 모양과 재질 이름(trim)만 정한다
- 좌표: x = 벽을 따라, z = 위, 벽 면은 y = 0 이고 방 안쪽이 -y (내보내면 웹의 +z 가 방 안쪽)
"""
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = ROOT / 'frontend' / 'public' / 'models' / 'wainscot.glb'

# 벽 길이 (m) -> frontend/src/components/gallery/room.js 의 ROOM 과 맞춘다
STRIPS = {'wainscot_long': 12, 'wainscot_short': 8}

# 높이·두께 (m) -> 맨 위 높이는 room.js 의 WAINSCOT_HEIGHT 와 맞춘다
HEIGHT = 0.8            # 난간 몰딩 윗면까지
BASE_HEIGHT = 0.15      # 걸레받이 높이
BASE_DEPTH = 0.028      # 걸레받이가 벽에서 나온 두께
BOARD_DEPTH = 0.014     # 판자 벽 두께
RAIL_HEIGHT = 0.05      # 난간 몰딩 높이
RAIL_DEPTH = 0.04       # 난간 몰딩 두께
FILLET_HEIGHT = 0.016   # 난간 아래 받침 몰딩 높이
FILLET_DEPTH = 0.024
STICK = 0.028           # 판넬 틀 몰딩 폭
STICK_DEPTH = 0.01      # 판넬 틀이 판자 벽에서 나온 두께
PANEL_WIDTH = 1.0       # 판넬 하나의 목표 너비 (벽 길이에 맞게 조금 늘거나 준다)
PANEL_GAP = 0.09        # 판넬 사이·양 끝 여백
PANEL_MARGIN = 0.07     # 판넬과 걸레받이·난간 사이


# ------------------------------------------------------------
# 도우미
# ------------------------------------------------------------

def add_box(x0, x1, z0, z1, depth, bevel, front=0.0, segments=2):
    """x·z 범위와 벽에서 나온 두께로 상자를 만든다 (front: 상자 뒷면이 벽에서 떨어진 거리)"""
    width, height = x1 - x0, z1 - z0
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, -(front + depth / 2), (z0 + z1) / 2))
    box = bpy.context.active_object
    box.scale = (width, depth, height)
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        modifier = box.modifiers.new('bevel', 'BEVEL')
        modifier.width = bevel
        modifier.segments = segments
    return box


def build_strip(name, length, material):
    """벽 길이만큼 웨인스코팅 한 줄을 만들어 하나의 물체로 합친다"""
    half = length / 2
    parts = []
    rail_bottom = HEIGHT - RAIL_HEIGHT
    # 1. 판자 벽, 걸레받이, 난간 몰딩, 받침 몰딩
    parts.append(add_box(-half, half, 0, rail_bottom, BOARD_DEPTH, 0))
    parts.append(add_box(-half, half, 0, BASE_HEIGHT, BASE_DEPTH, 0.006, segments=1))
    parts.append(add_box(-half, half, rail_bottom, HEIGHT, RAIL_DEPTH, 0.012))
    parts.append(add_box(-half, half, rail_bottom - FILLET_HEIGHT, rail_bottom, FILLET_DEPTH, 0))
    # 2. 판넬 틀: 벽 길이를 판넬 n개로 나누고, 판넬마다 몰딩 4개로 사각 틀을 두른다
    count = max(1, round((length - PANEL_GAP) / (PANEL_WIDTH + PANEL_GAP)))
    width = (length - PANEL_GAP * (count + 1)) / count
    bottom = BASE_HEIGHT + PANEL_MARGIN
    top = rail_bottom - FILLET_HEIGHT - PANEL_MARGIN
    for i in range(count):
        x0 = -half + PANEL_GAP + i * (width + PANEL_GAP)
        x1 = x0 + width
        frame = [
            (x0, x1, top - STICK, top),            # 위
            (x0, x1, bottom, bottom + STICK),      # 아래
            (x0, x0 + STICK, bottom, top),         # 왼쪽
            (x1 - STICK, x1, bottom, top),         # 오른쪽
        ]
        for fx0, fx1, fz0, fz1 in frame:
            # 판넬 틀은 모서리를 깎지 않는다 -> 88개라 깎으면 점이 몇 배로 늘어 파일이 무거워진다
            parts.append(add_box(fx0, fx1, fz0, fz1, STICK_DEPTH, 0, front=BOARD_DEPTH))
    # 3. 모디파이어를 확정한 뒤 하나로 합친다 (합치면 맨 앞 물체의 모디파이어만 남으므로 먼저 확정)
    bpy.ops.object.select_all(action='DESELECT')
    for part in parts:
        part.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.convert(target='MESH')
    bpy.ops.object.join()
    strip = bpy.context.active_object
    strip.name = name
    strip.data.name = name
    strip.data.materials.clear()
    strip.data.materials.append(material)
    print(f'[만듦] {name}: {length}m, 판넬 {count}개 (너비 {width:.2f}m), 꼭짓점 {len(strip.data.vertices)}개')
    return strip


# ------------------------------------------------------------
# 만들기
# ------------------------------------------------------------

# 1. 빈 장면에서 시작
bpy.ops.wm.read_factory_settings(use_empty=True)
trim = bpy.data.materials.new('trim')
trim.diffuse_color = (0.84, 0.81, 0.75, 1)

# 2. 벽 길이별로 한 줄씩. 서로 겹치지 않게 내보낸 뒤 웹이 제자리로 옮긴다
for offset, (name, length) in enumerate(STRIPS.items()):
    strip = build_strip(name, length, trim)
    strip.location.y = offset * 2

# 3. glb 로 내보내기 (y가 위쪽인 좌표)
OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(OUT_PATH), export_format='GLB', export_apply=True, export_yup=True)
print(f'[저장] {OUT_PATH} ({OUT_PATH.stat().st_size / 1024:.1f} KB)')
