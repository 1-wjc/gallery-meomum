"""cornice.py : 벽과 천장이 만나는 곳의 몰딩(코니스)을 블렌더로 만들어 glb 파일로 내보낸다

사용 예시 (저장소 맨 위 폴더에서, 블렌더 설치 후):
    blender -b -P pipeline/blender/cornice.py
    -> frontend/public/models/cornice.glb

- 모양: 메트로폴리탄 미술관 전시실 벽 위쪽 참고. 벽에 붙은 넓은 띠(프리즈) + 계단처럼 튀어나온 오목한 왕관 몰딩
- 옆모습(단면)을 점으로 찍어 판을 만들고 벽 길이만큼 두께(Solidify)를 줘서 길게 뽑는다 -> 점이 적어 가볍다
- 벽 길이별로 한 줄씩: cornice_long (옆 벽 12m), cornice_short (안쪽 벽 8m). 웹이 벽마다 복사해 건다
- 색은 웹에서 look.js 의 trim 으로 바꿔 끼운다 (웨인스코팅과 같은 그레이지)
- 좌표: x = 벽을 따라, z = 위, 벽 면은 y = 0 이고 방 안쪽이 -y (wainscot.py 와 같다)
"""
import math
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = ROOT / 'frontend' / 'public' / 'models' / 'cornice.glb'

# 벽 길이 (m) -> frontend/src/components/gallery/room.js 의 ROOM 과 맞춘다
STRIPS = {'cornice_long': 12, 'cornice_short': 8}
CEILING = 3.5           # 천장 높이 (room.js 의 ROOM.height)

# 단면 치수 (m): 천장에서 아래로 잰 깊이(drop), 벽에서 나온 두께(out)
FRIEZE_DROP = 0.42      # 프리즈 띠 아래 끝 (천장에서 42cm 아래)
FRIEZE_OUT = 0.012      # 프리즈 띠 두께
BEAD_HEIGHT = 0.025     # 띠 아래 끝의 작은 몰딩
BEAD_OUT = 0.03
STEP_DROP = 0.2         # 왕관 몰딩이 시작하는 곳
STEP_OUT = 0.04
COVE_RADIUS = 0.12      # 오목한 곡면 반지름
COVE_STEPS = 8          # 곡면을 나누는 점 수
TOP_OUT = 0.19          # 천장에 붙은 맨 윗단 두께
TOP_HEIGHT = 0.04


# ------------------------------------------------------------
# 단면
# ------------------------------------------------------------

def profile():
    """몰딩 단면의 점 목록 (out, z)을 돌려준다 -> 벽 쪽 아래에서 시작해 바깥 선을 따라 천장까지, 벽으로 돌아온다"""
    bottom = CEILING - FRIEZE_DROP
    step = CEILING - STEP_DROP
    cove_top = step + COVE_RADIUS
    points = [
        (0, bottom),
        (BEAD_OUT, bottom),                       # 띠 아래 작은 몰딩
        (BEAD_OUT, bottom + BEAD_HEIGHT),
        (FRIEZE_OUT, bottom + BEAD_HEIGHT),       # 넓은 프리즈 띠
        (FRIEZE_OUT, step - 0.025),
        (STEP_OUT, step - 0.025),                 # 왕관 몰딩 아래 단
        (STEP_OUT, step),
    ]
    # 오목한 곡면: 중심이 방 쪽(바깥·아래)에 있는 1/4 원 -> 벽 쪽 아래에서 바깥 위로 휘어 올라간다
    center = (STEP_OUT + COVE_RADIUS, step)
    for i in range(1, COVE_STEPS + 1):
        angle = math.pi - (math.pi / 2) * i / COVE_STEPS   # 180도 -> 90도
        points.append((center[0] + COVE_RADIUS * math.cos(angle), center[1] + COVE_RADIUS * math.sin(angle)))
    points += [
        (TOP_OUT, cove_top),                      # 맨 윗단
        (TOP_OUT, CEILING),
        (0, CEILING),                             # 천장을 따라 벽으로
    ]
    return points


def build_strip(name, length, material):
    """단면을 벽 길이만큼 뽑아 몰딩 한 줄을 만든다"""
    points = profile()
    mesh = bpy.data.meshes.new(name)
    # 단면은 x = 0 평면 (y = -out, z) -> 면이 x 쪽을 보므로 Solidify 두께가 벽 길이 방향이 된다
    mesh.from_pydata([(0, -out, z) for out, z in points], [], [list(range(len(points)))])
    strip = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(strip)
    solid = strip.modifiers.new('solid', 'SOLIDIFY')
    solid.thickness = length
    solid.offset = 0               # 가운데에서 양쪽으로 반씩
    strip.data.materials.append(material)
    print(f'[만듦] {name}: {length}m, 단면 점 {len(points)}개')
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

# 3. glb 로 내보내기 (모디파이어 적용, y가 위쪽인 좌표)
OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(OUT_PATH), export_format='GLB', export_apply=True, export_yup=True)
print(f'[저장] {OUT_PATH} ({OUT_PATH.stat().st_size / 1024:.1f} KB)')
