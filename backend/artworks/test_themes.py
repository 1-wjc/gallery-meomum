"""test_themes.py : 부족한 마음을 채울 작품을 고르는 규칙 확인 (API·DB 를 쓰지 않는다)"""

from artworks.themes import EXCLUDED, PER_ARTIST, QUOTA, same_work_key, select_works


def row(title='A', artist='', tags=('Snow',), timeline=False, on_view=False):
    """후보 요약 1개를 만든다"""
    return {'title': title, 'artist': artist, 'tags': list(tags), 'timeline': timeline, 'on_view': on_view}


def test_important_works_are_taken_beyond_quota():
    """연표 수록·전시 중인 작품은 목표 수를 넘어도 모두 받고, 그 뒤 순위는 받지 않는다"""
    rows = {i: row(timeline=i % 2 == 0, on_view=i % 2 == 1) for i in range(QUOTA + 5)}
    rows[900] = row()
    assert sorted(select_works(rows, [])) == list(range(QUOTA + 5))


def test_lower_ranks_only_fill_up_to_quota():
    """그 밖의 작품은 목표 수까지만, 대표작 작가의 작품을 먼저 받는다"""
    rows = {i: row() for i in range(QUOTA + 20)}
    rows[900] = row(title='B', artist='Monet')
    picked = select_works(rows, [('Water Lilies', 'Monet')])
    assert len(picked) == QUOTA
    assert picked[0] == 900


def test_per_artist_limit_and_unknown_artists():
    """작가 한 명은 최대 수까지만, 작가 미상은 세지 않는다"""
    rows = {i: row(title=f'T{i}', artist='Homer', timeline=True) for i in range(5)}
    rows |= {i: row(timeline=True) for i in range(10, 15)}
    picked = select_works(rows, [])
    assert len([i for i in picked if i < 10]) == PER_ARTIST
    assert len([i for i in picked if i >= 10]) == 5


def test_other_impressions_are_skipped():
    """대표작과 같은 그림의 다른 판본은 제목 표기가 달라도 받지 않는다"""
    rows = {1: row(title='Under the Wave off Kanagawa (Kanagawa oki nami ura), also known as The Great Wave', artist='Hokusai', timeline=True)}
    assert select_works(rows, [('Under the Wave off Kanagawa (Kanagawa oki nami ura), or The Great Wave', 'Hokusai')]) == []
    assert same_work_key('Night', 'A') != same_work_key('Night', 'B')


def test_tag_must_match_exactly():
    """주제 태그가 정확히 붙지 않은 작품은 받지 않는다"""
    assert select_works({1: row(tags=['Snowmen'], timeline=True)}, []) == []


def test_excluded_works_leave_their_place_empty():
    """눈으로 보고 뺀 작품은 고르지 않고, 다른 작품으로 채우지도 않는다"""
    excluded = min(EXCLUDED)
    rows = {i: row() for i in [excluded, *range(10 ** 7, 10 ** 7 + QUOTA + 5)]}
    picked = select_works(rows, [])
    assert excluded not in picked
    assert len(picked) == QUOTA - 1
