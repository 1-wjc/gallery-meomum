"""test_create.py : 전시 생성 API (API 명세 ①) 테스트 (GMS 는 부르지 않는다)

    pytest exhibitions/test_create.py
"""

import json
import os
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from openai import OpenAIError
from rest_framework.test import APIClient

from artworks.models import Artwork, ArtworkEmbedding
from artworks.search import load_index
from .models import AiLog, Exhibition, ExhibitionItem

URL = '/api/v1/exhibitions/'
MOOD = '오늘은 아무 말도 하고 싶지 않다'
INTERPRETATION = {'scene': 'A dim quiet room.', 'valence': 2, 'arousal': 1, 'mood_keywords': ['고요', '피로', '침묵']}
PICKS = {'picks': [1, 2, 3, 4, 5]}
TEXTS = {'title': '말이 멎은 자리', 'commentaries': [[f'{number}번 재료.', f'{number}번 작가.'] for number in range(1, 7)]}


def answer(value):
    """run_llm 이 돌려주는 (응답 텍스트, 토큰 수) 모양으로 바꾼다. 예외는 그대로 둔다"""
    if isinstance(value, Exception):
        return value
    return (value if isinstance(value, str) else json.dumps(value, ensure_ascii=False), 100)


class ExhibitionCreateTest(TestCase):

    def setUp(self):
        self.client = APIClient()
        cache.clear()   # 요청 횟수 제한 기록은 캐시에 남으므로 테스트마다 비운다
        patcher = patch.dict(os.environ, {'EMBED_MODEL': 'test-model', 'CHAT_MODEL': 'test-chat'})
        patcher.start()
        self.addCleanup(patcher.stop)
        load_index.cache_clear()
        self.addCleanup(load_index.cache_clear)
        # 전시에 걸 수 있는 작품 8점
        for number in range(8):
            artwork = Artwork.objects.create(
                source='met', source_id=str(number), title=f'작품 {number}', image='a.jpg',
                source_image_url='https://example.com/a.jpg', is_public_domain=True,
                mood_description=f'Scene {number}.', valence=4, arousal=2, medium='Oil on canvas',
            )
            ArtworkEmbedding.objects.create(artwork=artwork, model='test-model', vector=[1, number])

    def post(self, data, *answers):
        """LLM 응답을 차례로 돌려주게 하고 전시 생성 요청을 보낸다"""
        with patch('exhibitions.ai.run_llm', side_effect=[answer(a) for a in answers]) as self.run_llm, \
                patch('exhibitions.ai.embed_texts', return_value=[[1, 0], [1, 0]]):
            return self.client.post(URL, data, format='json')

    def create(self):
        return self.post({'mood': MOOD}, INTERPRETATION, PICKS, TEXTS)

    # ------------------------------------------------------------
    # 성공
    # ------------------------------------------------------------

    def test_create_matches_spec(self):
        response = self.create()
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(set(data), {'id', 'title', 'mood_keywords', 'items'})
        self.assertEqual(data['title'], '말이 멎은 자리')
        self.assertEqual(data['mood_keywords'], ['고요', '피로', '침묵'])
        self.assertEqual([item['position'] for item in data['items']], [1, 2, 3, 4, 5, 6])
        self.assertEqual([item['role'] for item in data['items']], ['empathy', 'empathy', 'transition', 'transition', 'calm', 'calm'])
        self.assertEqual(data['items'][0]['commentary'], '1번 재료.\n1번 작가.')
        self.assertEqual(set(data['items'][0]['artwork']), {'id', 'title', 'artist_name', 'year', 'classification', 'medium', 'image_url'})
        # 같은 작품을 두 번 걸지 않는다
        self.assertEqual(len({item['artwork']['id'] for item in data['items']}), 6)
        # 조회(②)로 다시 불러도 같은 전시다
        self.assertEqual(self.client.get(f'{URL}{data["id"]}/').json(), data)

    def test_guest_exhibition_has_no_user(self):
        exhibition = Exhibition.objects.get(pk=self.create().json()['id'])
        self.assertIsNone(exhibition.user)
        self.assertFalse(exhibition.is_demo)

    def test_logged_in_user_is_linked(self):
        user = get_user_model().objects.create_user(username='viewer', password='pw-for-test-1234', nickname='관람객')
        self.client.force_authenticate(user=user)
        exhibition = Exhibition.objects.get(pk=self.create().json()['id'])
        self.assertEqual(exhibition.user, user)

    def test_ai_logs_are_linked_to_exhibition(self):
        exhibition_id = self.create().json()['id']
        self.assertEqual(
            list(AiLog.objects.order_by('id').values_list('feature', 'status', 'exhibition_id')),
            [('interpret', 'success', exhibition_id), ('embed', 'success', exhibition_id),
             ('select', 'success', exhibition_id), ('commentary', 'success', exhibition_id)],
        )

    def test_mood_sentence_is_never_stored(self):
        response = self.create()
        self.assertNotIn(MOOD, response.content.decode())
        exhibition = Exhibition.objects.get()
        self.assertNotIn(MOOD, exhibition.title + ' '.join(exhibition.mood_keywords))
        for commentary in ExhibitionItem.objects.values_list('commentary', flat=True):
            self.assertNotIn(MOOD, commentary)
        for log in AiLog.objects.all():
            self.assertNotIn(MOOD, (log.prompt or '') + log.response)

    def test_mood_is_trimmed_and_100_chars_allowed(self):
        response = self.post({'mood': '  ' + '가' * 100 + '  '}, INTERPRETATION, PICKS, TEXTS)
        self.assertEqual(response.status_code, 201)

    def test_fills_with_facts_when_commentary_fails(self):
        # 해설·제목만 실패하면 전시는 그대로 열린다 (작품 기본 정보와 분위기 키워드로 채운다)
        response = self.post({'mood': MOOD}, INTERPRETATION, PICKS, OpenAIError('시간 초과'), '죄송합니다')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()['title'], '고요 · 피로 · 침묵')
        self.assertEqual(response.json()['items'][0]['commentary'], 'Oil on canvas')

    # ------------------------------------------------------------
    # 실패
    # ------------------------------------------------------------

    def test_rejects_bad_mood_without_calling_ai(self):
        for data in ({}, {'mood': ''}, {'mood': '   '}, {'mood': '가' * 101}, {'mood': None}):
            response = self.post(data)
            self.assertEqual(response.status_code, 400)
            self.assertIn('mood', response.json())
            self.assertEqual(self.run_llm.call_count, 0)
        self.assertEqual(Exhibition.objects.count(), 0)

    def test_error_response_does_not_echo_mood(self):
        long_mood = MOOD * 10
        response = self.post({'mood': long_mood})
        self.assertEqual(response.status_code, 400)
        self.assertNotIn(MOOD, response.content.decode())

    def test_returns_503_when_ai_fails(self):
        response = self.post({'mood': MOOD}, OpenAIError('시간 초과'), OpenAIError('시간 초과'))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()['demo_exhibition_id'], None)   # 시연용 전시가 아직 없다
        self.assertIn('detail', response.json())
        self.assertEqual(Exhibition.objects.count(), 0)
        # 실패한 호출도 로그에 남는다 (전시가 없으므로 연결은 비어 있다)
        self.assertEqual(list(AiLog.objects.values_list('status', 'exhibition_id')), [('fail', None), ('fail', None)])

    def test_503_guides_to_demo_exhibition(self):
        Exhibition.objects.create(title='보통 전시', mood_keywords=['고요'])
        demo = Exhibition.objects.create(title='시연용 전시', mood_keywords=['고요'], is_demo=True)
        response = self.post({'mood': MOOD}, OpenAIError('시간 초과'), OpenAIError('시간 초과'))
        self.assertEqual(response.json()['demo_exhibition_id'], demo.pk)

    def test_throttles_guest_after_10_requests_a_minute(self):
        codes = [self.post({'mood': ''}).status_code for _ in range(11)]
        self.assertEqual(codes, [400] * 10 + [429])

    def test_only_post_is_allowed(self):
        self.assertEqual(self.client.get(URL).status_code, 405)
