"""test_commentary.py : 해설·전시 제목·카드 한 줄 생성 테스트 (GMS 는 부르지 않는다)

    pytest exhibitions/test_commentary.py
"""

import json
import os
from unittest.mock import patch

from django.test import TestCase
from openai import OpenAIError

from artworks.models import Artist, Artwork
from .card_line import DEFAULT_LINE, make_card_line
from .commentary import artwork_facts, write_exhibition_texts
from .models import AiLog, Exhibition

KEYWORDS = ['고요', '피로', '침묵']
MOOD_DESCRIPTION = 'A dim room with a single window.'   # AI 가 만든 분위기 설명 -> 프롬프트에 들어가면 안 된다


def answer(value):
    """run_llm 이 돌려주는 (응답 텍스트, 토큰 수) 모양으로 바꾼다. 예외는 그대로 둔다"""
    if isinstance(value, Exception):
        return value
    return (value if isinstance(value, str) else json.dumps(value, ensure_ascii=False), 100)


class WritingTestCase(TestCase):
    """작품 6점(1번만 작가가 있고, 6번은 정보가 거의 없다)을 만들어 두는 공통 준비"""

    def setUp(self):
        # 클래스에 붙인 patch.dict 는 물려받은 테스트에 적용되지 않는다 -> setUp 에서 켠다
        patcher = patch.dict(os.environ, {'CHAT_MODEL': 'test-chat'})
        patcher.start()
        self.addCleanup(patcher.stop)
        artist = Artist.objects.create(name='Auguste Renoir', display_bio='French, Limoges 1841–1919 Cagnes-sur-Mer')
        self.artworks = [
            Artwork.objects.create(
                source='met', source_id=str(number), title=f'Work {number}', artist=artist if number == 1 else None,
                year='1878', classification='Paintings', medium='Oil on canvas', tags=['Dogs', 'Women'],
                mood_description=MOOD_DESCRIPTION, source_image_url='https://example.com/a.jpg', is_public_domain=True,
            )
            for number in range(1, 6)
        ]
        self.artworks.append(Artwork.objects.create(
            source='met', source_id='6', title='Untitled', source_image_url='https://example.com/a.jpg', is_public_domain=True,
        ))

    def ask(self, function, *answers):
        """LLM 응답을 차례로 돌려주게 하고 function 을 부른다"""
        with patch('exhibitions.ai.run_llm', side_effect=[answer(a) for a in answers]) as self.run_llm:
            return function()

    def prompt(self):
        """마지막 호출에 보낸 프롬프트"""
        return self.run_llm.call_args.args[0]


class ExhibitionTextsTest(WritingTestCase):

    def write(self, *answers, count=6):
        return self.ask(lambda: write_exhibition_texts(self.artworks[:count], KEYWORDS), *answers)

    def texts(self, count=6, title='말이 멎은 자리'):
        return {'title': title, 'commentaries': [[f'{number}번 재료.', f'{number}번 작가.'] for number in range(1, count + 1)]}

    def test_returns_title_and_commentaries_in_order(self):
        result = self.write(self.texts())
        self.assertEqual(result['title'], '말이 멎은 자리')
        # 구절마다 줄바꿈으로 이어 붙인다
        self.assertEqual(result['commentaries'], [f'{number}번 재료.\n{number}번 작가.' for number in range(1, 7)])
        self.assertEqual(self.run_llm.call_count, 1)   # 해설 6개와 제목을 호출 1번으로

    def test_commas_are_normalized(self):
        texts = {**self.texts(), 'commentaries': [['실내、여성、지도를 담은 회화.']] * 6}
        self.assertEqual(self.write(texts)['commentaries'][0], '실내, 여성, 지도를 담은 회화.')

    def test_works_for_five_artworks(self):
        result = self.write(self.texts(count=5), count=5)
        self.assertEqual(len(result['commentaries']), 5)

    def test_prompt_has_only_artwork_and_artist_facts(self):
        self.write(self.texts())
        prompt = self.prompt()
        self.assertIn('제목: Work 1\n작가: Auguste Renoir (French, Limoges 1841–1919 Cagnes-sur-Mer)\n연도: 1878\n분류: Paintings\n기법·재료: Oil on canvas\n주제: Dogs, Women', prompt)
        self.assertIn('<분위기>고요, 피로, 침묵</분위기>', prompt)
        # AI 가 만든 분위기 설명은 해설 근거가 아니다 (NF08)
        self.assertNotIn(MOOD_DESCRIPTION, prompt)

    def test_facts_skip_empty_fields(self):
        self.assertEqual(artwork_facts(self.artworks[5]), '제목: Untitled\n작가: 알려지지 않음')

    def test_log_keeps_prompt_and_texts(self):
        self.write(self.texts())
        log = AiLog.objects.get()
        self.assertEqual((log.feature, log.status, log.model), ('commentary', 'success', 'test-chat'))
        self.assertIn('<작품 6>', log.prompt)   # 입력 원문이 없는 프롬프트라 남긴다
        self.assertTrue(log.response.startswith('말이 멎은 자리\n1번 재료. 1번 작가.'))

    def test_retries_when_format_is_wrong(self):
        wrong = [
            self.texts(count=5),                       # 해설이 하나 모자람
            self.texts(title='치유의 방'),               # 금지어
            self.texts(title='열여섯 글자를 넘기는 아주 긴 전시 제목'),
            {**self.texts(), 'commentaries': [['가' * 201]] * 6},   # 너무 긴 해설
            {**self.texts(), 'commentaries': ['구절 목록이 아니라 글 하나'] * 6},
            {**self.texts(), 'commentaries': [['펜과 갈색 잉크; 펜과 갈색 잉크 테두리선.']] * 6},   # 재료 원문의 덧붙임을 그대로 옮김
            {**self.texts(), 'commentaries': [['하나.', '둘.', '셋.', '넷.']] * 6},   # 구절이 너무 많음
        ]
        for bad in wrong:
            result = self.write(bad, self.texts())
            self.assertEqual(result['title'], '말이 멎은 자리')
            self.assertEqual(self.run_llm.call_count, 2)

    def test_falls_back_to_facts_when_llm_fails(self):
        result = self.write(OpenAIError('시간 초과'), '죄송합니다')
        self.assertEqual(result['title'], '고요 · 피로 · 침묵')
        self.assertEqual(result['commentaries'][0], 'Oil on canvas\nFrench, Limoges 1841–1919 Cagnes-sur-Mer')
        self.assertEqual(result['commentaries'][1], 'Oil on canvas')
        self.assertEqual(result['commentaries'][5], '')   # 정보가 없으면 지어내지 않고 비워 둔다
        self.assertEqual(list(AiLog.objects.values_list('status', flat=True)), ['fail', 'fail'])


class CardLineTest(WritingTestCase):

    def setUp(self):
        super().setUp()
        self.exhibition = Exhibition.objects.create(title='말이 멎은 자리', mood_keywords=KEYWORDS)

    def make(self, *answers):
        return self.ask(lambda: make_card_line(self.exhibition, self.artworks[0]), *answers)

    def test_returns_line_without_period(self):
        self.assertEqual(self.make({'line': ' 강아지 곁에 오늘의 피로를 내려놓는다. '}), '강아지 곁에 오늘의 피로를 내려놓는다')
        prompt = self.prompt()
        self.assertIn('<분위기>고요, 피로, 침묵</분위기>', prompt)
        self.assertIn('제목: Work 1', prompt)
        self.assertNotIn(MOOD_DESCRIPTION, prompt)

    def test_log_is_linked_to_exhibition(self):
        self.make({'line': '강아지 곁에 잠시 머문다'})
        log = AiLog.objects.get()
        self.assertEqual((log.feature, log.status, log.exhibition), ('card_line', 'success', self.exhibition))
        self.assertEqual(log.response, '강아지 곁에 잠시 머문다')

    def test_retries_when_line_is_too_long(self):
        self.assertEqual(self.make({'line': '가' * 31}, {'line': '강아지 곁에 잠시 머문다'}), '강아지 곁에 잠시 머문다')

    def test_falls_back_to_default_line(self):
        self.assertEqual(self.make(OpenAIError('시간 초과'), {'line': '상담이 필요한 하루'}), DEFAULT_LINE)
