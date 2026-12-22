"""themes.py : 대표작(Met 하이라이트)만으로 부족한 마음을 채울 작품을 고르는 기준

마음마다 Met 주제 태그가 정확히 붙은 작품을 중요도 순위대로 받는다.
    1순위 미술사 연표 수록 -> 2순위 전시 중 -> 3순위 대표작 작가의 다른 작품 -> 4순위 그 밖의 작품
    1·2순위는 모두, 3·4순위는 목표 수(QUOTA)가 안 찬 마음에만 찰 때까지 받는다.
수집 명령(collect_themes)이 쓴다. API 를 부르지 않는 순수한 규칙이라 test_themes.py 로 확인한다.

사용 예시:
    from artworks.themes import select_works
    select_works(rows, highlights)   # {objectID: 요약} -> 받을 objectID 목록 (순위 순서)
"""

import re
from collections import Counter

# ------------------------------------------------------------
# 설정
# ------------------------------------------------------------

# 부족한 마음 -> Met 주제 태그 (12/22 검색 결과가 있는 낱말만. Sunrise·Sunset·Kissing 은 0건)
THEMES = {
    '겨울': ['Winter', 'Snow'],
    '새로운 시작': ['Spring', 'Dawn', 'Morning'],
    '설렘': ['Couples', 'Lovers', 'Dancing'],
    '화·격한 마음': ['Storms', 'Waves', 'Fire', 'Anger', 'Volcanoes'],
    '쓸쓸함': ['Night', 'Rain', 'Evening', 'Moon'],
}
QUOTA = 40        # 마음마다 채울 목표 수
PER_ARTIST = 2    # 작가 한 명에게 받을 최대 수 (작가 미상은 서로 다른 작가이므로 세지 않는다)

TIMELINE, ON_VIEW, HIGHLIGHT_ARTIST, OTHER = 1, 2, 3, 4   # 중요도 순위

# 기준은 통과했지만 그림을 눈으로 보고 뺀 작품 (12/22, objectID: 이유) -> 다시 수집해도 들어오지 않는다. 뺀 자리는 채우지 않는다
EXCLUDED = {
    10035: '유화인데 흑백 사진만 있음',
    11012: '유화인데 흑백 사진만 있음',
    12832: '유화인데 흑백 사진만 있음',
    12831: '실물 액자까지 찍혀 전시실 액자와 겹침',
    36709: '촬영용 색상표가 함께 찍힘',
    436203: '천장에 설치된 모습을 찍은 사진',
    365611: '벽난로 장식 도안',
    365616: '벽난로 장식 도안',
    410230: '장신구 도안',
    715039: '담배 회사 카드 (작품 종류에 card 가 없어 is_trade_card 를 빠져나감)',
}


def themes_of(tags):
    """주제 태그 목록을 받아 해당하는 마음 목록을 돌려준다 (['Snow', 'Dancing'] -> ['겨울', '설렘'])"""
    return [theme for theme, words in THEMES.items() if set(words) & set(tags)]


def same_work_key(title, artist):
    """같은 그림의 다른 판본을 알아볼 열쇠를 돌려준다. 제목은 첫 괄호·쉼표·쌍점 앞까지만, 기호 없이 비교한다"""
    # 'Under the Wave off Kanagawa (Kanagawa oki nami ura), also known as...' -> 'under the wave off kanagawa'
    head = re.split(r'[(,;:]', title.lower())[0]
    return re.sub(r'[\W_]+', ' ', head).strip() or title.lower(), artist


def rank_of(row, highlight_artists):
    """작품 요약의 중요도 순위(1~4)를 돌려준다"""
    if row['timeline']:
        return TIMELINE
    if row['on_view']:
        return ON_VIEW
    return HIGHLIGHT_ARTIST if row['artist'] in highlight_artists else OTHER


def select_works(rows, highlights):
    """후보 {objectID: {title, artist, tags, timeline, on_view}} 와 대표작 [(제목, 작가)] 를 받아 받을 objectID 목록을 돌려준다"""
    highlight_artists = {artist for _, artist in highlights if artist}
    seen = {same_work_key(title, artist) for title, artist in highlights if artist}
    ranks = {object_id: rank_of(row, highlight_artists) for object_id, row in rows.items() if themes_of(row['tags'])}
    order = sorted(ranks, key=lambda object_id: (ranks[object_id], object_id))   # 같은 순위에서는 작품 번호가 작은 것부터
    picked, per_artist, filled = [], Counter(), Counter()

    def take(object_id):
        """중복·작가 제한에 걸리지 않으면 고른다"""
        row = rows[object_id]
        if row['artist']:
            key = same_work_key(row['title'], row['artist'])
            if key in seen or per_artist[row['artist']] >= PER_ARTIST:
                return
            seen.add(key)
            per_artist[row['artist']] += 1
        picked.append(object_id)
        filled.update(themes_of(row['tags']))

    # 1. 연표 수록·전시 중인 작품은 목표 수를 넘어도 모두
    for object_id in order:
        if ranks[object_id] <= ON_VIEW:
            take(object_id)

    # 2. 나머지는 목표 수가 안 찬 마음에만, 순위가 높은 것부터
    for rank in (HIGHLIGHT_ARTIST, OTHER):
        for theme in THEMES:
            for object_id in order:
                if filled[theme] >= QUOTA:
                    break
                if ranks[object_id] == rank and theme in themes_of(rows[object_id]['tags']) and object_id not in picked:
                    take(object_id)
    # 3. 고른 뒤에 뺀다 -> 먼저 빼면 다른 작품이 그 자리를 채워, 눈으로 확인하지 않은 작품이 들어온다
    return [object_id for object_id in picked if object_id not in EXCLUDED]
