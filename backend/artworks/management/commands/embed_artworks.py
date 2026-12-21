"""embed_artworks.py : 작품 문서(기본 정보 + 분위기 설명)를 임베딩해 artwork_embeddings 에 저장한다 (WBS 2.3)

이미 저장한 작품은 건너뛴다. 작품 정보나 분위기 설명을 바꿨으면 --redo 로 다시 만든다.
만든 벡터는 fixtures/embeddings.json.gz 로 공유한다 -> 받는 쪽은 이 명령 대신 loaddata 를 쓴다.
다시 만들었으면 fixture 도 새로 뽑아 커밋한다: python manage.py dumpdata artworks.ArtworkEmbedding -o fixtures/embeddings.json.gz

사용 예시 (backend/ 에서):
    python manage.py embed_artworks
    python manage.py embed_artworks --redo
"""

import os

from django.core.management.base import BaseCommand, CommandError

from artworks.llm import EMBED_BATCH_SIZE, embed_texts
from artworks.models import Artwork, ArtworkEmbedding
from artworks.search import embedding_document


class Command(BaseCommand):
    help = '작품 문서(기본 정보 + 분위기 설명)를 임베딩해 저장합니다.'

    def add_arguments(self, parser):
        parser.add_argument('--redo', action='store_true', help='이미 저장한 작품도 모두 다시 만든다')

    def handle(self, *args, **options):
        model = os.getenv('EMBED_MODEL')

        # 1. 분위기 설명이 없으면 멈춘다 -> 일부만 다른 방식으로 임베딩되면 검색 순위가 한쪽으로 쏠린다
        artworks = Artwork.objects.filter(is_public_domain=True).select_related('artist').order_by('id')
        missing = artworks.filter(mood_description='').count()
        if missing:
            raise CommandError(f'분위기 설명이 없는 작품이 {missing}점 있습니다. describe_moods 를 먼저 실행하세요.')
        if not options['redo']:
            artworks = artworks.exclude(embeddings__model=model)
        artworks = list(artworks)
        self.stdout.write(f'[시작] {len(artworks)}점, 모델 {model}')

        # 2. 한 묶음씩 임베딩하고 바로 저장 -> 중간에 끊겨도 저장한 만큼 남는다
        for start in range(0, len(artworks), EMBED_BATCH_SIZE):
            batch = artworks[start:start + EMBED_BATCH_SIZE]
            vectors = embed_texts([embedding_document(artwork) for artwork in batch])
            ArtworkEmbedding.objects.bulk_create(
                [ArtworkEmbedding(artwork=artwork, model=model, vector=vector) for artwork, vector in zip(batch, vectors, strict=True)],
                update_conflicts=True,
                unique_fields=['artwork', 'model'],
                update_fields=['vector'],
            )
            self.stdout.write(f'  {start + len(batch)} / {len(artworks)}')

        total = ArtworkEmbedding.objects.filter(model=model).count()
        self.stdout.write(self.style.SUCCESS(f'저장 완료: 이번에 {len(artworks)}점, 전체 {total}점'))
