"""tests.py : 관람 신호·관람자 수 API (API 명세 ③④) 테스트

    pytest visits/tests.py
"""

import uuid
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from artworks.models import Artwork
from exhibitions.models import Exhibition, ExhibitionItem
from .models import Visit

HEARTBEAT_URL = '/api/v1/visits/heartbeat/'


def viewers_url(artwork_id):
    return f'/api/v1/artworks/{artwork_id}/viewers/'


def make_exhibition(artworks):
    """작품들을 순서대로 건 전시를 만들어 돌려준다"""
    exhibition = Exhibition.objects.create(title='시험 전시', mood_keywords=['고요'])
    for position, artwork in enumerate(artworks, 1):
        ExhibitionItem.objects.create(
            exhibition=exhibition, artwork=artwork, position=position,
            role=ExhibitionItem.Role.EMPATHY, commentary='캔버스에 유화.',
        )
    return exhibition


class VisitApiTest(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.artworks = [
            Artwork.objects.create(
                source='met', source_id=str(number), title=f'작품 {number}', image='a.jpg',
                source_image_url='https://example.com/a.jpg', is_public_domain=True,
            )
            for number in range(3)
        ]
        # 전시에는 앞의 2점만 건다 -> 마지막 1점은 '전시에 없는 작품'
        self.exhibition = make_exhibition(self.artworks[:2])
        self.first, self.second, self.unhung = self.artworks

    def beat(self, artwork, client_id=None, exhibition=None):
        """관람 신호를 보낸다. client_id 를 주지 않으면 새 방문자"""
        return self.client.post(HEARTBEAT_URL, {
            'client_id': str(client_id or uuid.uuid4()),
            'exhibition_id': (exhibition or self.exhibition).pk,
            'artwork_id': artwork.pk,
        }, format='json')

    def viewers(self, artwork):
        return self.client.get(viewers_url(artwork.pk)).json()['viewers']

    # ------------------------------------------------------------
    # 관람 신호 (③)
    # ------------------------------------------------------------
    def test_heartbeat_saves_visit(self):
        client_id = uuid.uuid4()
        response = self.beat(self.first, client_id)

        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.content, b'')
        visit = Visit.objects.get()
        self.assertEqual(visit.client_id, client_id)
        self.assertEqual(visit.exhibition, self.exhibition)
        self.assertEqual(visit.artwork, self.first)

    def test_same_visitor_keeps_one_row(self):
        """같은 방문자가 다른 작품으로 옮겨도 행은 1개다"""
        client_id = uuid.uuid4()
        self.beat(self.first, client_id)
        self.beat(self.second, client_id)

        self.assertEqual(Visit.objects.count(), 1)
        self.assertEqual(Visit.objects.get().artwork, self.second)

    def test_heartbeat_refreshes_last_seen(self):
        """신호를 다시 보내면 마지막으로 본 시각이 지금으로 바뀐다"""
        client_id = uuid.uuid4()
        self.beat(self.first, client_id)
        old = timezone.now() - timedelta(minutes=5)
        Visit.objects.update(last_seen_at=old)

        self.beat(self.first, client_id)

        self.assertGreater(Visit.objects.get().last_seen_at, old + timedelta(minutes=4))

    def test_heartbeat_bad_request(self):
        valid = {'client_id': str(uuid.uuid4()), 'exhibition_id': self.exhibition.pk, 'artwork_id': self.first.pk}
        wrong_values = [
            ('client_id', None),          # 빠짐
            ('client_id', 'not-a-uuid'),
            ('exhibition_id', None),
            ('exhibition_id', 'abc'),
            ('artwork_id', None),
            ('artwork_id', 0),
        ]
        for key, value in wrong_values:
            with self.subTest(key=key, value=value):
                data = {**valid, key: value}
                if value is None:
                    del data[key]
                response = self.client.post(HEARTBEAT_URL, data, format='json')

                self.assertEqual(response.status_code, 400)
                self.assertIn(key, response.json())
        self.assertEqual(Visit.objects.count(), 0)

    def test_heartbeat_not_found(self):
        """없는 전시, 없는 작품, 전시에 걸리지 않은 작품은 404 이고 저장하지 않는다"""
        cases = {
            '없는 전시': {'exhibition_id': 9999, 'artwork_id': self.first.pk},
            '없는 작품': {'exhibition_id': self.exhibition.pk, 'artwork_id': 9999},
            '전시에 없는 작품': {'exhibition_id': self.exhibition.pk, 'artwork_id': self.unhung.pk},
        }
        for name, data in cases.items():
            with self.subTest(name):
                response = self.client.post(HEARTBEAT_URL, {'client_id': str(uuid.uuid4()), **data}, format='json')

                self.assertEqual(response.status_code, 404)
        self.assertEqual(Visit.objects.count(), 0)

    def test_heartbeat_is_not_throttled(self):
        """5초마다 보내는 신호라 비회원 요청 횟수 제한(1분 10번)을 걸지 않는다"""
        client_id = uuid.uuid4()
        statuses = {self.beat(self.first, client_id).status_code for _ in range(15)}

        self.assertEqual(statuses, {204})

    def test_heartbeat_works_for_member(self):
        """로그인한 회원이 보내도 똑같이 받는다 (Visit 에는 회원을 가리키는 칸이 없다)"""
        user = get_user_model().objects.create_user(username='viewer', password='pass-1234!', nickname='관람자')
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {Token.objects.create(user=user).key}')

        self.assertEqual(self.beat(self.first).status_code, 204)
        self.assertFalse(any(field.name == 'user' for field in Visit._meta.get_fields()))

    def test_heartbeat_get_not_allowed(self):
        self.assertEqual(self.client.get(HEARTBEAT_URL).status_code, 405)

    # ------------------------------------------------------------
    # 관람자 수 (④)
    # ------------------------------------------------------------
    def test_viewers_response(self):
        self.beat(self.first)
        response = self.client.get(viewers_url(self.first.pk))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'artwork_id': self.first.pk, 'viewers': 1})

    def test_viewers_zero_without_heartbeat(self):
        self.assertEqual(self.viewers(self.first), 0)

    def test_viewers_counts_each_visitor_once(self):
        """세 사람이 보고, 그중 한 사람이 신호를 여러 번 보내도 3명이다"""
        repeated = uuid.uuid4()
        for client_id in (repeated, repeated, repeated, uuid.uuid4(), uuid.uuid4()):
            self.beat(self.first, client_id)

        self.assertEqual(self.viewers(self.first), 3)
        self.assertEqual(self.viewers(self.second), 0)

    def test_viewers_excludes_old_heartbeat(self):
        """30초 안에 신호를 보낸 사람만 센다"""
        recent, old = uuid.uuid4(), uuid.uuid4()
        self.beat(self.first, recent)
        self.beat(self.first, old)
        now = timezone.now()
        Visit.objects.filter(client_id=recent).update(last_seen_at=now - timedelta(seconds=25))
        Visit.objects.filter(client_id=old).update(last_seen_at=now - timedelta(seconds=35))

        self.assertEqual(self.viewers(self.first), 1)

    def test_viewers_leaves_previous_artwork(self):
        """다른 작품으로 옮기면 앞 작품의 인원에서 바로 빠진다"""
        client_id = uuid.uuid4()
        self.beat(self.first, client_id)
        self.beat(self.second, client_id)

        self.assertEqual(self.viewers(self.first), 0)
        self.assertEqual(self.viewers(self.second), 1)

    def test_viewers_counts_across_exhibitions(self):
        """다른 전시에서 같은 작품을 보는 사람도 함께 센다"""
        other = make_exhibition([self.first])
        self.beat(self.first)
        self.beat(self.first, exhibition=other)

        self.assertEqual(self.viewers(self.first), 2)

    def test_viewers_not_found(self):
        self.assertEqual(self.client.get(viewers_url(9999)).status_code, 404)
