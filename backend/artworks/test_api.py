"""test_api.py : 작품 상세·닮은 작품 API (API 명세 ⑪⑫) 테스트 (GMS 는 부르지 않는다)

    pytest artworks/test_api.py
"""

import os
from unittest.mock import patch

from django.test import TestCase
from rest_framework.test import APIClient

from .models import Artist, Artwork, ArtworkEmbedding
from .search import load_similar_index


def detail_url(artwork_id):
    return f'/api/v1/artworks/{artwork_id}/'


def similar_url(artwork_id):
    return f'/api/v1/artworks/{artwork_id}/similar/'


@patch.dict(os.environ, {'EMBED_MODEL': 'test-model'})
class ArtworkApiTest(TestCase):

    def setUp(self):
        self.client = APIClient()
        # 닮은 작품 벡터는 메모리에 남으므로 테스트마다 비운다
        load_similar_index.cache_clear()
        self.addCleanup(load_similar_index.cache_clear)

    def add(self, source_id, vector=None, **fields):
        """작품 1점을 만든다. vector 를 주면 임베딩도 함께 만든다"""
        defaults = {
            'source': 'met', 'title': f'작품 {source_id}', 'year': '1889', 'classification': 'Paintings',
            'image': f'artworks/{source_id}.jpg', 'source_image_url': 'https://example.com/a.jpg',
            'is_public_domain': True, 'mood_description': 'Warm light.', 'valence': 4, 'arousal': 2,
        }
        artwork = Artwork.objects.create(source_id=source_id, **{**defaults, **fields})
        if vector is not None:
            ArtworkEmbedding.objects.create(artwork=artwork, model='test-model', vector=vector)
        return artwork

    def similar_ids(self, artwork):
        return [item['id'] for item in self.client.get(similar_url(artwork.pk)).json()]

    # ------------------------------------------------------------
    # ⑪ 작품 상세
    # ------------------------------------------------------------
    def test_detail(self):
        artist = Artist.objects.create(name='Vincent van Gogh', display_bio='Dutch, Zundert 1853–1890 Auvers-sur-Oise')
        artwork = self.add('1', title='Wheat Field with Cypresses', artist=artist)

        response = self.client.get(detail_url(artwork.pk))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            'id': artwork.pk,
            'title': 'Wheat Field with Cypresses',
            'artist_name': 'Vincent van Gogh',
            'artist_bio': 'Dutch, Zundert 1853–1890 Auvers-sur-Oise',
            'year': '1889',
            'classification': 'Paintings',
            'image_url': '/media/artworks/1.jpg',
        })

    def test_detail_without_artist_or_bio(self):
        unknown = self.add('1')
        no_bio = self.add('2', artist=Artist.objects.create(name='Workshop'))

        for artwork, name in ((unknown, ''), (no_bio, 'Workshop')):
            with self.subTest(name=name):
                body = self.client.get(detail_url(artwork.pk)).json()

                self.assertEqual((body['artist_name'], body['artist_bio']), (name, ''))

    def test_detail_hides_image_that_is_not_public_domain(self):
        artwork = self.add('1', is_public_domain=False)

        self.assertEqual(self.client.get(detail_url(artwork.pk)).json()['image_url'], '')

    def test_detail_not_found(self):
        self.assertEqual(self.client.get(detail_url(9999)).status_code, 404)

    # ------------------------------------------------------------
    # ⑫ 닮은 작품
    # ------------------------------------------------------------
    def test_similar_orders_by_similarity_without_itself(self):
        target = self.add('1', [1, 0])
        near, middle, far = self.add('2', [0.9, 0.1]), self.add('3', [1, 1]), self.add('4', [0, 1])

        response = self.client.get(similar_url(target.pk))

        self.assertEqual(response.status_code, 200)
        self.assertEqual([item['id'] for item in response.json()], [near.pk, middle.pk, far.pk])
        # 목록의 작품 모양 (작품 상세에서 artist_bio 를 뺀 것)
        self.assertEqual(set(response.json()[0]), {'id', 'title', 'artist_name', 'year', 'classification', 'image_url'})

    def test_similar_returns_five(self):
        target = self.add('0', [1, 0])
        for number in range(1, 9):
            self.add(str(number), [1, number / 10])

        self.assertEqual(len(self.similar_ids(target)), 5)

    def test_similar_shows_nude_but_not_sensitive_or_unshowable(self):
        """누드 작품은 닮은 작품에 나온다. 민감한 장면, 퍼블릭 도메인이 아닌 작품, 이미지가 없는 작품은 나오지 않는다"""
        target = self.add('1', [1, 0])
        nude = self.add('2', [1, 0], is_nude=True)
        self.add('3', [1, 0], is_sensitive=True)
        self.add('4', [1, 0], is_public_domain=False)
        self.add('5', [1, 0], image='')

        self.assertEqual(self.similar_ids(target), [nude.pk])

    def test_similar_works_for_sensitive_artwork(self):
        """민감한 장면의 작품 상세에서도 닮은 작품은 보인다"""
        target = self.add('1', [1, 0], is_sensitive=True)
        other = self.add('2', [1, 0])

        self.assertEqual(self.similar_ids(target), [other.pk])

    def test_similar_is_empty_without_embedding(self):
        without_vector = self.add('1')
        self.assertEqual(self.similar_ids(without_vector), [])   # 아직 아무 임베딩도 없을 때

        self.add('2', [1, 0])
        self.assertEqual(self.similar_ids(without_vector), [])   # 다른 작품에만 임베딩이 있을 때

    def test_similar_ignores_other_embedding_model(self):
        target = self.add('1', [1, 0])
        other = self.add('2')
        ArtworkEmbedding.objects.create(artwork=other, model='old-model', vector=[1, 0])

        self.assertEqual(self.similar_ids(target), [])

    def test_similar_not_found(self):
        self.assertEqual(self.client.get(similar_url(9999)).status_code, 404)
