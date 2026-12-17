"""search.py : 작품 검색에 쓰는 문서와 벡터를 다룬다

사용 예시:
    from artworks.search import embedding_document
    embedding_document(artwork)   # 'Wheat Field with Cypresses. Vincent van Gogh, 1889. Paintings, Oil on canvas. Subjects: ... Mood: ...'
"""


def embedding_document(artwork):
    """작품 기본 정보와 분위기 설명을 한 문단으로 묶은 임베딩 문서를 돌려준다"""
    # 분위기 설명까지 넣는 B 방식 (12/17 결정, experiments/05_search_ab.py)
    artist = artwork.artist.name if artwork.artist else 'Unknown artist'
    tags = ', '.join(artwork.tags) or 'none'
    document = f'{artwork.title}. {artist}, {artwork.year}. {artwork.classification}, {artwork.medium}. Subjects: {tags}.'
    if artwork.mood_description:
        document += f' Mood: {artwork.mood_description}'
    return document
