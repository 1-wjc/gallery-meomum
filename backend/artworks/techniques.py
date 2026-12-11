"""techniques.py : 작품 기법 묶음 정의와 분류 — Met 작품 상세의 medium(기법·재료) 문구로 묶음을 정한다

수집 비율(12/11 결정): 유화 35%, 수채·소묘 20%, 판화류 20%, 동양 수묵·목판화 15%, 사진 10%.
수집 명령(collect_met)이 쓴다.

사용 예시:
    from artworks.techniques import TECHNIQUE_GROUPS, classify_technique
    classify_technique(obj)   # 'oil', 'watercolor_drawing', ... 또는 None
"""

import re

# ------------------------------------------------------------
# 기법 묶음 (순서 = 판단 우선순위. 한 작품은 먼저 맞는 묶음 하나에만 들어간다)
# ------------------------------------------------------------
# ratio: 전체 수집량 중 비율 / queries: 후보를 모을 v1.1 검색어와 부서 id
# 검색은 대략적이므로 최종 판단은 classify_technique 로 한다
TECHNIQUE_GROUPS = [
    {
        'key': 'photo', 'name': '사진', 'ratio': 0.10,
        'queries': [('albumen', 19), ('gelatin silver', 19), ('salted paper', 19)],
    },
    {
        'key': 'east_asian', 'name': '동양 수묵·목판화', 'ratio': 0.15,
        'queries': [('woodblock print', 6), ('ink and color on silk', 6), ('ink on paper', 6)],
    },
    {
        'key': 'print', 'name': '판화류', 'ratio': 0.20,
        'queries': [('etching', 9), ('engraving', 9), ('lithograph', 9), ('woodcut', 9)],
    },
    {
        'key': 'oil', 'name': '유화', 'ratio': 0.35,
        'queries': [('oil on', 11), ('oil on', 15)],
    },
    {
        'key': 'watercolor_drawing', 'name': '수채·소묘', 'ratio': 0.20,
        'queries': [('watercolor', 9), ('chalk', 9), ('graphite', 9), ('pen and ink', 15), ('watercolor', 15)],
    },
]
GROUP_NAMES = {g['key']: g['name'] for g in TECHNIQUE_GROUPS}

# 액자에 걸 수 있는 평면 작품만 (도자기·조각·공예·책·화첩 제외)
ALLOWED_CLASSIFICATIONS = {'Paintings', 'Drawings', 'Prints', 'Photographs'}

PHOTO = re.compile(r'albumen|gelatin silver|salted paper|platinum print|carbon print|cyanotype|daguerreotype')
WOODBLOCK = re.compile(r'woodblock print|woodcut|wood engraving')
PRINT = re.compile(r'etching|engraving|aquatint|drypoint|mezzotint|lithograph|woodblock print|woodcut')
INK = re.compile(r'\bink\b')
OIL = re.compile(r'\boil\b')
WATERCOLOR_DRAWING = re.compile(r'watercolor|gouache|chalk|graphite|charcoal|pen and|\bink\b|crayon|pastel')


def classify_technique(obj):
    """Met 작품 상세(dict)를 받아 기법 묶음 key 를 돌려준다. 어디에도 맞지 않으면 None"""
    medium = (obj.get('medium') or '').lower()
    classification = obj.get('classification') or ''
    if classification not in ALLOWED_CLASSIFICATIONS or not medium:
        return None
    if classification == 'Photographs' or PHOTO.search(medium):
        return 'photo'
    # 아시아 부서의 족자·두루마리(먹) 와 목판화 (우키요에 등)
    if obj.get('department') == 'Asian Art' and (WOODBLOCK.search(medium) or (classification == 'Paintings' and INK.search(medium))):
        return 'east_asian'
    if classification == 'Prints' or PRINT.search(medium):
        return 'print'
    if OIL.search(medium):
        return 'oil'
    if classification == 'Drawings' or WATERCOLOR_DRAWING.search(medium):
        return 'watercolor_drawing'
    return None


UNKNOWN_ARTIST = re.compile(r'^(unknown|anonymous|unidentified)\b', re.IGNORECASE)


def artist_name(obj):
    """작품 상세에서 작가 이름을 꺼낸다. 'Unknown', 'Anonymous' 같은 작가 미상은 빈 문자열로 돌려준다"""
    name = (obj.get('artistDisplayName') or '').strip()
    # 작가 미상을 한 작가로 묶으면 작가당 최대 수·같은 작가 1점 규칙에 잘못 걸린다
    return '' if UNKNOWN_ARTIST.match(name) else name


def is_trade_card(obj):
    """19세기 담배 회사 트레이딩 카드 등 미술 작품이 아닌 카드류인지 확인한다"""
    return 'card' in (obj.get('objectName') or '').lower()


def group_targets(total):
    """전체 수량을 받아 묶음별 목표 수량 dict 를 돌려준다 (합계가 total 이 되게 반올림 오차를 맞춘다)"""
    targets = {g['key']: int(total * g['ratio']) for g in TECHNIQUE_GROUPS}
    # 소수점 아래가 큰 묶음부터 1점씩 더해 합계를 맞춘다 -> 300 -> 105/60/60/45/30
    remainders = sorted(TECHNIQUE_GROUPS, key=lambda g: total * g['ratio'] - int(total * g['ratio']), reverse=True)
    for g in remainders[:total - sum(targets.values())]:
        targets[g['key']] += 1
    return targets
