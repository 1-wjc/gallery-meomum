"""calm_floor.py : 헤링본 그늘(AO) 지도에서 결 없는 바닥 텍스처 3장을 만든다

사용 예시 (저장소 맨 위 폴더에서, numpy·Pillow 가 있는 파이썬으로):
    1) ambientCG 'WoodFloor012' (CC0) 1K-JPG 를 받아 압축을 푼다
    2) python pipeline/textures/calm_floor.py <압축 푼 폴더> frontend/public/textures
    -> floor_color.jpg (밝은 오크, 판자마다 밝기 ±12% + 판자 틈, 2048px), floor_normal.jpg (틈만 패임), floor_roughness.jpg
    -> 원본 판자 배치를 2×2 로 이어 붙인 크기라 웹의 FLOOR_TILE 은 원본 한 장의 2배(2.4m)

- 원본의 나뭇결은 쓰지 않는다 (전시실 바닥이 어지러워 보여서). 판자 배치(헤링본)만 그늘 지도에서 가져온다
- 판자 색은 오크·티크·호두나무를 섞은 헤링본 사진에서 색만 뽑았다 (사진 자체는 쓰지 않는다)
- 텍스처에 실제 색을 담고, 웹에서는 look.js 의 floorTint 와 곱한다 -> floorTint 는 방 조명에 맞춰 전체를 살짝 밝히는 값
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

src, out = Path(sys.argv[1]), Path(sys.argv[2])
# 판자 색: 참고 사진(오크·호두나무·티크를 섞은 헤링본)에서 뽑은 세 가지 나무 색
#  -> 텍스처에 실제 색을 담는다. 웹의 floorTint 는 전체 밝기·색만 살짝 맞추는 값 (흰색이면 그대로)
TONES = {
    'oak': ('#cfb08a', 1.0),        # 밝은 오크 (색, 비율) // 오크로만 깐다. 사진 색(#c19873)에서 붉은기를 빼 아이보리 벽과 맞춤
    # 'teak': ('#936642', 0.35),    # 호박색 티크 (섞으려면 주석을 풀고 비율을 정한다)
    # 'walnut': ('#85604f', 0.25),  # 짙은 호두나무
}
TONE_JITTER = 0.12      # 같은 나무끼리도 판자마다 밝기가 ± 이만큼 다르다

REPEAT = 2              # 원본 판자 배치를 REPEAT×REPEAT 로 이어 붙여 판자마다 따로 색칠 -> 같은 색 배치가 덜 반복된다
SEED = 7                # 판자 색 무작위 씨앗 (바꾸면 다른 배치)

ao = np.asarray(Image.open(src / 'WoodFloor012_1K-JPG_AmbientOcclusion.jpg').convert('L'), dtype=np.float32)
N = ao.shape[0]
BIG = N * REPEAT

# 1. 원본 판자 나누기: 3×3 으로 이어 붙인 뒤 가운데 판만 채운다 (가장자리에서 잘린 판자도 한 덩어리로)
#    틈 선이 1px 이라 군데군데 끊겨 칠하기가 새어 나간다 -> 어두운 선을 1px 두껍게(최솟값 필터) 한 뒤 나눈다
#    판자마다 '이 점이 판자 왼쪽 위 모서리에서 얼마나 떨어져 있는지'(offset)를 적어 둔다
closed = np.asarray(Image.fromarray(ao.astype(np.uint8)).filter(ImageFilter.MinFilter(3)), dtype=np.float32)
labels = Image.fromarray(np.tile(closed > 245, (3, 3)).astype(np.int32), mode='I')
offset_x = np.zeros((N, N), dtype=np.int64)
offset_y = np.zeros((N, N), dtype=np.int64)
is_plank = np.zeros((N, N), dtype=bool)
next_id = 2
while True:
    center = np.asarray(labels)[N:2 * N, N:2 * N]
    seeds = np.argwhere(center == 1)
    if len(seeds) == 0:
        break
    y, x = seeds[0]
    ImageDraw.floodfill(labels, (int(x) + N, int(y) + N), next_id)
    arr = np.asarray(labels)
    ys, xs = np.where(arr == next_id)
    cy, cx = np.where(arr[N:2 * N, N:2 * N] == next_id)
    offset_x[cy, cx] = cx + N - xs.min()
    offset_y[cy, cx] = cy + N - ys.min()
    is_plank[cy, cx] = True
    next_id += 1

# 2. 큰 판(REPEAT×REPEAT)의 판자 하나하나에 번호: 판자 왼쪽 위 모서리 위치를 큰 판 크기로 나눈 나머지
#    -> 큰 판 안의 복사본끼리는 다른 번호(다른 색), 큰 판 가장자리에서 잘린 조각끼리는 같은 번호(이음매 없음)
Y, X = np.mgrid[0:BIG, 0:BIG]
bx, by = X % N, Y % N
anchor_x = (X - offset_x[by, bx]) % BIG
anchor_y = (Y - offset_y[by, bx]) % BIG
keys = np.where(is_plank[by, bx], anchor_y * BIG + anchor_x, -1)
unique, inverse = np.unique(keys, return_inverse=True)
inverse = inverse.reshape(BIG, BIG)

# 3. 판자마다 세 나무 중 하나를 비율대로 고르고, 밝기를 조금씩 흔든다
rng = np.random.default_rng(SEED)
tone_rgb = np.array([[int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)] for c, _ in TONES.values()])
weights = np.array([w for _, w in TONES.values()])
pick = rng.choice(len(TONES), size=len(unique), p=weights / weights.sum())
light = 1 + TONE_JITTER * (rng.random(len(unique)) * 2 - 1)
palette = tone_rgb[pick] * light[:, None]
palette[unique == -1] = tone_rgb.mean(axis=0)                           # 판자 틈은 평균 색
tone = palette[inverse]
plank_count = int((unique != -1).sum())

# 4. 색: 판자 색 × 판자 틈(그늘) -> 살짝 흐려 계단 현상 없애기
ao = np.tile(ao, (REPEAT, REPEAT))
seam = (0.62 + 0.38 * (ao / 255))[..., None]
color = np.clip(tone * seam * 255, 0, 255).astype(np.uint8)
Image.fromarray(color, mode='RGB').filter(ImageFilter.GaussianBlur(0.6)).save(out / 'floor_color.jpg', quality=85, optimize=True)

# 5. 노멀: 판자 틈만 살짝 패인 높이로 계산 (결 요철 없음). 색과 같은 크기의 판을 덮게 큰 판으로
height = np.asarray(Image.fromarray(ao.astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), dtype=np.float32) / 255
dy, dx = np.gradient(height)
strength = 3.0
n = np.dstack([-dx * strength, dy * strength, np.ones_like(dx)])
n /= np.linalg.norm(n, axis=2, keepdims=True)
normal = ((n * 0.5 + 0.5) * 255).astype(np.uint8)
Image.fromarray(normal).resize((512 * REPEAT, 512 * REPEAT), Image.LANCZOS).save(out / 'floor_normal.jpg', quality=85, optimize=True)

# 6. 거칠기: 고르게 (재질 거칠기 1.6 과 곱해 약 0.5), 틈은 조금 더 거칠게
rough = np.clip((0.32 + 0.15 * (1 - ao / 255)) * 255, 0, 255).astype(np.uint8)
Image.fromarray(rough).resize((256 * REPEAT, 256 * REPEAT), Image.LANCZOS).save(out / 'floor_roughness.jpg', quality=85, optimize=True)

print('[판자]', plank_count, '개')
for name in ('floor_color', 'floor_normal', 'floor_roughness'):
    p = out / f'{name}.jpg'
    print(name, Image.open(p).size, p.stat().st_size // 1024, 'KB')
