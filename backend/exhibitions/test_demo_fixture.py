"""test_demo_fixture.py : 시연용 전시 fixture(fixtures/demo_exhibitions.json)가 제대로 들어가는지 확인한다 (F25)

    pytest exhibitions/test_demo_fixture.py
"""

from unittest.mock import patch

from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase
from openai import OpenAIError
from rest_framework.test import APIClient

from .commentary import BANNED_WORDS, COMMENTARY_MAX, TITLE_MAX
from .models import Exhibition, ExhibitionItem

ROLES = ['empathy', 'empathy', 'transition', 'transition', 'calm', 'calm']


class DemoFixtureTest(TestCase):

    @classmethod
    def setUpTestData(cls):
        # 실제로 받는 순서 그대로: 작품을 먼저 넣고 시연용 전시를 넣는다 (backend/ 에서 실행)
        call_command('loaddata', 'fixtures/artworks.json', 'fixtures/demo_exhibitions.json', verbosity=0)

    def test_three_guest_exhibitions_with_six_works(self):
        demos = Exhibition.objects.filter(is_demo=True)
        self.assertEqual(demos.count(), 3)
        for demo in demos:
            with self.subTest(demo.title):
                self.assertIsNone(demo.user)
                self.assertTrue(1 <= len(demo.title) <= TITLE_MAX)
                self.assertEqual(len(demo.mood_keywords), 3)
                items = list(demo.items.all())
                self.assertEqual([item.position for item in items], [1, 2, 3, 4, 5, 6])
                self.assertEqual([item.role for item in items], ROLES)
                self.assertEqual(len({item.artwork_id for item in items}), 6)

    def test_works_follow_curation_rules(self):
        """전시에 걸 수 있는 작품만 있고, 뒤로 갈수록 어두워지지 않는다 (밝기 4와 5는 같은 높이)"""
        for demo in Exhibition.objects.filter(is_demo=True):
            with self.subTest(demo.title):
                works = [item.artwork for item in demo.items.select_related('artwork')]
                for work in works:
                    self.assertTrue(work.is_public_domain and work.image)
                    self.assertFalse(work.is_sensitive or work.is_nude)
                heights = [min(work.valence, 4) for work in works]
                self.assertEqual(heights, sorted(heights))
                self.assertTrue(all(work.valence >= 4 and work.arousal <= 2 for work in works[4:]))

    def test_commentary_follows_our_rules(self):
        for item in ExhibitionItem.objects.all():
            with self.subTest(item.pk):
                self.assertTrue(1 <= len(item.commentary) <= COMMENTARY_MAX)
                self.assertTrue(1 <= len(item.commentary.split('\n')) <= 3)
                self.assertNotIn(';', item.commentary)
                self.assertFalse(any(word in item.commentary for word in BANNED_WORDS))

    def test_loading_again_does_not_touch_other_exhibitions(self):
        mine = Exhibition.objects.create(title='내 전시', mood_keywords=['고요'])
        call_command('loaddata', 'fixtures/demo_exhibitions.json', verbosity=0)

        mine.refresh_from_db()
        self.assertEqual(mine.title, '내 전시')
        self.assertEqual((Exhibition.objects.count(), ExhibitionItem.objects.count()), (4, 18))

    def test_ai_failure_guides_to_demo_that_opens(self):
        """AI 가 답하지 못하면 시연용 전시 번호를 주고, 그 전시는 실제로 열린다"""
        cache.clear()
        client = APIClient()
        with patch('exhibitions.ai.run_llm', side_effect=OpenAIError('시간 초과')):
            response = client.post('/api/v1/exhibitions/', {'mood': '오늘은 아무 말도 하고 싶지 않다'}, format='json')

        self.assertEqual(response.status_code, 503)
        opened = client.get(f"/api/v1/exhibitions/{response.json()['demo_exhibition_id']}/")
        self.assertEqual(opened.status_code, 200)
        self.assertTrue(all(item['artwork']['image_url'] for item in opened.json()['items']))
