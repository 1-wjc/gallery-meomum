"""tests.py : 임베딩 문서와 저장 명령 확인 (GMS 는 부르지 않는다)"""

import os
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from .models import Artist, Artwork, ArtworkEmbedding
from .search import embedding_document

COMMAND = 'artworks.management.commands.embed_artworks.embed_texts'


def make_artwork(source_id, **fields):
    """테스트용 작품 1점을 만든다"""
    defaults = {
        'source': 'met', 'title': 'Wheat Field', 'year': '1889', 'classification': 'Paintings',
        'medium': 'Oil on canvas', 'tags': ['Landscapes'], 'mood_description': 'Warm light.', 'is_public_domain': True,
    }
    return Artwork.objects.create(source_id=source_id, **{**defaults, **fields})


class EmbeddingDocumentTest(TestCase):
    def test_document_has_basic_info_and_mood(self):
        artwork = make_artwork('1', artist=Artist.objects.create(name='Vincent van Gogh'))
        self.assertEqual(
            embedding_document(artwork),
            'Wheat Field. Vincent van Gogh, 1889. Paintings, Oil on canvas. Subjects: Landscapes. Mood: Warm light.',
        )

    def test_unknown_artist_and_no_tags(self):
        self.assertIn('Unknown artist, 1889', embedding_document(make_artwork('1', tags=[])))
        self.assertIn('Subjects: none.', embedding_document(make_artwork('2', tags=[])))


@patch.dict(os.environ, {'EMBED_MODEL': 'test-model'})
class EmbedArtworksTest(TestCase):
    def test_saves_once_and_redo_updates(self):
        make_artwork('1')
        make_artwork('2')
        with patch(COMMAND, side_effect=lambda texts: [[1.0]] * len(texts)) as embed:
            call_command('embed_artworks', verbosity=0)
            call_command('embed_artworks', verbosity=0)   # 두 번째는 할 일이 없어 부르지 않는다
            self.assertEqual(embed.call_count, 1)
        with patch(COMMAND, side_effect=lambda texts: [[2.0]] * len(texts)):
            call_command('embed_artworks', redo=True, verbosity=0)
        self.assertEqual([e.vector for e in ArtworkEmbedding.objects.all()], [[2.0], [2.0]])

    def test_stops_when_mood_is_missing(self):
        make_artwork('1', mood_description='')
        with patch(COMMAND) as embed, self.assertRaises(CommandError):
            call_command('embed_artworks', verbosity=0)
        embed.assert_not_called()
