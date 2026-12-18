"""models.py : 작품·작가·임베딩 모델 (ERD 4-2 의 artists, artworks, artwork_embeddings)"""

from django.db import models


class Artist(models.Model):
    """작가 1명. 여러 작품이 한 작가를 가리킨다"""
    name = models.CharField(max_length=200)
    display_bio = models.TextField(null=True, blank=True)   # Met 작품 상세의 작가 기본 정보 (국적·생몰년)
    bio_text = models.TextField(null=True, blank=True)      # 크롤링한 사실 정보 -> 해설 근거
    source_url = models.URLField(max_length=500, null=True, blank=True)   # 크롤링 출처

    class Meta:
        db_table = 'artists'

    def __str__(self):
        return self.name


class Artwork(models.Model):
    """작품 1점. Met 퍼블릭 도메인 작품을 수집해 넣는다"""
    source = models.CharField(max_length=20)       # 'met'
    source_id = models.CharField(max_length=50)    # Met objectID
    title = models.CharField(max_length=300)
    # 작자 미상 작품이 많아 비워 둘 수 있게 한다. 작가를 지워도 작품은 남긴다
    artist = models.ForeignKey(Artist, on_delete=models.SET_NULL, null=True, blank=True, related_name='artworks')
    year = models.CharField(max_length=50, blank=True)              # 'ca. 1880' 처럼 문자열
    classification = models.CharField(max_length=100, blank=True)   # Paintings, Prints ...
    medium = models.CharField(max_length=500, blank=True)   # 기법·재료 원문 'Oil on canvas' -> 임베딩 문서·해설 근거
    technique = models.CharField(max_length=20, blank=True)   # 기법 그룹 key (artworks/techniques.py) -> 전환 작품 선택·전시 다양성
    tags = models.JSONField(default=list, blank=True)   # 주제 태그 ['Landscapes', 'Boats'] -> 장르, 임베딩 문서
    is_highlight = models.BooleanField(default=False)   # Met 가 지정한 하이라이트 작품 (API 의 isHighlight)
    # 분위기 정보: LLM 이 작품 이미지를 보고 만든 값 (describe_moods). 검색·감정 곡선에만 쓰고 화면·해설에는 쓰지 않는다
    mood_description = models.TextField(blank=True)   # 색·빛·구도·분위기 영어 2~3문장 -> 임베딩 문서 뒤에 붙인다
    valence = models.PositiveSmallIntegerField(null=True, blank=True)   # 정서 밝기 1 무겁고 괴로움 ~ 5 밝고 따뜻함
    arousal = models.PositiveSmallIntegerField(null=True, blank=True)   # 긴장도 1 매우 고요함 ~ 5 격렬함
    is_sensitive = models.BooleanField(default=False)   # 죽음·폭력·상처·고통이 화면 중심 -> 전시에 걸지 않는다
    is_nude = models.BooleanField(default=False)   # 성인의 벗은 몸이 화면 중심 -> 전시에 걸지 않는다 (작품 상세·닮은 작품에는 나온다)
    # 축소한 이미지 파일 -> media/artworks/ 에 저장. 수집 뒤 이미지를 따로 내려받으므로 비워 둘 수 있다
    image = models.ImageField(upload_to='artworks/', max_length=200, blank=True)
    source_image_url = models.URLField(max_length=500)   # 원본 이미지 URL (내려받기용, 화면에는 쓰지 않음)
    is_public_domain = models.BooleanField(default=False)   # True 인 작품만 화면에 쓴다

    class Meta:
        db_table = 'artworks'
        constraints = [
            # 수집을 두 번 돌려도 같은 작품이 두 번 들어가지 않게 한다
            models.UniqueConstraint(fields=['source', 'source_id'], name='unique_artwork_source'),
        ]

    def __str__(self):
        return f'{self.title} ({self.source}:{self.source_id})'


class ArtworkEmbedding(models.Model):
    """작품 1점을 임베딩 모델 1개로 바꾼 벡터"""
    artwork = models.ForeignKey(Artwork, on_delete=models.CASCADE, related_name='embeddings')
    model = models.CharField(max_length=50)   # 'text-embedding-3-small'
    vector = models.JSONField()               # [0.12, -0.03, ...] 숫자 목록

    class Meta:
        db_table = 'artwork_embeddings'
        constraints = [
            # 한 작품은 모델마다 벡터 1개 -> 모델끼리 비교 실험은 가능, 중복 저장은 막는다
            models.UniqueConstraint(fields=['artwork', 'model'], name='unique_embedding_per_model'),
        ]

    def __str__(self):
        return f'{self.artwork_id} / {self.model}'
