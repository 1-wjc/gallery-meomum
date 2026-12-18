"""search.py : 작품 임베딩 문서를 만들고, 장면 묘사와 가까운 작품을 찾는다

사용 예시:
    from artworks.search import search_artworks
    search_artworks(vector, valence=2, arousal=1)   # 장면 묘사 벡터 -> 어울리는 순서로 작품 30점
"""

import os
from functools import lru_cache

import numpy as np

from .models import Artwork, ArtworkEmbedding

# ------------------------------------------------------------
# 설정
# ------------------------------------------------------------

CANDIDATE_COUNT = 30   # 뽑을 후보 수 (계획서 4-6)
MOOD_WEIGHT = 0.04     # 밝기·긴장도가 1 다를 때마다 유사도에서 뺄 값 (experiments/06_search_methods.py)


def embedding_document(artwork):
    """작품 기본 정보와 분위기 설명을 한 문단으로 묶은 임베딩 문서를 돌려준다"""
    # 분위기 설명까지 넣는 B 방식 (12/17 결정, experiments/05_search_ab.py)
    artist = artwork.artist.name if artwork.artist else 'Unknown artist'
    tags = ', '.join(artwork.tags) or 'none'
    document = f'{artwork.title}. {artist}, {artwork.year}. {artwork.classification}, {artwork.medium}. Subjects: {tags}.'
    if artwork.mood_description:
        document += f' Mood: {artwork.mood_description}'
    return document


def normalize(vectors):
    """벡터의 길이를 1로 맞춘다 -> 내적이 곧 코사인 유사도"""
    vectors = np.asarray(vectors, dtype=np.float32)
    return vectors / np.linalg.norm(vectors, axis=-1, keepdims=True)


@lru_cache(maxsize=1)
def load_index():
    """검색할 작품의 id·벡터·밝기·긴장도를 DB 에서 읽어 메모리에 둔다"""
    # 첫 검색 때 한 번만 읽는다 -> 임베딩이나 작품을 바꾸면 서버를 다시 켠다 (테스트는 load_index.cache_clear())
    # 전시에 걸 수 있는 작품만: 퍼블릭 도메인, 이미지 있음, 민감한 장면·누드 아님
    rows = list(
        ArtworkEmbedding.objects
        .filter(
            model=os.getenv('EMBED_MODEL'),
            artwork__is_public_domain=True,
            artwork__is_sensitive=False,
            artwork__is_nude=False,
            artwork__valence__isnull=False,
            artwork__arousal__isnull=False,
        )
        .exclude(artwork__image='')
        .order_by('artwork_id')
        .values_list('artwork_id', 'vector', 'artwork__valence', 'artwork__arousal')
    )
    if not rows:
        return None
    ids, vectors, valence, arousal = zip(*rows)
    return {'ids': ids, 'vectors': normalize(vectors), 'valence': np.array(valence), 'arousal': np.array(arousal)}


def search_artworks(vector, valence, arousal, count=CANDIDATE_COUNT, min_valence=1, max_arousal=5):
    """장면 묘사 벡터와 밝기·긴장도를 받아 어울리는 순서로 작품 목록을 돌려준다. count=None 이면 조건에 맞는 작품 전부"""
    index = load_index()
    if index is None:
        load_index.cache_clear()   # 빈 결과를 기억하지 않는다 -> 임베딩을 넣으면 바로 검색된다
        raise RuntimeError('검색할 작품이 없습니다. loaddata, download_images, embed_artworks 를 먼저 실행하세요.')
    scores = index['vectors'] @ normalize(vector)
    scores = scores - MOOD_WEIGHT * (abs(index['valence'] - valence) + abs(index['arousal'] - arousal))
    allowed = (index['valence'] >= min_valence) & (index['arousal'] <= max_arousal)
    ids = [index['ids'][i] for i in np.argsort(scores)[::-1] if allowed[i]][:count]
    artworks = Artwork.objects.select_related('artist').in_bulk(ids)
    return [artworks[pk] for pk in ids if pk in artworks]   # in_bulk 는 순서를 지키지 않으므로 다시 세운다
