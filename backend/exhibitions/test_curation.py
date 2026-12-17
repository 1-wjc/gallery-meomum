"""test_curation.py : 마음 해석 -> 검색 -> 재선택 테스트 (GMS 는 부르지 않는다)

    python manage.py test exhibitions.test_curation
"""

import json
import os
from unittest.mock import patch

from django.test import TestCase
from openai import OpenAIError

from artworks.models import Artwork, ArtworkEmbedding
from artworks.search import load_index
from .ai import AiError
from .curation import find_artworks
from .models import AiLog

MOOD = '오늘은 아무 말도 하고 싶지 않다'
INTERPRETATION = {'scene': 'A dim quiet room.', 'valence': 2, 'arousal': 1, 'mood_keywords': ['고요', '피로', '침묵']}


@patch.dict(os.environ, {'EMBED_MODEL': 'test-model', 'CHAT_MODEL': 'test-chat'})
class FindArtworksTest(TestCase):

    def setUp(self):
        load_index.cache_clear()
        self.addCleanup(load_index.cache_clear)
        # 번호가 작을수록 [1, 0] 에 가깝다 -> 유사도 순서는 작품 0, 1, ..., 6
        self.artworks = []
        for number in range(7):
            artwork = Artwork.objects.create(
                source='met', source_id=str(number), title=f'작품 {number}', image='a.jpg',
                source_image_url='https://example.com/a.jpg', is_public_domain=True,
                mood_description=f'Scene {number}.', valence=2, arousal=1,
            )
            ArtworkEmbedding.objects.create(artwork=artwork, model='test-model', vector=[1, number])
            self.artworks.append(artwork)

    def run_find(self, *answers):
        """LLM 응답(dict 는 JSON 으로, 예외는 그대로)을 차례로 돌려주게 하고 find_artworks 를 부른다"""
        effects = [a if isinstance(a, Exception) else (a if isinstance(a, str) else json.dumps(a, ensure_ascii=False), 100) for a in answers]
        with patch('exhibitions.ai.run_llm', side_effect=effects) as self.run_llm, \
                patch('exhibitions.ai.embed_texts', return_value=[[1, 0]]) as self.embed_texts:
            return find_artworks(MOOD)

    def test_returns_picks_in_llm_order(self):
        found = self.run_find(INTERPRETATION, {'picks': [3, 1, 7, 2, 5]})
        self.assertEqual(found['mood_keywords'], ['고요', '피로', '침묵'])
        self.assertEqual(found['candidates'], self.artworks)
        self.assertEqual(found['selected'], [self.artworks[i] for i in (2, 0, 6, 1, 4)])
        # 임베딩하는 것은 입력 원문이 아니라 장면 묘사다
        self.assertEqual(self.embed_texts.call_args.args[0], ['A dim quiet room.'])

    def test_mood_sentence_is_never_stored(self):
        self.run_find(INTERPRETATION, {'picks': [1, 2, 3, 4, 5]})
        self.assertEqual(
            list(AiLog.objects.order_by('id').values_list('feature', 'status', 'response')),
            [('interpret', 'success', '고요, 피로, 침묵'), ('embed', 'success', ''),
             ('select', 'success', ', '.join(str(a.pk) for a in self.artworks[:5]))],
        )
        for log in AiLog.objects.all():
            self.assertIsNone(log.prompt)
            self.assertNotIn(MOOD, log.response)

    def test_mood_sentence_is_not_stored_when_calls_fail(self):
        # 오류 내용이나 잘못된 응답에 원문이 섞여 있어도 남기지 않는다
        with self.assertRaises(AiError):
            self.run_find(OpenAIError(f'bad request: {MOOD}'), f'{MOOD} 라고 하셨군요')
        self.assertEqual(list(AiLog.objects.order_by('id').values_list('status', 'response', 'prompt')),
                         [('fail', 'OpenAIError', None), ('fail', '형식 오류', None)])

    def test_retries_once_on_wrong_format(self):
        copied = {**INTERPRETATION, 'mood_keywords': [MOOD, '피로', '침묵']}   # 키워드에 문장을 그대로 옮겨 적음
        found = self.run_find(copied, INTERPRETATION, {'picks': [1, 2, 3, 4, 5]})
        self.assertEqual(found['mood_keywords'], ['고요', '피로', '침묵'])
        self.assertEqual(self.run_llm.call_count, 3)

    def test_uses_similarity_order_when_selection_fails(self):
        # 번호 중복, 범위 밖 번호
        found = self.run_find(INTERPRETATION, {'picks': [1, 1, 2, 3, 4]}, {'picks': [1, 2, 3, 4, 99]})
        self.assertEqual(found['selected'], self.artworks[:5])
