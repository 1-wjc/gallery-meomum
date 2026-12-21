"""test_fixture.py : 커뮤니티 샘플 fixture(fixtures/community.json)가 제대로 들어가는지 확인한다

    pytest reflections/test_fixture.py
"""

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db.models import F
from django.test import TestCase
from rest_framework.test import APIClient

from .models import Reflection, ReflectionLike

User = get_user_model()

BANNED_WORDS = ('치유', '상담')   # 화면 문구에 쓰지 않는 말 (NF13)


class CommunityFixtureTest(TestCase):

    @classmethod
    def setUpTestData(cls):
        # 실제로 받는 순서 그대로: 작품을 먼저 넣고 커뮤니티 샘플을 넣는다 (backend/ 에서 실행)
        call_command('loaddata', 'fixtures/artworks.json', 'fixtures/community.json', verbosity=0)

    def test_counts(self):
        self.assertEqual(User.objects.count(), 6)
        self.assertEqual(Reflection.objects.count(), 30)
        self.assertEqual(ReflectionLike.objects.count(), 80)

    def test_loading_again_does_not_duplicate(self):
        """다시 넣어도 회원·감상·공감이 늘지 않는다 (회원은 아이디, 감상·공감은 번호가 같으면 덮어쓴다)"""
        call_command('loaddata', 'fixtures/community.json', verbosity=0)

        self.assertEqual(User.objects.count(), 6)
        self.assertEqual(Reflection.objects.count(), 30)
        self.assertEqual(ReflectionLike.objects.count(), 80)

    def test_does_not_overwrite_existing_member(self):
        """먼저 가입한 회원이 있어도 그 회원을 덮어쓰지 않는다 (fixture 의 회원에는 번호가 없다)"""
        mine = User.objects.create_user(username='wonjun', password='pass-1234!', nickname='원준')
        call_command('loaddata', 'fixtures/community.json', verbosity=0)

        mine.refresh_from_db()
        self.assertEqual((mine.username, mine.nickname), ('wonjun', '원준'))
        self.assertEqual(User.objects.count(), 7)

    def test_reflections_follow_our_rules(self):
        for reflection in Reflection.objects.select_related('user', 'artwork'):
            with self.subTest(reflection.pk):
                self.assertTrue(1 <= len(reflection.content) <= 200)
                self.assertFalse(any(word in reflection.content for word in BANNED_WORDS))
                self.assertTrue(reflection.user.nickname)
                self.assertTrue(reflection.artwork.is_public_domain)   # 화면에 보일 수 있는 작품에만 단다

    def test_nobody_likes_own_reflection(self):
        own = ReflectionLike.objects.filter(user=F('reflection__user'))
        self.assertEqual(own.count(), 0)

    def test_sample_members_cannot_log_in(self):
        """샘플 회원은 비밀번호가 없어 누구도 그 계정으로 로그인할 수 없다"""
        self.assertFalse(any(user.has_usable_password() for user in User.objects.all()))
        self.assertFalse(User.objects.filter(is_staff=True).exists())
        response = APIClient().post(
            '/api/v1/accounts/login/',
            {'username': 'sample01', 'password': '!sample-account-cannot-log-in'},
            format='json',
        )
        self.assertEqual(response.status_code, 400)

    def test_feed_has_two_pages(self):
        """감상 모음에서 쪽 넘기기와 공감순을 시연할 수 있다"""
        client = APIClient()
        first = client.get('/api/v1/reflections/?ordering=likes').json()

        self.assertEqual((first['count'], len(first['results'])), (30, 20))
        self.assertIsNotNone(first['next'])
        likes = [item['likes'] for item in first['results']]
        self.assertEqual(likes, sorted(likes, reverse=True))
        self.assertTrue(all(item['image_url'] for item in first['results']))
