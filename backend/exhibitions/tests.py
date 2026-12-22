"""tests.py : 전시 조회·카드 API (API 명세 ②⑤) 테스트

    python manage.py test exhibitions
"""

from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase
from openai import OpenAIError
from rest_framework.test import APIClient

from artworks.models import Artist, Artwork
from .card_line import DEFAULT_LINE
from .models import Card, Exhibition, ExhibitionItem

# 걸리는 순서대로의 역할 (공감 2 -> 전환 2 -> 평온 2)
ROLES = ['empathy', 'empathy', 'transition', 'transition', 'calm', 'calm']


class ExhibitionApiTest(TestCase):

    def setUp(self):
        self.client = APIClient()
        cache.clear()   # 요청 횟수 제한 기록은 캐시에 남으므로 테스트마다 비운다
        # 카드 한 줄은 LLM 이 만든다 -> 테스트에서는 GMS 를 부르지 않게 실패시켜 기본 문장(DEFAULT_LINE)이 나오게 한다
        patcher = patch('exhibitions.ai.run_llm', side_effect=OpenAIError('테스트에서는 부르지 않는다'))
        patcher.start()
        self.addCleanup(patcher.stop)
        artist = Artist.objects.create(name='Vincent van Gogh')
        # 일부러 6 -> 1 순서로 만든다 -> 응답이 position 순서로 정렬되는지 본다
        self.artworks = []
        for number in range(6, 0, -1):
            self.artworks.append(Artwork.objects.create(
                source='met',
                source_id=str(1000 + number),
                title=f'작품 {number}',
                artist=artist if number == 1 else None,
                year='1889',
                classification='Paintings',
                image=f'artworks/{1000 + number}.jpg',
                source_image_url='https://example.com/a.jpg',
                is_public_domain=True,
            ))
        self.artworks.reverse()   # -> [작품 1, ..., 작품 6]
        self.exhibition = Exhibition.objects.create(title='말이 멎은 자리', mood_keywords=['고요', '피로', '침묵'])
        for position in range(6, 0, -1):
            ExhibitionItem.objects.create(
                exhibition=self.exhibition,
                artwork=self.artworks[position - 1],
                position=position,
                role=ROLES[position - 1],
                commentary=f'해설 {position}',
            )
        self.outsider = Artwork.objects.create(
            source='met', source_id='9999', title='전시 밖 작품',
            source_image_url='https://example.com/b.jpg', is_public_domain=True,
        )

    # ------------------------------------------------------------
    # ② 전시 조회
    # ------------------------------------------------------------

    def test_detail_matches_spec(self):
        response = self.client.get(f'/api/v1/exhibitions/{self.exhibition.pk}/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(set(data), {'id', 'title', 'mood_keywords', 'items'})
        self.assertEqual(data['mood_keywords'], ['고요', '피로', '침묵'])
        # 6점이 걸리는 순서대로, 역할도 곡선대로
        self.assertEqual([item['position'] for item in data['items']], [1, 2, 3, 4, 5, 6])
        self.assertEqual([item['role'] for item in data['items']], ROLES)
        first = data['items'][0]['artwork']
        self.assertEqual(first, {
            'id': self.artworks[0].pk,
            'title': '작품 1',
            'artist_name': 'Vincent van Gogh',
            'year': '1889',
            'classification': 'Paintings',
            'medium': '',
            'image_url': '/media/artworks/1001.jpg',
        })
        # 작자 미상은 빈 문자열
        self.assertEqual(data['items'][1]['artwork']['artist_name'], '')

    def test_detail_hides_non_public_domain_image(self):
        Artwork.objects.filter(pk=self.artworks[0].pk).update(is_public_domain=False)
        response = self.client.get(f'/api/v1/exhibitions/{self.exhibition.pk}/')
        self.assertEqual(response.json()['items'][0]['artwork']['image_url'], '')

    def test_detail_not_found(self):
        response = self.client.get('/api/v1/exhibitions/999/')
        self.assertEqual(response.status_code, 404)

    # ------------------------------------------------------------
    # ⑤ 오늘의 한 점 카드
    # ------------------------------------------------------------

    def card_url(self, exhibition_pk=None):
        return f'/api/v1/exhibitions/{exhibition_pk or self.exhibition.pk}/card/'

    def test_card_create_matches_spec(self):
        artwork = self.artworks[2]
        response = self.client.post(self.card_url(), {'artwork_id': artwork.pk}, format='json')
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data['exhibition_title'], '말이 멎은 자리')
        self.assertEqual(data['line'], DEFAULT_LINE)
        self.assertEqual(set(data['artwork']), {'id', 'title', 'artist_name', 'year', 'image_url'})
        self.assertEqual(data['artwork']['id'], artwork.pk)
        # 비회원 카드는 user 없이 저장
        card = Card.objects.get(pk=data['id'])
        self.assertIsNone(card.user)

    def test_card_create_links_logged_in_user(self):
        user = get_user_model().objects.create_user(username='tester', password='pw-12345678')
        self.client.force_authenticate(user)
        response = self.client.post(self.card_url(), {'artwork_id': self.artworks[0].pk}, format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Card.objects.get(pk=response.json()['id']).user, user)

    def test_card_rejects_artwork_outside_exhibition(self):
        response = self.client.post(self.card_url(), {'artwork_id': self.outsider.pk}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Card.objects.count(), 0)

    def test_card_rejects_bad_request(self):
        for body in [{}, {'artwork_id': 'abc'}, {'artwork_id': 0}]:
            response = self.client.post(self.card_url(), body, format='json')
            self.assertEqual(response.status_code, 400, body)

    def test_card_exhibition_not_found(self):
        response = self.client.post(self.card_url(999), {'artwork_id': self.artworks[0].pk}, format='json')
        self.assertEqual(response.status_code, 404)


class CreateTestExhibitionsTest(TestCase):
    fixtures = ['fixtures/artworks.json']

    def test_creates_two_exhibitions_once(self):
        for _ in range(2):   # 두 번 실행해도 늘어나지 않는다
            call_command('create_test_exhibitions', stdout=StringIO())
        self.assertEqual(Exhibition.objects.count(), 2)
        for exhibition in Exhibition.objects.all():
            self.assertEqual([item.role for item in exhibition.items.all()], ROLES)
