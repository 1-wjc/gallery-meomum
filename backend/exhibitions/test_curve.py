"""test_curve.py : 감정 곡선 정렬 규칙 테스트 (계획서 4-6, 제안서 3-2)

    pytest exhibitions/test_curve.py
"""

import os
import random
from unittest.mock import patch

import pytest
from django.core.management import call_command

from artworks.models import Artist, Artwork, ArtworkEmbedding
from artworks.search import load_index, search_artworks
from .curve import CALM_AROUSAL, COMFORT, EMPATHY_MIN_VALENCE, arrange_curve, level

ROLES = ['empathy', 'empathy', 'transition', 'transition', 'calm', 'calm']
SIZE = 8   # 테스트용 벡터 길이

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def test_model():
    """테스트용 임베딩 모델 이름을 쓰고, 메모리에 남은 검색 벡터를 비운다"""
    load_index.cache_clear()
    with patch.dict(os.environ, {'EMBED_MODEL': 'test-model'}):
        yield
    load_index.cache_clear()


def random_vector(rng):
    return [rng.gauss(0, 1) for _ in range(SIZE)]


def make_artwork(number, valence, arousal=2, technique='oil', artist=None):
    """검색에 걸리는 작품 1점을 만든다. 벡터는 모두 같아 순서는 밝기·긴장도로만 정해진다"""
    artwork = Artwork.objects.create(
        source='met', source_id=str(number), title=f'작품 {number}', image='a.jpg',
        source_image_url='https://example.com/a.jpg', is_public_domain=True, mood_description='Scene.',
        valence=valence, arousal=arousal, technique=technique, artist=artist,
    )
    ArtworkEmbedding.objects.create(artwork=artwork, model='test-model', vector=[1.0] * SIZE)
    return artwork


def arrange(selected, candidates, arousal=2):
    return arrange_curve(selected, candidates, [1.0] * SIZE, [1.0] * SIZE, arousal)


def test_rules_hold_for_any_mood_with_real_artworks():
    """실제 작품 450점에 무작위 벡터와 마음을 넣어도 모든 규칙을 지킨다"""
    call_command('loaddata', 'fixtures/artworks.json', verbosity=0)
    rng = random.Random(0)
    ArtworkEmbedding.objects.bulk_create(
        ArtworkEmbedding(artwork=artwork, model='test-model', vector=random_vector(rng)) for artwork in Artwork.objects.all()
    )
    for valence in range(1, 6):
        for arousal in range(1, 6):
            scene = random_vector(rng)
            candidates = search_artworks(scene, valence=valence, arousal=arousal)
            items = arrange_curve(rng.sample(candidates, 5), candidates, scene, random_vector(rng), arousal)

            assert [role for role, _ in items] == ROLES
            artworks = [artwork for _, artwork in items]
            assert len({a.pk for a in artworks}) == 6                 # 같은 작품은 한 번만
            levels = [level(a) for a in artworks]
            assert levels == sorted(levels)                                 # 뒤로 갈수록 어두워지지 않는다
            assert all(a.valence >= EMPATHY_MIN_VALENCE for a in artworks[:2])
            assert all(a.valence >= COMFORT and a.arousal <= CALM_AROUSAL for a in artworks[4:])
            assert not any(a.is_sensitive or a.is_nude for a in artworks)   # 전시에 걸지 않는 작품
            assert artworks[2].technique != artworks[1].technique
            assert artworks[3].technique != artworks[2].technique


def test_empathy_follows_llm_order_and_skips_despair():
    despair, first, second, third = make_artwork(1, 1), make_artwork(2, 2), make_artwork(3, 2), make_artwork(4, 2)
    rest = [make_artwork(number, 4) for number in range(5, 9)]
    items = arrange([despair, first, second, third], rest)
    assert [a for _, a in items[:2]] == [first, second]


def test_darker_empathy_comes_first():
    bright, dark = make_artwork(1, 3), make_artwork(2, 2)
    rest = [make_artwork(number, 4) for number in range(3, 7)]
    assert [a for _, a in arrange([bright, dark], rest)[:2]] == [dark, bright]


def test_same_artist_can_hang_together():
    artist = Artist.objects.create(name='Goya')
    selected = [make_artwork(number, 2, artist=artist) for number in (1, 2)]
    rest = [make_artwork(number, 4, artist=artist) for number in range(3, 7)]   # 딱 6점, 모두 같은 작가
    items = arrange(selected, rest)
    assert [a for _, a in items[:2]] == selected
    assert {a for _, a in items} == {*selected, *rest}


def test_empathy_is_filled_from_candidates_without_repeating():
    first, other = make_artwork(1, 2), make_artwork(2, 2)
    rest = [make_artwork(number, 4) for number in range(3, 7)]
    assert [a for _, a in arrange([first], [first, other, *rest])[:2]] == [first, other]


def test_joyful_mood_can_end_calmly():
    """밝기 5로 시작해도 4인 평온으로 끝낼 수 있다 (4와 5는 같은 높이)"""
    joyful = [make_artwork(number, 5, arousal=4) for number in (1, 2)]
    calm = [make_artwork(number, 4) for number in range(3, 7)]
    items = arrange(joyful, calm, arousal=4)
    assert [a for _, a in items[:2]] == joyful
    assert all(a in calm for _, a in items[4:])


def test_same_mood_gives_different_exhibitions():
    selected = [make_artwork(1, 2), make_artwork(2, 2)]
    rest = [make_artwork(number, 4, technique=('oil', 'print')[number % 2]) for number in range(3, 20)]
    assert len({tuple(a.pk for _, a in arrange(selected, rest)) for _ in range(20)}) > 1


def test_too_few_artworks_is_an_error():
    selected = [make_artwork(1, 2), make_artwork(2, 2)]
    with pytest.raises(RuntimeError):
        arrange(selected, selected)
