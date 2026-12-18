"""curve.py : 고른 작품을 감정 곡선(공감 2점 -> 전환 2점 -> 평온 1점) 순서로 세운다 (계획서 4-6, WBS 2.6)

지키는 규칙 (test_curve.py 로 확인)
    - 뒤로 갈수록 정서가 어두워지지 않는다
    - 공감은 '쓸쓸함'(밝기 2)까지, 평온은 밝기 4 이상·긴장도 2 이하
    - 같은 작가는 1점까지, 전환 작품은 바로 앞 작품과 기법이 다르다 (없으면 같은 기법도 쓴다)

사용 예시:
    from exhibitions.curve import arrange_curve
    arrange_curve(selected, candidates, scene_vector, calm_vector, arousal=4)   # [('empathy', 작품), ..., ('calm', 작품)]
"""

import random

from artworks.search import search_artworks
from .models import ExhibitionItem

# ------------------------------------------------------------
# 설정
# ------------------------------------------------------------

Role = ExhibitionItem.Role

EMPATHY_COUNT = 2
TRANSITION_COUNT = 2
EMPATHY_MIN_VALENCE = 2   # 1(비탄·공포)은 공감 자리에 걸지 않는다
COMFORT = 4               # 평온의 밝기. 4(편안함)와 5(기쁨)는 같은 높이로 본다 -> 기쁜 마음도 평온으로 끝낼 수 있다
CALM_AROUSAL = 2          # 평온의 긴장도 상한
NEAR = 30                 # 전환 작품은 가까운 순서로 이만큼 안에서 기법이 다른 것을 먼저 찾는다
CALM_POOL = 30            # 평온 기준 장면과 가까운 작품을 이만큼 추린 뒤, 그 안에서 이 사람의 장면과 가까운 것을 고른다
VARIETY = 5               # 전환·평온은 어울리는 순서로 이만큼 중에서 무작위로 고른다 -> 1등만 쓰면 몇 작품이 모든 전시에 되풀이된다 (12/17 확인)
# 평온의 기준 장면 (계획서 4-6 '고요한 풍경, 부드러운 빛')
CALM_SCENE = 'A quiet, open landscape in soft light. Still water or gentle hills under a pale sky, with a calm, restful and unhurried mood.'


def level(artwork):
    """감정 곡선에서의 높이를 돌려준다 (밝기 1~5 -> 1~4)"""
    return min(artwork.valence, COMFORT)


def allowed_artworks(artworks, picked):
    """아직 걸지 않은 작품 중 작가도 겹치지 않는 것만 순서대로 돌려준다"""
    used_artworks = {artwork.pk for artwork in picked}
    used_artists = {artwork.artist_id for artwork in picked if artwork.artist_id}   # 작가 미상끼리는 같은 작가로 보지 않는다
    allowed = [a for a in artworks if a.pk not in used_artworks and a.artist_id not in used_artists]
    if not allowed:
        raise RuntimeError('감정 곡선을 채울 작품이 모자랍니다.')
    return allowed


def arrange_curve(selected, candidates, scene_vector, calm_vector, arousal):
    """재선택한 작품·후보·장면 벡터·평온 기준 벡터·마음의 긴장도를 받아 (역할, 작품) 5개를 걸리는 순서로 돌려준다"""
    # 1. 공감: LLM 이 고른 순서대로 2점. 모자라면 후보에서 채운다. 어두운 작품을 먼저 건다
    empathy = []
    suitable = [a for a in [*selected, *candidates] if a.valence >= EMPATHY_MIN_VALENCE]
    for _ in range(EMPATHY_COUNT):
        empathy.append(allowed_artworks(suitable, empathy)[0])
    picked = sorted(empathy, key=level)

    # 2. 전환: 같은 장면에서 한 단계 밝고, 긴장도는 차분함 쪽으로 절반 옮긴 작품. 바로 앞 작품과 기법이 다른 것을 먼저
    for _ in range(TRANSITION_COUNT):
        floor = level(picked[-1])
        ranked = search_artworks(
            scene_vector,
            valence=min(floor + 1, COMFORT),
            arousal=(arousal + CALM_AROUSAL) / 2,
            min_valence=floor,
            count=None,
        )
        allowed = allowed_artworks(ranked, picked)
        other_technique = [a for a in allowed[:NEAR] if a.technique != picked[-1].technique]
        picked.append(random.choice((other_technique or allowed)[:VARIETY]))

    # 3. 평온: 고요한 풍경을 추린 뒤 이 사람의 장면과 가까운 작품
    calm = {'valence': COMFORT, 'arousal': CALM_AROUSAL, 'min_valence': COMFORT, 'max_arousal': CALM_AROUSAL}
    pool = {a.pk for a in allowed_artworks(search_artworks(calm_vector, count=CALM_POOL, **calm), picked)}
    ranked = [a for a in search_artworks(scene_vector, count=None, **calm) if a.pk in pool]
    picked.append(random.choice(ranked[:VARIETY]))

    roles = [Role.EMPATHY] * EMPATHY_COUNT + [Role.TRANSITION] * TRANSITION_COUNT + [Role.CALM]
    return list(zip(roles, picked))
