"""techniques.py : 작품 기법 묶음 정의와 분류 — Met 작품 상세의 medium(기법·재료) 문구로 묶음을 정한다

묶음: 서양 회화(유화·템페라), 수채·소묘, 판화류, 동양 회화·목판화, 사진.
동양은 지역 기준 (아시아·이슬람 부서의 회화·서예·필사본 낱장·목판화).
수집 명령(collect_met)이 쓰고, 전시의 전환 작품·시각적 다양성 판단에도 쓴다.

사용 예시:
    from artworks.techniques import GROUP_NAMES, classify_technique
    classify_technique(obj)   # 'oil', 'watercolor_drawing', ... 또는 None
"""

import re

# ------------------------------------------------------------
# 기법 묶음 (classify_technique 의 판단 순서와 같다. 한 작품은 먼저 맞는 묶음 하나에만 들어간다)
# ------------------------------------------------------------
TECHNIQUE_GROUPS = [
    {'key': 'photo', 'name': '사진'},
    {'key': 'east_asian', 'name': '동양 회화·목판화'},
    {'key': 'print', 'name': '판화류'},
    {'key': 'oil', 'name': '서양 회화(유화·템페라)'},
    {'key': 'watercolor_drawing', 'name': '수채·소묘'},
]
GROUP_NAMES = {g['key']: g['name'] for g in TECHNIQUE_GROUPS}

# 액자에 걸 수 있는 평면 작품만 (도자기·조각·공예·제본된 책·벽화 제외)
ALLOWED_CLASSIFICATIONS = {'Paintings', 'Paintings-Panels', 'Drawings', 'Prints', 'Photographs'}
# 필사본은 낱장만 (제본된 책 전체는 벽에 걸 수 없다)
MANUSCRIPT_CLASSIFICATIONS = {'Codices', 'Manuscripts and Illuminations'}
EAST_DEPARTMENTS = {'Asian Art', 'Islamic Art'}   # 동양 묶음은 지역 기준 (12/11 결정)

PHOTO = re.compile(r'albumen|gelatin silver|salted paper|platinum print|carbon print|cyanotype|daguerreotype')
WOODBLOCK = re.compile(r'woodblock print|woodcut|wood engraving')
PRINT = re.compile(r'etching|engraving|aquatint|drypoint|mezzotint|lithograph|woodblock print|woodcut')
OIL_TEMPERA = re.compile(r'\boil\b|tempera')
WATERCOLOR_DRAWING = re.compile(r'watercolor|gouache|chalk|graphite|charcoal|pen and|\bink\b|crayon|pastel')
LEAF = re.compile(r'folio|leaf|page|cutting|miniature')   # 필사본 낱장을 가리키는 작품 종류
BOOK = re.compile(r'binding|\bbook\b|accordion')       # 제본된 책
FRESCO = re.compile(r'fresco')


def is_wall_flat(obj):
    """벽에 걸어 전시할 수 있는 평면 작품인지 확인한다 (분류·작품 종류·재료로 판단)"""
    medium = (obj.get('medium') or '').lower()
    classification = obj.get('classification') or ''
    object_name = (obj.get('objectName') or '').lower()
    if not medium or FRESCO.search(medium) or 'Fresco' in classification or 'wall painting' in object_name:
        return False   # 벽화는 벽·방째 옮겨 온 것이라 제외
    if object_name == 'album':
        return False   # 낱장이 아닌 화첩 전체 (album leaf 는 받는다)
    if BOOK.search(medium) or BOOK.search(object_name) or ('manuscript' in object_name and not LEAF.search(object_name)):
        return False   # 제본된 책 전체
    if classification in ALLOWED_CLASSIFICATIONS:
        return True
    if classification in MANUSCRIPT_CLASSIFICATIONS:
        return bool(LEAF.search(object_name))
    if obj.get('department') == 'Asian Art' and classification == 'Calligraphy':
        return True   # 족자·두루마리 서예
    if not classification and 'painting' in object_name:
        return True   # American Wing 은 분류 칸이 비어 있다 (작품 종류 Painting 으로 판단)
    return False


def classify_technique(obj):
    """Met 작품 상세(dict)를 받아 기법 묶음 key 를 돌려준다. 벽에 걸 평면 작품이 아니거나 맞는 묶음이 없으면 None"""
    if not is_wall_flat(obj):
        return None
    medium = (obj.get('medium') or '').lower()
    classification = obj.get('classification') or ''
    if classification == 'Photographs' or PHOTO.search(medium):
        return 'photo'
    # 지역 기준: 아시아·이슬람 부서의 회화·서예·필사본 낱장·목판화
    if obj.get('department') in EAST_DEPARTMENTS and (
        WOODBLOCK.search(medium) or classification in ({'Paintings', 'Calligraphy'} | MANUSCRIPT_CLASSIFICATIONS)
    ):
        return 'east_asian'
    if classification == 'Prints' or PRINT.search(medium):
        return 'print'
    if OIL_TEMPERA.search(medium) or classification in ({'Paintings-Panels'} | MANUSCRIPT_CLASSIFICATIONS):
        return 'oil'   # 서양 회화 (유화·템페라·필사본 채색 낱장)
    if classification == 'Drawings' or WATERCOLOR_DRAWING.search(medium):
        return 'watercolor_drawing'
    return None


UNKNOWN_ARTIST = re.compile(r'^(unknown|anonymous|unidentified)\b', re.IGNORECASE)


def artist_name(obj):
    """작품 상세에서 작가 이름을 꺼낸다. 'Unknown', 'Anonymous' 같은 작가 미상은 빈 문자열로 돌려준다"""
    name = (obj.get('artistDisplayName') or '').strip()
    # 작가 미상을 한 작가로 묶으면 서로 다른 작가의 작품이 같은 작가로 보인다
    return '' if UNKNOWN_ARTIST.match(name) else name


def is_trade_card(obj):
    """19세기 담배 회사 트레이딩 카드 등 미술 작품이 아닌 카드류인지 확인한다"""
    return 'card' in (obj.get('objectName') or '').lower()

