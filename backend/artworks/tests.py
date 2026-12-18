"""tests.py : 임베딩 문서, 저장 명령, 작품 검색 확인 (GMS 는 부르지 않는다)"""

import os
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from .models import Artist, Artwork, ArtworkEmbedding
from .search import embedding_document, load_index, search_artworks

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


@patch.dict(os.environ, {'EMBED_MODEL': 'test-model'})
class SearchArtworksTest(TestCase):
    def setUp(self):
        # 검색 벡터는 메모리에 남으므로 테스트마다 비운다
        load_index.cache_clear()
        self.addCleanup(load_index.cache_clear)

    def add(self, source_id, vector, **fields):
        """검색에 걸리는 작품 1점과 벡터를 만든다"""
        artwork = make_artwork(source_id, **{'image': 'a.jpg', 'valence': 3, 'arousal': 2, **fields})
        ArtworkEmbedding.objects.create(artwork=artwork, model='test-model', vector=vector)
        return artwork

    def test_orders_by_similarity_and_limits_count(self):
        far, near, middle = self.add('1', [0, 1]), self.add('2', [1, 0]), self.add('3', [1, 1])
        self.assertEqual(search_artworks([2, 0], valence=3, arousal=2), [near, middle, far])
        self.assertEqual(search_artworks([2, 0], valence=3, arousal=2, count=1), [near])

    def test_closer_mood_wins_when_similarity_is_equal(self):
        self.add('1', [1, 0], valence=5, arousal=5)
        same_mood = self.add('2', [1, 0], valence=2, arousal=1)
        self.assertEqual(search_artworks([1, 0], valence=2, arousal=1)[0], same_mood)

    def test_excludes_artworks_that_cannot_be_shown(self):
        shown = self.add('1', [0, 1])
        self.add('2', [1, 0], is_sensitive=True)
        self.add('3', [1, 0], is_public_domain=False)
        self.add('4', [1, 0], image='')
        self.add('5', [1, 0], is_nude=True)
        self.assertEqual(search_artworks([1, 0], valence=3, arousal=2), [shown])

    def test_limits_valence_and_arousal(self):
        self.add('1', [1, 0], valence=3, arousal=1)
        self.add('2', [1, 0], valence=5, arousal=4)
        calm = self.add('3', [0, 1], valence=4, arousal=2)
        self.assertEqual(search_artworks([1, 0], valence=4, arousal=2, count=None, min_valence=4, max_arousal=2), [calm])

    def test_empty_index_is_an_error_and_is_not_remembered(self):
        with self.assertRaises(RuntimeError):
            search_artworks([1, 0], valence=3, arousal=2)
        artwork = self.add('1', [1, 0])
        self.assertEqual(search_artworks([1, 0], valence=3, arousal=2), [artwork])
