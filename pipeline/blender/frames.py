"""frames.py : 메트로폴리탄 미술관 액자 소장품을 참고한 액자 28종을 블렌더로 만들어 glb 파일로 내보낸다

사용 예시 (저장소 맨 위 폴더에서, 블렌더 설치 후):
    blender -b -P pipeline/blender/frames.py                  # 28종 모두
    blender -b -P pipeline/blender/frames.py -- swept leaf    # 고른 것만
    -> frontend/public/models/frames/<이름>.glb

- 작품마다 비율이 달라 액자를 통째로 늘리면 장식이 찌그러진다
  -> 조각(corner 모서리, tile 반복 조각, center 변 가운데 장식)으로 내보내고, 웹(frames.js)이 작품 크기에 맞춰 조립한다
- 큰 굴곡은 모델(점)로, 잎맥·구슬 같은 작은 굴곡은 노멀맵으로 낸다 -> 점이 적어 저사양에서도 가볍다
- 모양·치수는 Met 소장품 사진(퍼블릭 도메인)을 보고 단순하게 다시 그렸다. 실물을 그대로 옮긴 것이 아니다
- 좌표: x = 변을 따라, t = 바깥 끝에서 안쪽으로, z = 벽에서 앞으로 (모두 m)
  '위쪽 변'을 만들면 웹이 90도씩 돌려 네 변에 쓴다
"""
import sys
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / 'frontend' / 'public' / 'models' / 'frames'

TEX_HEIGHT = 256         # 텍스처 세로 = 단면 방향 픽셀 수
PIXEL = 0.0006           # 텍스처 1픽셀의 길이 (0.6mm)
PAD = 4                  # 조각 사이 여유 픽셀 -> 멀리서 볼 때 옆 조각 색이 번지지 않게
HARD_ANGLE = 0.5         # 단면이 이보다(라디안) 크게 꺾이면 각진 모서리로 둔다


# ------------------------------------------------------------
# 단면 그리기: 점 목록 (t, z)
# ------------------------------------------------------------

def ovolo(t0, z0, t1, z1, n=5):
    """볼록한 1/4 곡면: 먼저 z 가 변하고 나중에 t 가 변한다"""
    a = np.linspace(0, np.pi / 2, n + 1)
    return list(zip(t0 + (t1 - t0) * (1 - np.cos(a)), z0 + (z1 - z0) * np.sin(a)))


def cove(t0, z0, t1, z1, n=5):
    """오목한 1/4 곡면: 먼저 t 가 변하고 나중에 z 가 변한다"""
    a = np.linspace(0, np.pi / 2, n + 1)
    return list(zip(t0 + (t1 - t0) * np.sin(a), z0 + (z1 - z0) * (1 - np.cos(a))))


def torus(t0, t1, z, height, n=6):
    """반원 몰딩"""
    a = np.linspace(0, np.pi, n + 1)
    return list(zip((t0 + t1) / 2 - (t1 - t0) / 2 * np.cos(a), z + height * np.sin(a)))


def ogee(t0, z0, t1, z1, n=8):
    """S자 곡면"""
    u = np.linspace(0, 1, n + 1)
    return list(zip(t0 + (t1 - t0) * u, z0 + (z1 - z0) * (3 * u ** 2 - 2 * u ** 3)))


# ------------------------------------------------------------
# 장식 그리기: (x, t) 위치의 높이(m)를 돌려준다
# ------------------------------------------------------------

def dome(d):
    """중심에서 거리 d(0~1) 의 둥근 언덕 높이"""
    return np.sqrt(np.clip(1 - d ** 2, 0, 1))


def step(a, b, v):
    """a 에서 b 로 부드럽게 0 -> 1"""
    u = np.clip((v - a) / (b - a), 0, 1)
    return u * u * (3 - 2 * u)


def repeat(x, period, shift=0.0):
    """x 를 period 마다 되풀이되는 -period/2 ~ period/2 로 바꾼다"""
    return (x - shift + period / 2) % period - period / 2


def beads(x, t, center, radius, period):
    """구슬 줄"""
    return radius * 0.9 * dome(np.hypot(repeat(x, period), t - center) / radius)


def bead_and_reel(x, t, center, radius, period):
    """긴 구슬 하나와 작은 구슬 셋이 되풀이되는 줄"""
    xl = repeat(x, period)
    half = period * 0.2
    long_bead = dome(np.hypot(np.maximum(np.abs(xl) - half, 0), t - center) / radius)
    small = np.zeros_like(x)
    for k in (-1, 0, 1):
        c = repeat(x, period, period / 2 + k * period * 0.135)
        small = np.maximum(small, dome(np.hypot(c / 0.9, t - center) / (radius * 0.95)))
    return radius * 0.8 * np.maximum(long_bead, small)


def rope(x, t, t0, t1, period, height):
    """꼬인 끈"""
    q = (t - (t0 + t1) / 2) / ((t1 - t0) / 2)
    strand = np.abs(np.sin(np.pi * (x / period + 0.45 * q))) ** 0.6
    return height * dome(q) * strand


def ripple(x, t, t0, t1, period, height):
    """잔물결 몰딩 (흑단 액자)"""
    inside = step(t0, t0 + 0.001, t) * (1 - step(t1 - 0.001, t1, t))
    return height * inside * (0.5 + 0.5 * np.cos(2 * np.pi * x / period))


def leaf(x, t, x0, t0, angle, length, width, height, lobes=4):
    """뿌리 (x0, t0) 에서 angle 방향으로 뻗은 아칸서스 잎. angle 0 = +x, 90도 = 안쪽"""
    dx, dt = x - x0, t - t0
    along = (dx * np.cos(angle) + dt * np.sin(angle)) / length
    side = (-dx * np.sin(angle) + dt * np.cos(angle)) / width
    u = np.clip(along, 0, 1)
    edge = np.sin(np.pi * u ** 0.75) ** 0.8 * (0.78 + 0.22 * np.abs(np.sin(np.pi * lobes * (u - 0.1 * np.abs(side)))))
    q = np.abs(side) / np.maximum(edge, 1e-3)
    body = np.sqrt(np.clip(1 - q ** 2, 0, 1)) * (along > 0) * (along < 1)
    vein = 0.72 + 0.28 * np.abs(np.sin(np.pi * lobes * (u - 0.45 * np.abs(side))))
    rib = 1 - 0.45 * np.exp(-(side / 0.09) ** 2)      # 가운데 잎맥은 파인다
    return height * body * vein * rib


def fan(x, t, x0, t0, angle, radius, spread, lobes, height):
    """(x0, t0) 에서 angle 쪽으로 펼친 조개·부채 모양"""
    dx, dt = x - x0, t - t0
    r = np.hypot(dx, dt)
    theta = np.angle(np.exp(1j * (np.arctan2(dt, dx) - angle)))
    q = theta / spread
    lobe = np.abs(np.cos(np.pi * lobes * q / 2))
    reach = radius * (0.82 + 0.18 * lobe) * (1 - 0.18 * q ** 2)
    u = r / reach
    body = dome(np.clip(u, 0, 1) ** 3) * (np.abs(q) < 1)
    core = 1.1 * dome(r / (radius * 0.24))            # 가운데 동그란 알
    return height * np.maximum(body * (0.3 + 0.7 * lobe ** 0.7) * step(0.12, 0.45, u), core)


def spiral(x, t, x0, t0, radius, hand, height, turns=1.6, start=0.0, thick=0.15):
    """소용돌이. hand = 1 또는 -1 (감기는 방향), start = 바깥 끝이 시작하는 각도"""
    dx, dt = x - x0, t - t0
    r = np.hypot(dx, dt)
    theta = (hand * (np.arctan2(dt, dx) - start)) % (2 * np.pi)
    out = np.zeros_like(x)
    for k in range(int(np.ceil(turns)) + 1):
        phase = (theta + 2 * np.pi * k) / (2 * np.pi * turns)
        line = radius * (1 - 0.85 * phase)
        width = radius * thick * (1 - 0.4 * phase)
        out = np.maximum(out, dome((r - line) / width) * (phase <= 1))
    return height * np.maximum(out, dome(r / (radius * 0.24)))


def knull(x, t, t0, t1, period, height, slant=0.0):
    """나란히 선 둥근 홈줄 (gadroon). slant 만큼 비스듬히 눕는다"""
    return height * band(t, t0, t1, 0.0008) * (0.5 + 0.5 * np.cos(2 * np.pi * (x + slant * (t - t0)) / period))


def hatch(x, t, t0, t1, period, depth):
    """바탕에 그은 가는 빗금 (음수 = 파인 선)"""
    lines = np.maximum(np.exp(-(repeat(x + t, period) / (period * 0.14)) ** 2),
                       np.exp(-(repeat(x - t, period) / (period * 0.14)) ** 2))
    return -depth * band(t, t0, t1) * lines


def dots(x, t, center, radius, period, depth):
    """정으로 찍은 점 줄 (음수 = 파인 점)"""
    return -depth * dome(np.hypot(repeat(x, period), t - center) / radius)


def band(t, t0, t1, soft=0.0015):
    """t0~t1 안에서만 1"""
    return step(t0, t0 + soft, t) * (1 - step(t1 - soft, t1, t))


def biggest(*heights):
    """겹친 장식은 높은 쪽만 보인다"""
    out = heights[0]
    for h in heights[1:]:
        out = np.maximum(out, h)
    return out


def vine(x, t, t0, t1, period, height):
    """물결치는 덩굴 + 소용돌이 + 잎"""
    mid, half = (t0 + t1) / 2, (t1 - t0) / 2
    wave = mid + half * 0.5 * np.sin(2 * np.pi * x / period)
    out = 0.75 * height * dome((t - wave) / (half * 0.13))
    for sign in (1, -1):
        xl = repeat(x, period, period * (0.25 if sign == 1 else 0.75))
        out = biggest(
            out,
            spiral(xl, t, 0, mid - sign * half * 0.28, half * 0.62, sign, height, start=np.pi / 2 * sign),
            leaf(xl, t, period * 0.1, mid + sign * half * 0.25, sign * 0.5, half * 1.1, half * 0.4, height * 0.9),
            leaf(xl, t, -period * 0.1, mid + sign * half * 0.25, np.pi - sign * 0.5, half * 1.1, half * 0.4, height * 0.9),
        )
    return out * band(t, t0, t1)


def leaf_and_tongue(x, t, t0, t1, period, height):
    """작은 잎이 나란히 선 안쪽 테두리"""
    xl = repeat(x, period)
    xm = repeat(x, period, period / 2)
    size = t1 - t0
    return biggest(
        leaf(xl, t, 0, t1, -np.pi / 2, size, period * 0.42, height, 3),
        0.7 * leaf(xm, t, 0, t0, np.pi / 2, size * 0.7, period * 0.2, height, 1),
    )


# ------------------------------------------------------------
# 재료: (밝은 색, 틈의 색, 금속성, 거칠기) // 색은 sRGB 0~1
# ------------------------------------------------------------

def rgb(code):
    return np.array([int(code[i:i + 2], 16) / 255 for i in (1, 3, 5)])


FINISHES = {
    'gold': (rgb('#dcab62'), rgb('#54301a'), 0.8, 0.40),           # 금박 + 틈에 비치는 붉은 바탕칠(bole)
    'old_gold': (rgb('#bd8f55'), rgb('#3d2817'), 0.75, 0.48),      # 오래돼 가라앉은 금
    'pale_gold': (rgb('#dfc198'), rgb('#69503a'), 0.75, 0.42),     # 옅은 금
    'red_gold': (rgb('#c08a45'), rgb('#4a2113'), 0.75, 0.42),      # 붉은 기가 도는 금
    'ebony': (rgb('#2a2523'), rgb('#0e0c0b'), 0.0, 0.32),          # 흑단
    'walnut': (rgb('#56301f'), rgb('#241209'), 0.0, 0.40),         # 붉은 갈색 나무
    'tortoise': (rgb('#8a4a24'), rgb('#1c0d08'), 0.0, 0.22),       # 거북 등딱지 무늬
    'maple': (rgb('#c79a62'), rgb('#8a5c32'), 0.0, 0.38),          # 단풍나무 무늬목
    'blood_gold': (rgb('#d4a45c'), rgb('#5c1a10'), 0.8, 0.42),     # 금박 + 틈에 고인 붉은 용혈(dragon's blood) 칠
    'old_silver': (rgb('#a8a294'), rgb('#2a2622'), 0.8, 0.46),     # 산화해 어두워진 은박
    'silver_gilt': (rgb('#d8cba6'), rgb('#5a3a26'), 0.8, 0.38),    # 은박에 노란 칠을 올린 은금박
    'rosewood': (rgb('#6a3322'), rgb('#26110a'), 0.0, 0.30),       # 자단 무늬목 (짙은 결)
}


# ------------------------------------------------------------
# 액자 28종 // ref = 참고한 Met 소장품 번호 (metmuseum.org/art/collection/search/<번호>)
# ------------------------------------------------------------
# width 단면 폭, tile 반복 조각 길이, corner 모서리 조각 길이, center 가운데 장식 길이(0 = 없음)
# profile 단면, relief 되풀이 장식, corner_relief·center_relief 모서리·가운데에 더하는 장식 (center 의 x 는 가운데가 0)
# finish [(여기까지 t, 재료)], bulge 모서리·가운데에서 바깥으로 부푸는 정도
# accents [dict(tile, corner, center = 0~1 가림 함수, finish = 덧칠 재료)], incised 높이가 음수인(칼로 그은) 장식

DIAGONAL = np.pi * 1.25     # 바깥 모서리를 향하는 방향


def leaf_relief(x, t):
    xl, xm = repeat(x, 0.11), repeat(x, 0.11, 0.055)
    return biggest(
        fan(xl, t, 0, 0.088, -np.pi / 2, 0.08, 1.15, 7, 0.013),
        0.8 * fan(xm, t, 0, 0.05, -np.pi / 2, 0.044, 1.0, 3, 0.011),
    ) * band(t, 0.007, 0.088)


def leaf_corner(x, t):
    return leaf(x, t, 0.094, 0.094, DIAGONAL, 0.12, 0.036, 0.017, 5)


def ogee_relief(x, t):
    return biggest(
        vine(x, t, 0.016, 0.07, 0.12, 0.0055),
        rope(x, t, 0.003, 0.012, 0.012, 0.002),
        leaf_and_tongue(x, t, 0.094, 0.108, 0.015, 0.0035),
    )


def ogee_corner(x, t):
    return biggest(
        fan(x, t, 0.05, 0.05, DIAGONAL, 0.056, 2.0, 11, 0.012),
        leaf(x, t, 0.06, 0.042, 0.0, 0.1, 0.022, 0.011, 5),
        spiral(x, t, 0.115, 0.022, 0.017, 1, 0.009, start=np.pi),
    )


def ogee_center(x, t):
    ax = np.abs(x)
    return biggest(
        fan(x, t, 0, 0.05, -np.pi / 2, 0.042, 1.7, 7, 0.011),
        leaf(ax, t, 0.012, 0.05, 0.0, 0.066, 0.02, 0.010, 4),
    )


def swept_relief(x, t):
    return biggest(
        rope(x, t, 0.004, 0.014, 0.03, 0.0025),
        leaf_and_tongue(x, t, 0.09, 0.105, 0.0187, 0.004),
    )


def swept_corner(x, t):
    return biggest(
        fan(x, t, 0.056, 0.056, DIAGONAL, 0.064, 2.3, 13, 0.016),
        spiral(x, t, 0.128, 0.026, 0.026, 1, 0.014, start=np.pi),
        spiral(x, t, 0.12, 0.074, 0.017, -1, 0.010, start=np.pi),
        leaf(x, t, 0.14, 0.05, 0.06, 0.09, 0.018, 0.009, 5),
        leaf(x, t, 0.15, 0.03, -0.12, 0.07, 0.012, 0.008, 4),
    )


def swept_center(x, t):
    ax = np.abs(x)
    return biggest(
        fan(x, t, 0, 0.05, -np.pi / 2, 0.05, 2.0, 9, 0.015),
        spiral(ax, t, 0.062, 0.03, 0.022, -1, 0.013, start=0.0),
        leaf(ax, t, 0.05, 0.06, 0.05, 0.07, 0.018, 0.009, 5),
    )


def neoclassical_relief(x, t):
    xl = repeat(x, 0.05)
    return biggest(
        leaf(xl, t, -0.022, 0.0165, 0.0, 0.044, 0.0095, 0.0045, 3),
        0.0035 * dome(np.hypot(repeat(x, 0.05, 0.025), t - 0.0165) / 0.0045),
        beads(x, t, 0.077, 0.0036, 0.00833),
    )


def astragal_relief(x, t):
    return bead_and_reel(x, t, 0.044, 0.0052, 0.07)


def ebony_relief(x, t):
    xl = repeat(x, 0.012)
    return 0.0034 * dome(np.hypot(xl / 0.0052, (t - 0.0835) / 0.0062)) * (1 - 0.35 * dome(np.hypot(xl / 0.0025, (t - 0.0835) / 0.0035)))


def cassetta_relief(x, t):
    # 가운데 띠의 덩굴무늬는 파내지 않고 긁어 그린 것이라 아주 얕다
    return biggest(
        rope(x, t, 0.004, 0.020, 0.02, 0.0045),
        rope(x, t, 0.082, 0.096, 0.0171, 0.004),
        vine(x, t, 0.028, 0.076, 0.12, 0.0012),
    )


def ripple_relief(x, t):
    return biggest(
        ripple(x, t, 0.001, 0.009, 0.006, 0.0018),
        ripple(x, t, 0.012, 0.018, 0.006, 0.0014),
        ripple(x, t, 0.078, 0.085, 0.006, 0.0014),
        ripple(x, t, 0.088, 0.096, 0.006, 0.0016),
    )


def salvator_relief(x, t):
    return leaf_and_tongue(x, t, 0.077, 0.093, 0.02, 0.0036)


def egg_and_dart(x, t, t0, t1, period, height):
    """달걀과 화살촉이 번갈아 서는 몰딩"""
    xl, xm = repeat(x, period), repeat(x, period, period / 2)
    mid, half = (t0 + t1) / 2, (t1 - t0) / 2
    egg = dome(np.hypot(xl / (period * 0.3), (t - mid) / (half * 0.8)))
    shell = dome(np.abs(np.hypot(xl / (period * 0.42), (t - mid) / (half * 0.98)) - 0.86) / 0.12)
    dart = dome(np.hypot(xm / (period * 0.06), (t - mid) / (half * 0.75)))
    return height * band(t, t0, t1, 0.0008) * biggest(egg, 0.6 * shell, 0.8 * dart)


def scallops(x, t, t0, t1, period, height):
    """반원이 이어지는 아케이드 테두리"""
    r = np.hypot(repeat(x, period), t - t1)
    return height * band(t, t0, t1, 0.0006) * dome(np.abs(r - (t1 - t0) * 0.75) / ((t1 - t0) * 0.22))


def punched_grid(x, t, t0, t1, gap, radius, depth):
    """바탕에 정으로 촘촘히 찍은 점 (엇갈린 줄)"""
    out = np.zeros_like(x)
    for k, c in enumerate(np.arange(t0 + gap / 2, t1, gap)):
        out = out + dots(x - (gap / 2 if k % 2 else 0), t, c, radius, gap, depth)
    return out


def laurel(x, t, t0, t1, period, height):
    """둥근 몰딩을 감싼 월계수 잎 다발"""
    mid, half = (t0 + t1) / 2, (t1 - t0) / 2
    xl = repeat(x, period)
    return height * band(t, t0, t1, 0.0008) * biggest(
        leaf(xl, t, -period * 0.55, mid, 0.42, period * 1.15, half * 0.5, 1.0, 1),
        leaf(xl, t, -period * 0.55, mid, -0.42, period * 1.15, half * 0.5, 1.0, 1),
        0.8 * dome(np.hypot(repeat(x, period, period * 0.5), t - mid) / (half * 0.22)),    # 열매
    )


def twisted_leaves(x, t, t0, t1, period, height):
    """비스듬히 감아 도는 아칸서스 잎 (둥근 몰딩 전체를 덮는다)"""
    size = t1 - t0
    return band(t, t0, t1) * biggest(
        leaf(repeat(x, period), t, -period * 0.55, t0 + size * 0.08, 0.75, size * 1.25, period * 0.42, height, 5),
        0.8 * leaf(repeat(x, period, period / 2), t, -period * 0.4, t0 + size * 0.3, 0.75, size * 0.8, period * 0.3, height, 3),
    )


def scroll_pair(x, t, ct, radius, height):
    """마주 보는 C자 소용돌이 한 쌍과 가운데 잎"""
    return biggest(
        spiral(x, t, -radius * 1.4, ct, radius, 1, height, start=0.0),
        spiral(x, t, radius * 1.4, ct, radius, -1, height, start=np.pi),
        leaf(np.abs(x), t, 0.0, ct, 0.0, radius * 1.3, radius * 0.45, height * 0.8, 3),
    )


def outline(shape):
    """0~1 모양의 테두리 선만 남긴다 (칼로 그은 장식)"""
    return step(0.02, 0.12, shape) * (1 - step(0.3, 0.55, shape))


# ---- 아래 18종 (12/22 추가): Met 액자 소장품 사진(퍼블릭 도메인)과 치수를 보고 그렸다 ----

def bologna_relief(x, t):
    return biggest(
        beads(x, t, 0.007, 0.004, 0.014),
        leaf(repeat(x, 0.07), t, -0.03, 0.02, 0.5, 0.075, 0.016, 0.010, 5),           # 비탈을 덮는 아칸서스 두 줄
        0.85 * leaf(repeat(x, 0.07, 0.035), t, -0.03, 0.046, 0.5, 0.06, 0.013, 0.010, 4),
        bead_and_reel(x, t, 0.096, 0.006, 0.035),
        leaf_and_tongue(x, t, 0.106, 0.114, 0.014, 0.003),
    ) * band(t, 0.001, 0.119)


def lombard_relief(x, t):
    return biggest(
        torus_beads(x, t),
        vine(x, t, 0.013, 0.049, 0.1, 0.007),                                          # 넓은 띠: 덩굴 소용돌이
        leaf_and_tongue(x, t, 0.052, 0.062, 0.0125, 0.003),
    )


def torus_beads(x, t):
    return beads(x, t, 0.005, 0.0035, 0.01)


def lombard_corner(x, t):
    return leaf(x, t, 0.034, 0.034, DIAGONAL, 0.04, 0.012, 0.008, 5)


def barbizon_relief(x, t):
    return biggest(
        band(t, 0.002, 0.03) * biggest(
            fan(repeat(x, 0.07), t, 0, 0.032, -np.pi / 2, 0.034, 1.25, 7, 0.011),
            leaf(repeat(x, 0.07, 0.035), t, -0.02, 0.016, 0.0, 0.04, 0.009, 0.009, 5)),
        hatch(x, t, 0.052, 0.085, 0.004, 0.0004),
        beads(x, t, 0.091, 0.0035, 0.007),
        leaf_and_tongue(x, t, 0.097, 0.11, 0.014, 0.003),
    )


def barbizon_corner(x, t):
    return biggest(
        fan(x, t, 0.05, 0.05, DIAGONAL, 0.06, 2.1, 11, 0.016),
        spiral(x, t, 0.12, 0.03, 0.02, 1, 0.011, start=np.pi),
        leaf(x, t, 0.1, 0.05, 0.1, 0.08, 0.015, 0.009, 5),
    )


def louis14_relief(x, t):
    return biggest(
        leaf(repeat(x, 0.05), t, -0.022, 0.014, 0.0, 0.045, 0.008, 0.006, 4),
        hatch(x, t, 0.033, 0.075, 0.005, 0.0004),
        beads(x, t, 0.0825, 0.004, 0.01),
        leaf_and_tongue(x, t, 0.09, 0.106, 0.015, 0.003),
    )


def louis14_corner(x, t):
    # 모서리의 큰 카르투슈(조개 + 소용돌이 + 잎)
    return biggest(
        fan(x, t, 0.042, 0.042, DIAGONAL, 0.065, 2.0, 11, 0.022),
        spiral(x, t, 0.11, 0.03, 0.024, 1, 0.013, start=np.pi),
        spiral(x, t, 0.1, 0.07, 0.016, -1, 0.009, start=np.pi),
        leaf(x, t, 0.12, 0.05, 0.08, 0.09, 0.016, 0.009, 5),
    )


def louis14_center(x, t):
    return biggest(
        fan(x, t, 0, 0.05, -np.pi / 2, 0.048, 1.7, 9, 0.016),
        spiral(np.abs(x), t, 0.058, 0.04, 0.018, -1, 0.01, start=0.0),
    )


def rosewood_relief(x, t):
    return ripple(x, t, 0.042, 0.049, 0.005, 0.0008)                                  # 긁어 만든 잔물결


def sienese_relief(x, t):
    return biggest(beads(x, t, 0.004, 0.0028, 0.007), beads(x, t, 0.035, 0.0028, 0.007)) \
        + band(t, 0.0155, 0.0295) * punched_grid(x, t, 0.0155, 0.0295, 0.0035, 0.0008, 0.0004)   # 띠: 정으로 찍은 점


def flemish_relief(x, t):
    return biggest(
        leaf(repeat(x, 0.03), t, -0.013, 0.0075, 0.0, 0.026, 0.0055, 0.004, 3),
        hatch(x, t, 0.017, 0.07, 0.004, 0.0004),                                        # 띠: 빗금 바탕
        scroll_pair(repeat(x, 0.12, 0.06), t, 0.0435, 0.012, 0.006),                    # 띠: C자 소용돌이
        beads(x, t, 0.077, 0.004, 0.01),
    )


def flemish_corner(x, t):
    return biggest(
        fan(x, t, 0.035, 0.035, DIAGONAL, 0.04, 1.8, 9, 0.012),
        spiral(x, t, 0.08, 0.04, 0.014, 1, 0.008, start=np.pi),
        leaf(x, t, 0.06, 0.03, 0.2, 0.06, 0.012, 0.007, 4),
    )


def florentine_relief(x, t):
    return biggest(
        knull(x, t, 0.001, 0.012, 0.008, 0.002, slant=0.8),                             # 바깥: 비스듬한 홈줄
        vine(x, t, 0.015, 0.045, 0.08, 0.0045) + punched_grid(x, t, 0.016, 0.045, 0.0025, 0.0006, 0.0002),
        beads(x, t, 0.0515, 0.003, 0.008),
    )


def florentine_corner(x, t):
    return leaf(x, t, 0.03, 0.03, DIAGONAL, 0.035, 0.011, 0.006, 5)


def empire_relief(x, t):
    return biggest(
        band(t, 0.001, 0.016) * biggest(                                                 # 바깥: 종려잎(팔메트)과 작은 잎
            fan(repeat(x, 0.04), t, 0, 0.015, -np.pi / 2, 0.014, 1.2, 7, 0.004),
            leaf(repeat(x, 0.04, 0.02), t, 0, 0.002, np.pi / 2, 0.012, 0.004, 0.003, 2)),
        beads(x, t, 0.057, 0.003, 0.006),
        leaf_and_tongue(x, t, 0.064, 0.075, 0.012, 0.0025),
    )


def empire_corner(x, t):
    return fan(x, t, 0.04, 0.04, DIAGONAL, 0.03, 3.2, 12, 0.006)                        # 모서리: 둥근 꽃


def emilia_relief(x, t):
    return biggest(
        laurel(x, t, 0.001, 0.014, 0.018, 0.004),
        egg_and_dart(x, t, 0.047, 0.065, 0.016, 0.004),
        beads(x, t, 0.0935, 0.003, 0.006),
        leaf_and_tongue(x, t, 0.099, 0.11, 0.012, 0.0022),
    )


def ovolo_relief(x, t):
    return biggest(
        vine(x, t, 0.004, 0.044, 0.14, 0.012),                                           # 큰 볼록 몰딩: 소용돌이 잎
        hatch(x, t, 0.058, 0.088, 0.004, 0.0004),
        beads(x, t, 0.095, 0.004, 0.01),
    )


def ovolo_corner(x, t):
    return biggest(
        fan(x, t, 0.03, 0.03, DIAGONAL, 0.05, 2.0, 11, 0.016),
        spiral(x, t, 0.09, 0.02, 0.018, 1, 0.01, start=np.pi),
        leaf(x, t, 0.075, 0.03, 0.0, 0.08, 0.014, 0.009, 5),
    )


def ovolo_center(x, t):
    return biggest(
        fan(x, t, 0, 0.032, -np.pi / 2, 0.04, 1.6, 9, 0.014),
        leaf(np.abs(x), t, 0.012, 0.03, 0.0, 0.06, 0.012, 0.008, 4),
    )


def rope_relief(x, t):
    return biggest(
        scallops(x, t, 0.001, 0.009, 0.008, 0.002),                                     # 바깥: 반원 아케이드
        vine(x, t, 0.01, 0.037, 0.048, 0.0009),                                           # 띠: 얕게 새긴 덩굴
        rope(x, t, 0.04, 0.052, 0.016, 0.0035),                                          # 높은 꼰 밧줄
        beads(x, t, 0.056, 0.0018, 0.004),
    )


def laurel_relief(x, t):
    return laurel(x, t, 0.023, 0.042, 0.022, 0.005)


def provence_relief(x, t):
    return biggest(
        beads(x, t, 0.0035, 0.0024, 0.0055),
        knull(x, t, 0.026, 0.033, 0.00275, 0.0012),                                       # 잔 홈줄
        beads(x, t, 0.0365, 0.0013, 0.00275),                                             # 그림 쪽: 구슬
    )


def reverse_corner_corner(x, t):
    # 모서리에 칼로 그은 소용돌이 잎 (평평한 비탈이라 높이는 음수 = 파인 선)
    lines = biggest(
        outline(leaf(x, t, 0.03, 0.035, 0.15, 0.1, 0.012, 1.0, 5)),
        outline(spiral(x, t, 0.13, 0.04, 0.014, 1, 1.0, start=np.pi)),
        outline(leaf(x, t, 0.035, 0.03, np.pi / 2 - 0.15, 0.03, 0.008, 1.0, 3)),
    )
    return -0.0005 * lines


def twisted_relief(x, t):
    return biggest(
        twisted_leaves(x, t, 0.002, 0.072, 0.06, 0.008),
        beads(x, t, 0.079, 0.0025, 0.006),
    )


def plain(x, t):
    return np.zeros_like(x)


FRAMES = {
    # 넓은 잎 조각이 이어지는 이탈리아 금박 액자 (17세기 말)
    'leaf': dict(
        ref=459778, width=0.108, tile=0.11, corner=0.165, columns=8,
        profile=[(0, 0), (0, 0.03), (0.006, 0.034), *ogee(0.006, 0.03, 0.088, 0.052), (0.092, 0.05),
                 *torus(0.092, 0.102, 0.048, 0.005, 4), (0.108, 0.02)],
        relief=leaf_relief, corner_relief=leaf_corner, finish=[(1, 'gold')],
    ),
    # 덩굴 조각과 모서리 장식이 있는 프랑스 오지(S자 단면) 액자 (1700년경)
    'ogee': dict(
        ref=460358, width=0.112, tile=0.12, corner=0.18, center=0.16, columns=8, bulge=0.005,
        profile=[(0, 0), (0, 0.05), *torus(0.002, 0.014, 0.05, 0.007, 4), *ogee(0.016, 0.056, 0.07, 0.034),
                 (0.074, 0.036), (0.078, 0.036), *cove(0.078, 0.03, 0.092, 0.024, 4), (0.094, 0.026), *ogee(0.094, 0.026, 0.108, 0.018, 4),
                 (0.112, 0.01)],
        relief=ogee_relief, corner_relief=ogee_corner, center_relief=ogee_center, finish=[(1, 'red_gold')],
    ),
    # 조개 장식 모서리, 물결치는 외곽선의 루이 15세 액자 (1740년대)
    'swept': dict(
        ref=461360, width=0.11, tile=0.15, corner=0.24, center=0.24, columns=4, bulge=0.016,
        profile=[(0, 0), (0, 0.05), *torus(0.002, 0.018, 0.052, 0.009, 5), *cove(0.09, 0.03, 0.02, 0.054, 9)[::-1],
                 (0.09, 0.034), *ogee(0.09, 0.034, 0.105, 0.024, 4), (0.11, 0.012)],
        relief=swept_relief, corner_relief=swept_corner, center_relief=swept_center, finish=[(1, 'old_gold')],
    ),
    # 잎 띠 + 매끈한 오목면 + 구슬 줄의 신고전주의 액자 (로마, 1780~1800)
    'neoclassical': dict(
        ref=461619, width=0.084, tile=0.1, corner=0.1, columns=8,
        profile=[(0, 0), (0, 0.045), (0.004, 0.048), *torus(0.005, 0.028, 0.046, 0.007, 6), (0.032, 0.046),
                 *cove(0.07, 0.022, 0.034, 0.044, 7)[::-1], (0.07, 0.024), (0.081, 0.022), (0.084, 0.01)],
        relief=neoclassical_relief, finish=[(1, 'gold')],
    ),
    # 긴 구슬과 짧은 구슬이 되풀이되는 가는 액자 (북이탈리아, 17세기 말)
    'astragal': dict(
        ref=461194, width=0.056, tile=0.07, corner=0.07, columns=1,
        profile=[(0, 0), (0, 0.018), (0.005, 0.02), *ogee(0.007, 0.02, 0.034, 0.036, 6), (0.037, 0.036), *torus(0.038, 0.050, 0.03, 0.003, 4),
                 (0.052, 0.028), (0.056, 0.012)],
        relief=astragal_relief, finish=[(1, 'pale_gold')],
    ),
    # 검은 흑단에 금빛 안쪽 테두리 (네덜란드, 1630~40)
    'ebony': dict(
        ref=461446, width=0.09, tile=0.24, corner=0.1, columns=1,
        profile=[(0, 0), (0, 0.03), *torus(0.001, 0.011, 0.03, 0.005, 5), (0.013, 0.028), *cove(0.013, 0.028, 0.023, 0.036, 4),
                 (0.026, 0.036), (0.026, 0.033), (0.072, 0.027), (0.072, 0.030), (0.076, 0.030), (0.077, 0.024), (0.09, 0.018), (0.09, 0.008)],
        relief=ebony_relief, finish=[(0.0765, 'ebony'), (1, 'gold')],
    ),
    # 꼬인 끈 두 줄 사이에 평평한 띠가 있는 카세타 액자 (볼로냐, 17세기 초)
    'cassetta': dict(
        ref=460695, width=0.1, tile=0.12, corner=0.12, columns=1,
        profile=[(0, 0), (0, 0.036), *torus(0.003, 0.021, 0.036, 0.008, 6), (0.025, 0.032), (0.027, 0.028), (0.077, 0.028), (0.079, 0.031),
                 *torus(0.081, 0.097, 0.029, 0.006, 5), (0.1, 0.012)],
        relief=cassetta_relief, finish=[(1, 'old_gold')],
    ),
    # 흑단 잔물결 몰딩 + 거북 등딱지 무늬 (빈)
    'ripple': dict(
        ref=461692, width=0.098, tile=0.36, corner=0.12, columns=1,
        profile=[(0, 0), (0, 0.022), (0.010, 0.024), (0.011, 0.029), (0.019, 0.031), (0.021, 0.034), *ogee(0.022, 0.034, 0.074, 0.058, 9),
                 (0.077, 0.056), (0.078, 0.048), (0.086, 0.046), (0.087, 0.038), (0.097, 0.034), (0.098, 0.012)],
        relief=ripple_relief, finish=[(0.0205, 'ebony'), (0.0755, 'tortoise'), (1, 'ebony')],
    ),
    # 장식 없는 갈색 몰딩 + 금빛 안쪽의 살바토르 로사 액자 (나폴리, 1740~55)
    'salvator': dict(
        ref=461173, width=0.096, tile=0.2, corner=0.12, columns=1,
        profile=[(0, 0), (0, 0.042), *torus(0.001, 0.015, 0.042, 0.007, 5), (0.017, 0.044), *cove(0.036, 0.034, 0.018, 0.044, 4)[::-1],
                 *torus(0.037, 0.047, 0.034, 0.005, 4), *cove(0.074, 0.02, 0.049, 0.036, 6)[::-1], (0.076, 0.024), *ogee(0.076, 0.024, 0.093, 0.016, 4),
                 (0.096, 0.008)],
        relief=salvator_relief, finish=[(0.048, 'walnut'), (1, 'red_gold')],
    ),
    # 단풍나무 무늬목을 붙인 평평한 비더마이어 액자 (뮌헨, 1830~40)
    'biedermeier': dict(
        ref=461077, width=0.05, tile=0.4, corner=0.06, columns=1,
        profile=[(0, 0), (0, 0.026), *ovolo(0, 0.026, 0.004, 0.030, 3), (0.043, 0.030), (0.0435, 0.026), (0.05, 0.024), (0.05, 0.008)],
        relief=plain, finish=[(0.0432, 'maple'), (1, 'ebony')],
    ),

    # ---- 아래 18종 (12/22 추가). 폭은 Met 치수의 (바깥 - 그림 자리) / 2. 12cm 넘게 넓은 액자는 12cm 안으로 줄였다 ----

    # 그림 쪽이 높고 비탈 전체를 아칸서스로 덮은 리버스 액자 (볼로냐, 1640년경) // 실제 폭 24cm -> 12cm
    'bologna': dict(
        ref=459925, width=0.12, tile=0.14, corner=0.14, columns=10,
        profile=[(0, 0), (0, 0.028), *torus(0.002, 0.012, 0.028, 0.005, 4), (0.013, 0.027), *ogee(0.014, 0.027, 0.085, 0.058, 10),
                 (0.088, 0.06), *torus(0.088, 0.104, 0.058, 0.008, 6), (0.106, 0.056), *ovolo(0.106, 0.056, 0.114, 0.042, 4),
                 *torus(0.114, 0.12, 0.04, 0.003, 3), (0.12, 0.03)],
        relief=bologna_relief, finish=[(1, 'red_gold')],
    ),
    # 넓은 띠를 덩굴 소용돌이로 깊게 조각한 카세타 (롬바르디아, 1600년경)
    'lombard': dict(
        ref=461727, width=0.067, tile=0.1, corner=0.08, columns=10,
        profile=[(0, 0), (0, 0.024), *torus(0.001, 0.009, 0.024, 0.004, 4), (0.01, 0.023), *torus(0.012, 0.05, 0.026, 0.009, 8),
                 (0.051, 0.026), *torus(0.052, 0.062, 0.026, 0.004, 4), (0.063, 0.024), (0.067, 0.021), (0.067, 0.012)],
        relief=lombard_relief, corner_relief=lombard_corner, finish=[(1, 'old_gold')],
    ),
    # 바깥에 잎을 두껍게 붙인 바르비종 액자 (프랑스, 1850~70) // 실제 폭 13.8cm -> 12cm
    'barbizon': dict(
        ref=460408, width=0.12, tile=0.14, corner=0.2, columns=8, bulge=0.006,
        profile=[(0, 0), (0, 0.035), *torus(0.002, 0.03, 0.04, 0.012, 8), (0.031, 0.038), *ovolo(0.031, 0.038, 0.05, 0.022, 6),
                 (0.085, 0.022), (0.086, 0.026), *torus(0.087, 0.095, 0.026, 0.0035, 4), (0.096, 0.025), *ogee(0.097, 0.025, 0.11, 0.018, 5),
                 *torus(0.112, 0.12, 0.017, 0.003, 3), (0.12, 0.01)],
        relief=barbizon_relief, corner_relief=barbizon_corner, finish=[(1, 'gold')],
    ),
    # 모서리·가운데에 큰 카르투슈를 단 루이 14세 양식 액자 (영국, 1720~30)
    'louis14': dict(
        ref=460713, width=0.11, tile=0.15, corner=0.22, center=0.2, columns=4, bulge=0.02,
        profile=[(0, 0), (0, 0.032), *ovolo(0, 0.032, 0.006, 0.04, 3), *torus(0.006, 0.022, 0.04, 0.006, 5), (0.023, 0.039),
                 *ovolo(0.023, 0.039, 0.032, 0.026, 5), (0.075, 0.026), (0.076, 0.03), *torus(0.077, 0.088, 0.03, 0.004, 4), (0.089, 0.028),
                 *ogee(0.09, 0.028, 0.106, 0.02, 5), (0.11, 0.016), (0.11, 0.01)],
        relief=louis14_relief, corner_relief=louis14_corner, center_relief=louis14_center, finish=[(1, 'gold')],
    ),
    # 자단·흑단 무늬목과 거북 등딱지 몰딩의 오지 액자 (남독일 또는 오스트리아, 1700년경)
    'rosewood': dict(
        ref=460814, width=0.056, tile=0.3, corner=0.07, columns=1,
        profile=[(0, 0), (0, 0.022), *torus(0.001, 0.006, 0.022, 0.0025, 3), (0.007, 0.02), *ogee(0.007, 0.02, 0.04, 0.034, 9),
                 (0.042, 0.034), *torus(0.042, 0.049, 0.033, 0.003, 3), (0.05, 0.03), *ovolo(0.05, 0.03, 0.056, 0.022, 3), (0.056, 0.012)],
        relief=rosewood_relief, finish=[(0.007, 'ebony'), (0.0415, 'rosewood'), (0.0495, 'tortoise'), (1, 'ebony')],
    ),
    # 띠에 정으로 점을 찍은 작은 금박 카세타 (시에나, 1450년경)
    'sienese': dict(
        ref=461032, width=0.042, tile=0.07, corner=0.05, columns=1,
        profile=[(0, 0), (0, 0.02), *torus(0.001, 0.007, 0.02, 0.003, 3), (0.008, 0.019), *torus(0.009, 0.014, 0.019, 0.002, 3),
                 (0.015, 0.017), (0.03, 0.017), (0.031, 0.02), *torus(0.032, 0.038, 0.02, 0.003, 3), (0.039, 0.018), (0.042, 0.016), (0.042, 0.009)],
        relief=sienese_relief, finish=[(1, 'gold')],
    ),
    # 빗금 바탕에 C자 소용돌이를 붙인 루이 14세 양식 액자 (플랑드르, 1700~1720)
    'flemish': dict(
        ref=461060, width=0.091, tile=0.12, corner=0.12, columns=6,
        profile=[(0, 0), (0, 0.03), *torus(0.001, 0.014, 0.03, 0.006, 5), (0.015, 0.029), (0.016, 0.022), (0.07, 0.022), (0.071, 0.025),
                 *torus(0.072, 0.082, 0.025, 0.004, 4), (0.083, 0.023), *cove(0.084, 0.023, 0.091, 0.015, 3), (0.091, 0.01)],
        relief=flemish_relief, corner_relief=flemish_corner, finish=[(1, 'red_gold')],
    ),
    # 정으로 찍은 바탕에 덩굴을 새긴 루이 14세 양식 액자 (피렌체, 1772년경)
    'florentine': dict(
        ref=461062, width=0.064, tile=0.08, corner=0.07, columns=6,
        profile=[(0, 0), (0, 0.024), *torus(0.001, 0.012, 0.024, 0.005, 4), (0.013, 0.023), *torus(0.014, 0.046, 0.022, 0.006, 7),
                 (0.047, 0.022), *torus(0.048, 0.055, 0.022, 0.003, 3), (0.056, 0.021), *ogee(0.057, 0.021, 0.064, 0.015, 3), (0.064, 0.01)],
        relief=florentine_relief, corner_relief=florentine_corner, finish=[(1, 'pale_gold')],
    ),
    # 종려잎 띠와 넓은 오목면의 엠파이어 액자 (영국, 1815~20)
    'empire': dict(
        ref=461063, width=0.075, tile=0.12, corner=0.08, columns=4,
        profile=[(0, 0), (0, 0.03), *torus(0.001, 0.016, 0.03, 0.006, 5), (0.017, 0.029), *ovolo(0.017, 0.029, 0.03, 0.016, 6),
                 (0.05, 0.016), (0.051, 0.019), *torus(0.052, 0.062, 0.019, 0.003, 4), (0.063, 0.018), *ogee(0.064, 0.018, 0.075, 0.012, 4),
                 (0.075, 0.008)],
        relief=empire_relief, corner_relief=empire_corner, finish=[(1, 'pale_gold')],
    ),
    # 장식 없이 윤을 낸 흑단 카세타 (밀라노, 1590년경)
    'milan': dict(
        ref=461097, width=0.045, tile=0.3, corner=0.06, columns=1,
        profile=[(0, 0), (0, 0.024), *ovolo(0, 0.024, 0.003, 0.027, 3), (0.005, 0.027), *ogee(0.005, 0.027, 0.016, 0.02, 5), (0.017, 0.018),
                 (0.03, 0.018), (0.031, 0.021), *torus(0.032, 0.037, 0.021, 0.0025, 3), (0.038, 0.019), *ogee(0.038, 0.019, 0.045, 0.014, 3),
                 (0.045, 0.008)],
        relief=plain, finish=[(1, 'ebony')],
    ),
    # 리본을 감은 둥근 몰딩과 구슬의 루이 16세 양식 카세타 (독일, 1800년경)
    'german': dict(
        ref=461103, width=0.041, tile=0.072, corner=0.05, columns=1,
        profile=[(0, 0), (0, 0.022), *torus(0.001, 0.008, 0.022, 0.0035, 4), (0.009, 0.021), (0.01, 0.017), (0.03, 0.017), (0.031, 0.019),
                 *torus(0.031, 0.036, 0.019, 0.0022, 3), (0.037, 0.018), *ogee(0.037, 0.018, 0.041, 0.014, 3), (0.041, 0.008)],
        relief=lambda x, t: biggest(rope(x, t, 0.001, 0.008, 0.012, 0.0012), beads(x, t, 0.0335, 0.0018, 0.004)),
        finish=[(1, 'pale_gold')],
    ),
    # 월계수 잎, 달걀과 화살촉, 구슬을 겹친 신고전주의 액자 (에밀리아로마냐, 19세기 중엽) // 실제 폭 15cm -> 11cm
    'emilia': dict(
        ref=461129, width=0.11, tile=0.144, corner=0.12, columns=4,
        profile=[(0, 0), (0, 0.026), *torus(0.001, 0.014, 0.026, 0.006, 5), (0.015, 0.025), *ovolo(0.015, 0.025, 0.022, 0.018, 4),
                 (0.045, 0.018), (0.046, 0.021), *torus(0.047, 0.065, 0.021, 0.006, 6), (0.066, 0.02), (0.067, 0.017), (0.088, 0.017),
                 (0.089, 0.02), *torus(0.09, 0.097, 0.02, 0.003, 3), (0.098, 0.018), *ogee(0.099, 0.018, 0.11, 0.012, 4), (0.11, 0.008)],
        relief=emilia_relief, finish=[(1, 'gold')],
    ),
    # 큰 볼록 몰딩을 소용돌이 잎으로 덮은 루이 14세 양식 액자 (프랑스, 1860년경) // 실제 폭 11.6cm -> 11cm
    'ovolo': dict(
        ref=461358, width=0.11, tile=0.14, corner=0.18, center=0.18, columns=10, bulge=0.01,
        profile=[(0, 0), (0, 0.02), *ovolo(0, 0.02, 0.045, 0.055, 9), (0.048, 0.054), *ovolo(0.048, 0.054, 0.056, 0.036, 4),
                 (0.058, 0.035), (0.088, 0.035), (0.089, 0.038), *torus(0.09, 0.1, 0.038, 0.004, 4), (0.101, 0.036),
                 *ogee(0.102, 0.036, 0.11, 0.028, 4), (0.11, 0.018)],
        relief=ovolo_relief, corner_relief=ovolo_corner, center_relief=ovolo_center, finish=[(1, 'old_gold')],
    ),
    # 반원 아케이드 테두리, 얕은 덩굴 띠, 높은 꼰 밧줄의 리버스 카세타 (남프랑스, 1630년경)
    'rope': dict(
        ref=461445, width=0.062, tile=0.096, corner=0.07, columns=4,
        profile=[(0, 0), (0, 0.016), *torus(0.001, 0.008, 0.016, 0.003, 3), (0.009, 0.017), (0.038, 0.022), (0.039, 0.024),
                 *torus(0.04, 0.052, 0.024, 0.006, 6), (0.053, 0.026), *torus(0.054, 0.058, 0.026, 0.002, 3), (0.059, 0.022), (0.062, 0.019),
                 (0.062, 0.01)],
        relief=rope_relief, finish=[(1, 'blood_gold')],
    ),
    # 호두나무 오목면 안쪽에 월계수 다발 몰딩을 두른 카세타 (로마, 18세기 말)
    'laurel': dict(
        ref=461641, width=0.055, tile=0.088, corner=0.07, columns=6,
        profile=[(0, 0), (0, 0.026), *ovolo(0, 0.026, 0.003, 0.029, 3), (0.005, 0.029), (0.006, 0.026), *ovolo(0.006, 0.026, 0.018, 0.016, 5),
                 (0.02, 0.016), (0.022, 0.018), *torus(0.023, 0.042, 0.018, 0.008, 7), (0.043, 0.017), (0.044, 0.014), (0.05, 0.014),
                 *ogee(0.05, 0.014, 0.055, 0.011, 3), (0.055, 0.006)],
        relief=laurel_relief, finish=[(0.0215, 'walnut'), (1, 'gold')],
    ),
    # 잔 홈줄과 구슬 줄의 은금박 카세타 (남프랑스, 루이 16세 양식, 19세기 초)
    'provence': dict(
        ref=461456, width=0.04, tile=0.066, corner=0.05, columns=1,
        profile=[(0, 0), (0, 0.02), *torus(0.001, 0.006, 0.02, 0.0025, 3), (0.007, 0.019), (0.008, 0.017), (0.025, 0.017), (0.026, 0.019),
                 *torus(0.026, 0.033, 0.019, 0.003, 4), (0.034, 0.018), *torus(0.035, 0.038, 0.017, 0.0015, 3), (0.039, 0.015), (0.04, 0.014),
                 (0.04, 0.007)],
        relief=provence_relief, finish=[(1, 'silver_gilt')],
    ),
    # 모서리에만 칼로 소용돌이 잎을 그은 은박 리버스 액자 (남이탈리아, 17세기 말~18세기 초)
    'reverse_corner': dict(
        ref=461605, width=0.096, tile=0.3, corner=0.18, columns=1, incised=True,
        profile=[(0, 0), (0, 0.02), *torus(0.001, 0.008, 0.02, 0.003, 3), (0.009, 0.02), *ogee(0.01, 0.02, 0.07, 0.042, 10),
                 (0.072, 0.043), *torus(0.072, 0.086, 0.042, 0.006, 5), (0.087, 0.04), *ovolo(0.087, 0.04, 0.094, 0.03, 3), (0.096, 0.028),
                 (0.096, 0.012)],
        relief=plain, corner_relief=reverse_corner_corner, finish=[(1, 'old_silver')],
    ),
    # 굵은 반원 몰딩 전체를 비스듬히 감아 도는 아칸서스 잎 (베네치아, 16세기 말)
    'twisted': dict(
        ref=461730, width=0.086, tile=0.12, corner=0.1, columns=12,
        profile=[(0, 0), (0, 0.02), *torus(0.0, 0.074, 0.022, 0.03, 12), (0.075, 0.021), *torus(0.076, 0.082, 0.021, 0.0025, 3),
                 (0.083, 0.019), (0.086, 0.017), (0.086, 0.008)],
        relief=twisted_relief, finish=[(1, 'gold')],
    ),
}


# ------------------------------------------------------------
# 단면 -> 줄(row) 목록
# ------------------------------------------------------------

def profile_rows(points):
    """단면 점을 (t, z, 보이는 법선, s) 줄 목록으로 바꾼다. s = 바깥에서부터 잰 단면 길이"""
    clean = [np.array(points[0], float)]
    for p in points[1:]:
        if np.hypot(*(np.array(p) - clean[-1])) > 2e-4:
            clean.append(np.array(p, float))
    normals = []
    for a, b in zip(clean, clean[1:]):
        d = (b - a) / np.hypot(*(b - a))
        normals.append(np.array([-d[1], d[0]]))      # 진행 방향의 왼쪽 = 앞·바깥
    rows, s = [], 0.0
    for i, p in enumerate(clean):
        if i > 0:
            s += np.hypot(*(p - clean[i - 1]))
        before, after = normals[max(i - 1, 0)], normals[min(i, len(normals) - 1)]
        mean = (before + after) / np.hypot(*(before + after))
        if np.arccos(np.clip(before @ after, -1, 1)) > HARD_ANGLE:
            rows += [(p, before, s), (p, after, s)]   # 각진 곳은 줄을 두 번 넣어 음영을 끊는다
        else:
            rows.append((p, mean, s))
    return rows, s


# ------------------------------------------------------------
# 텍스처
# ------------------------------------------------------------

def noise(shape, size, rng):
    """size 픽셀 크기의 부드러운 무늬 (-1~1 근처, 가장자리가 이어진다). size 는 (세로, 가로)"""
    fy = np.fft.fftfreq(shape[0])[:, None] * size[0]
    fx = np.fft.fftfreq(shape[1])[None, :] * size[1]
    out = np.fft.ifft2(np.fft.fft2(rng.standard_normal(shape)) * np.exp(-3 * (fx ** 2 + fy ** 2))).real
    return out / (out.std() + 1e-9) / 2


def blur(field, size):
    """가장자리를 늘린 뒤 흐리게 한다"""
    pad = size * 3
    big = np.pad(field, pad, mode='edge')
    fy = np.fft.fftfreq(big.shape[0])[:, None]
    fx = np.fft.fftfreq(big.shape[1])[None, :]
    out = np.fft.ifft2(np.fft.fft2(big) * np.exp(-2 * (np.pi * size) ** 2 * (fx ** 2 + fy ** 2))).real
    return out[pad:-pad, pad:-pad]


def paint(height, t, finish, rng, accents=()):
    """장식 높이로 색과 (거칠기, 금속성) 을 칠한다: 튀어나온 곳은 밝고 틈은 바탕색이 비친다
    accents = [(0~1 가림 배열, 재료)] -> 무늬 자리에만 다른 재료를 덧칠한다 (무늬만 다른 색으로 칠할 때)"""
    cavity = height - blur(height, 5)
    dark = np.clip(-cavity / 0.0011, 0, 1)
    shine = np.clip(cavity / 0.002, 0, 1)
    wear = 0.05 + 0.05 * noise(height.shape, (5, 7), rng)     # 큰 얼룩은 조각마다 되풀이되어 보인다 -> 잔무늬만

    def coat(name):
        """재료 하나로 칠한 (색, 거칠기, 금속성)"""
        light, deep, metalness, roughness = FINISHES[name]
        if name == 'tortoise':
            blot = step(-0.9, 0.5, noise(height.shape, (26, 60), rng) + 0.5 * noise(height.shape, (8, 14), rng))
            mix = 0.4 + 0.6 * blot
        elif name == 'maple':
            grain = noise(height.shape, (5, 90), rng) * 0.22
            eyes = np.clip(noise(height.shape, (7, 9), rng) - 0.75, 0, 1) * 0.9    # 새눈무늬
            mix = np.clip(0.3 + grain + eyes, 0, 1)
        elif name == 'rosewood':
            grain = noise(height.shape, (4, 120), rng) * 0.35 + noise(height.shape, (2, 30), rng) * 0.15
            mix = np.clip(0.35 + grain + dark * 0.5, 0, 1)
        elif metalness == 0:
            mix = np.clip(dark * 0.7 + 0.18 + 0.2 * noise(height.shape, (3, 80), rng), 0, 1)
        else:
            mix = np.clip(dark * 0.85 + wear, 0, 1)
        painted = light * (1 - mix[..., None]) + deep * mix[..., None]
        painted = painted * (1 + 0.18 * shine[..., None])
        rough = np.clip(roughness + 0.3 * dark, 0, 1)
        metal = metalness * (1 - 0.6 * mix) if metalness else mix * 0
        return painted, rough, metal

    color = np.zeros(height.shape + (3,))
    rough = np.zeros(height.shape)
    metal = np.zeros(height.shape)
    start = -1.0
    for end, name in finish:
        mask = (t >= start) & (t < end)
        c, r, m = coat(name)
        color[mask], rough[mask], metal[mask] = c[mask], r[mask], m[mask]
        start = end
    for amount, name in accents:
        c, r, m = coat(name)
        a = np.clip(amount, 0, 1)
        color = color * (1 - a[..., None]) + c * a[..., None]
        rough = rough * (1 - a) + r * a
        metal = metal * (1 - a) + m * a
    return np.clip(color, 0, 1), rough, metal


def make_image(name, pixels, is_color):
    """(세로, 가로, 3) 배열을 블렌더 이미지로 만든다. 블렌더는 아래 줄부터 읽으므로 뒤집는다"""
    h, w = pixels.shape[:2]
    image = bpy.data.images.new(name, w, h, alpha=False)
    image.colorspace_settings.name = 'sRGB' if is_color else 'Non-Color'
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[..., :3] = pixels[::-1]
    image.pixels.foreach_set(rgba.ravel())
    image.update()
    image.pack()
    return image


def make_material(name, color, normal, orm):
    """텍스처 3장을 붙인 재질을 만든다 -> glb 안에 함께 들어간다"""
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    bsdf = next(node for node in nodes if node.type == 'BSDF_PRINCIPLED')

    def texture(suffix, pixels, is_color):
        node = nodes.new('ShaderNodeTexImage')
        node.image = make_image(f'{name}_{suffix}', pixels, is_color)
        node.extension = 'EXTEND'
        return node

    links.new(texture('color', color, True).outputs['Color'], bsdf.inputs['Base Color'])
    normal_map = nodes.new('ShaderNodeNormalMap')
    links.new(texture('normal', normal, False).outputs['Color'], normal_map.inputs['Color'])
    links.new(normal_map.outputs['Normal'], bsdf.inputs['Normal'])
    split = nodes.new('ShaderNodeSeparateColor')      # glTF 약속: 초록 = 거칠기, 파랑 = 금속성
    links.new(texture('orm', orm, False).outputs['Color'], split.inputs['Color'])
    links.new(split.outputs['Green'], bsdf.inputs['Roughness'])
    links.new(split.outputs['Blue'], bsdf.inputs['Metallic'])
    return material


# ------------------------------------------------------------
# 조각 만들기
# ------------------------------------------------------------

def make_part(name, positions, normals, uvs, faces, material):
    """점·법선·UV 를 직접 넣어 조각 하나를 만든다. (x, t, z) -> 블렌더 (x, -z, -t) -> glb (x, -t, z)"""
    def turn(v):
        return np.stack([v[:, 0], -v[:, 2], -v[:, 1]], axis=1)

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(turn(positions).tolist(), [], faces)
    layer = mesh.uv_layers.new(name='uv')
    loops = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get('vertex_index', loops)
    layer.data.foreach_set('uv', uvs[loops].astype(np.float32).ravel())
    mesh.polygons.foreach_set('use_smooth', [True] * len(mesh.polygons))
    mesh.normals_split_custom_set_from_vertices(turn(normals).tolist())
    mesh.materials.append(material)
    part = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(part)
    return part


def build_frame(name, spec):
    """액자 한 종류를 만들어 glb 로 저장한다"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rng = np.random.default_rng(spec['ref'])          # 다시 만들어도 같은 무늬
    rows, total = profile_rows(spec['profile'])
    width, tile, corner = spec['width'], spec['tile'], spec['corner']
    center = spec.get('center', 0)
    bulge = spec.get('bulge', 0)
    relief = spec['relief']
    corner_relief = spec.get('corner_relief', plain)
    center_relief = spec.get('center_relief', plain)

    # 1. 조각별 장식 높이. 모서리의 되풀이 장식은 tile 과 이어지게 x = corner 에서 무늬가 시작한다
    #    가운데 장식은 되풀이 무늬 위에 얹되 양 끝이 무늬 시작점이 되게 한다
    #    칼로 그은 장식(incised)은 높이가 음수라 겹칠 때 높은 쪽 대신 더한다
    join = (lambda a, b: a + b) if spec.get('incised') else biggest

    def spread(repeat_fn, corner_fn, center_fn):
        """되풀이 무늬 + 모서리·가운데 장식 -> 조각마다 (x, t) 함수"""
        out = {'tile': repeat_fn, 'corner': lambda x, t: join(repeat_fn(x - corner, t), corner_fn(x, t))}
        if center:
            out['center'] = lambda x, t: join(repeat_fn(x * round(center / tile) * tile / center if center > tile else x * tile / center, t),
                                              center_fn(x - center / 2, t))
        return out

    lengths = {'tile': tile, 'corner': corner, 'center': center}
    shapes = spread(relief, corner_relief, center_relief)
    pieces = {part: (lengths[part], function) for part, function in shapes.items()}
    # 덧칠: [(조각마다 함수, 재료)]
    accents = [(spread(a['tile'], a.get('corner', plain), a.get('center', plain)), a['finish']) for a in spec.get('accents', [])]

    # 2. 텍스처: 조각들을 가로로 나란히 놓은 한 장
    s = (np.arange(TEX_HEIGHT) + 0.5) / TEX_HEIGHT * total
    row_s = np.array([row[2] for row in rows])
    row_t = np.array([row[0][0] for row in rows])
    t_of_s = np.interp(s, row_s, row_t)
    columns_px, spans, cursor = [], {}, 0
    for part, (length, function) in pieces.items():
        px = max(int(round(length / PIXEL)), 32)
        x = (np.arange(-PAD, px + PAD) + 0.5) / px * length
        gx, gt = np.meshgrid(x, t_of_s)
        height = function(gx, gt)
        dx = np.gradient(height, x, axis=1)
        ds = np.gradient(height, s, axis=0)
        columns_px.append((height, gt, dx, ds, [(fns[part](gx, gt), finish) for fns, finish in accents]))
        spans[part] = (cursor + PAD, px)
        cursor += px + 2 * PAD
    colors, normals_px, orms = [], [], []
    for height, gt, dx, ds, coats in columns_px:
        color, rough, metal = paint(height, gt, spec['finish'], rng, coats)
        n = np.stack([-dx, ds, np.ones_like(dx)], axis=-1)       # v 는 바깥쪽이 위라 s 방향과 반대
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        colors.append(color)
        normals_px.append(n * 0.5 + 0.5)
        orms.append(np.stack([np.ones_like(rough), rough, metal], axis=-1))
    material = make_material(name, np.hstack(colors), np.hstack(normals_px), np.hstack(orms))

    # 3. 모델: 조각마다 (단면 줄 x 칸) 격자
    def swell(part, x):
        """외곽선이 바깥으로 부푸는 정도"""
        if part == 'corner':
            return bulge * (1 - step(0.25 * corner, corner, x))
        if part == 'center':
            return bulge * np.sin(np.pi * np.clip(x / center, 0, 1)) ** 2
        return np.zeros_like(x)

    grid = {'tile': spec['columns'], 'corner': 20 if spec.get('corner_relief') or spec['columns'] > 1 else 1, 'center': 20}
    triangles = {}
    for part, (length, function) in pieces.items():
        cols = grid[part]
        u = np.linspace(0, 1, cols + 1)
        start_px, px = spans[part]
        pos, nor, uv = [], [], []
        for p, seen, sv in rows:
            t, z = p
            x = t + (length - t) * u if part == 'corner' else length * u     # 모서리는 45도 이음선에서 시작한다
            tt = np.full_like(x, t)
            if cols > 1:
                # 주변 평균 높이로 완만하게 민다 -> 잔굴곡은 노멀맵이 맡는다. 칸보다 작은 무늬를 점으로 잡으면 울퉁불퉁해진다
                near = [function(x + a * length / cols, tt + b) for a in (-0.4, 0, 0.4) for b in (-0.004, 0, 0.004)]
                h = np.mean(near, axis=0)
            else:
                h = np.zeros_like(x)                             # 칸이 하나면 노멀맵으로만 낸다 -> 이음선이 어긋나지 않게
            t_moved = t - swell(part, x) * (1 - t / width)
            z_moved = z + (h if z > 0.02 else 0)                 # 앞으로만 민다 -> 옆으로 밀면 면이 접힌다
            x_moved = t_moved + (length - t_moved) * u if part == 'corner' else x
            pos.append(np.stack([x_moved, t_moved, np.broadcast_to(z_moved, x.shape)], axis=1))
            nor.append(np.tile([0, seen[0], seen[1]], (cols + 1, 1)))
            uv.append(np.stack([(start_px + x / length * px) / cursor, np.full_like(x, 1 - sv / total)], axis=1))
        pos, nor, uv = np.concatenate(pos), np.concatenate(nor), np.concatenate(uv)
        faces = []
        n_cols = cols + 1
        for i in range(len(rows) - 1):
            if rows[i + 1][2] - rows[i][2] < 1e-9:
                continue                                         # 각진 곳에 겹친 줄 사이
            for j in range(cols):
                a, b = i * n_cols + j, (i + 1) * n_cols + j
                faces += [(a, b, b + 1), (a, b + 1, a + 1)]
        if part == 'corner':
            # 왼쪽 변 쪽 절반: 대각선으로 뒤집어 붙인다
            count = len(pos)
            pos = np.concatenate([pos, pos[:, [1, 0, 2]]])
            nor = np.concatenate([nor, nor[:, [1, 0, 2]]])
            uv = np.concatenate([uv, uv])
            faces += [(a + count, c + count, b + count) for a, b, c in faces]
        built = make_part(part, pos, nor, uv, faces, material)
        built['length'] = float(length)
        built['width'] = float(width)
        triangles[part] = len(faces)

    # 4. 저장: 조각 길이·폭은 extras 로 함께 넣어 웹이 읽는다
    path = OUT_DIR / f'{name}.glb'
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', export_yup=True, export_extras=True,
                              export_image_format='JPEG', export_image_quality=85)
    print(f'[저장] {name}: 텍스처 {cursor}x{TEX_HEIGHT}, 삼각형 {triangles}, {path.stat().st_size / 1024:.0f} KB')


# ------------------------------------------------------------
# 만들기
# ------------------------------------------------------------

OUT_DIR.mkdir(parents=True, exist_ok=True)
chosen = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
for frame_name in chosen or FRAMES:
    build_frame(frame_name, FRAMES[frame_name])
