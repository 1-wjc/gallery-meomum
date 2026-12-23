"""test_history.py : 마이페이지 관람 기록 API (API 명세 ⑩) 테스트

    pytest accounts/test_history.py
"""

from datetime import datetime
from zoneinfo import ZoneInfo

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from artworks.models import Artwork
from exhibitions.models import Card, Exhibition, ExhibitionItem
from reflections.models import Reflection, ReflectionLike

User = get_user_model()

URL = '/api/v1/accounts/history/'
SEOUL = ZoneInfo('Asia/Seoul')


def at(day, hour=12, minute=0):
    """2026년 12월 day일 hour시(서울 시각)를 돌려준다"""
    return datetime(2026, 12, day, hour, minute, tzinfo=SEOUL)


# 비밀번호 해시를 빠른 것으로 바꿔 테스트 시간을 줄인다 (실제 서비스는 Django 기본 PBKDF2)
@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class HistoryApiTest(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.me = User.objects.create_user(username='wonjun', password='pass-1234!', nickname='원준')
        self.other = User.objects.create_user(username='hyunjae', password='pass-1234!', nickname='현재')
        self.artworks = [
            Artwork.objects.create(
                source='met', source_id=str(number), title=f'작품 {number}', image=f'artworks/{number}.jpg',
                source_image_url='https://example.com/a.jpg', is_public_domain=True,
            )
            for number in range(6)
        ]
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {Token.objects.create(user=self.me).key}')

    def exhibition(self, when, user='me', title='말이 멎은 자리', artworks=None):
        """작품을 순서대로 건 전시를 그 시각에 만든 것으로 한다. user 를 주지 않으면 내 전시"""
        exhibition = Exhibition.objects.create(
            user=self.me if user == 'me' else user, title=title, mood_keywords=['고요', '피로', '침묵'],
        )
        Exhibition.objects.filter(pk=exhibition.pk).update(created_at=when)
        for position, artwork in enumerate(artworks or self.artworks, 1):
            ExhibitionItem.objects.create(
                exhibition=exhibition, artwork=artwork, position=position, role='empathy', commentary='해설',
            )
        return exhibition

    def card(self, exhibition, when, artwork=None, line='오늘, 이 작품 앞에 잠시 머물렀다', user=None):
        card = Card.objects.create(
            user=user or self.me, exhibition=exhibition, artwork=artwork or self.artworks[0], line=line,
        )
        Card.objects.filter(pk=card.pk).update(created_at=when)
        return card

    def reflection(self, when, content='오래 바라보게 된다', artwork=None, user=None):
        reflection = Reflection.objects.create(user=user or self.me, artwork=artwork or self.artworks[0], content=content)
        Reflection.objects.filter(pk=reflection.pk).update(created_at=when)
        return reflection

    def history(self):
        response = self.client.get(URL)
        self.assertEqual(response.status_code, 200)
        return response.json()

    # ------------------------------------------------------------
    # 응답 모양
    # ------------------------------------------------------------
    def test_empty_for_new_member(self):
        self.assertEqual(self.history(), [])

    def test_day_shape(self):
        exhibition = self.exhibition(at(21, 10))
        self.card(exhibition, at(21, 11), artwork=self.artworks[2], line='밀밭에 오래 서 있었다')
        reflection = self.reflection(at(21, 12), artwork=self.artworks[2])
        ReflectionLike.objects.create(user=self.other, reflection=reflection)

        self.assertEqual(self.history(), [{
            'date': '2026-12-21',
            'exhibitions': [{
                'id': exhibition.pk,
                'title': '말이 멎은 자리',
                'mood_keywords': ['고요', '피로', '침묵'],
                'thumbnails': [f'/media/artworks/{number}.jpg' for number in range(6)],   # 걸린 순서대로
                'card': {
                    'artwork_id': self.artworks[2].pk,
                    'artwork_title': '작품 2',
                    'image_url': '/media/artworks/2.jpg',
                    'line': '밀밭에 오래 서 있었다',
                },
            }],
            'reflections': [{
                'id': reflection.pk,
                'artwork_id': self.artworks[2].pk,
                'artwork_title': '작품 2',
                'image_url': '/media/artworks/2.jpg',
                'content': '오래 바라보게 된다',
                'likes': 1,
            }],
        }])

    def test_card_hides_image_we_cannot_show(self):
        self.artworks[0].is_public_domain = False
        self.artworks[0].save()
        self.card(self.exhibition(at(21, 10)), at(21, 11))

        self.assertEqual(self.history()[0]['exhibitions'][0]['card']['image_url'], '')

    def test_reflection_hides_image_we_cannot_show(self):
        self.artworks[0].is_public_domain = False
        self.artworks[0].save()
        self.reflection(at(21))

        self.assertEqual(self.history()[0]['reflections'][0]['image_url'], '')

    def test_exhibition_without_card(self):
        self.exhibition(at(21))

        self.assertIsNone(self.history()[0]['exhibitions'][0]['card'])

    def test_thumbnails_skip_images_we_cannot_show(self):
        self.artworks[1].is_public_domain = False
        self.artworks[1].save()
        self.exhibition(at(21), artworks=self.artworks[:3])

        thumbnails = self.history()[0]['exhibitions'][0]['thumbnails']

        self.assertEqual(thumbnails, ['/media/artworks/0.jpg', '/media/artworks/2.jpg'])

    # ------------------------------------------------------------
    # 날짜별 묶기
    # ------------------------------------------------------------
    def test_groups_by_date_newest_first(self):
        old = self.exhibition(at(18), title='지난 전시')
        new = self.exhibition(at(21, 9), title='오늘 아침 전시')
        newer = self.exhibition(at(21, 20), title='오늘 저녁 전시')
        self.reflection(at(19), '혼자 남긴 감상')        # 전시를 만들지 않은 날에도 감상만으로 하루가 생긴다
        self.reflection(at(21, 10), '아침 감상')
        self.reflection(at(21, 21), '저녁 감상')

        history = self.history()

        self.assertEqual([day['date'] for day in history], ['2026-12-21', '2026-12-19', '2026-12-18'])
        self.assertEqual([e['id'] for e in history[0]['exhibitions']], [newer.pk, new.pk])
        self.assertEqual([r['content'] for r in history[0]['reflections']], ['저녁 감상', '아침 감상'])
        self.assertEqual((history[1]['exhibitions'], len(history[1]['reflections'])), ([], 1))
        self.assertEqual(([e['id'] for e in history[2]['exhibitions']], history[2]['reflections']), ([old.pk], []))

    def test_groups_by_seoul_date_not_utc(self):
        """밤 12시 앞뒤의 기록은 서울 날짜로 나눈다 (DB 에는 UTC 로 저장되어 둘 다 12월 20일이다)"""
        self.exhibition(at(20, 23, 30), title='자정 전')
        self.exhibition(at(21, 0, 30), title='자정 뒤')

        history = self.history()

        self.assertEqual([(day['date'], day['exhibitions'][0]['title']) for day in history], [
            ('2026-12-21', '자정 뒤'), ('2026-12-20', '자정 전'),
        ])

    # ------------------------------------------------------------
    # 카드
    # ------------------------------------------------------------
    def test_latest_card_wins(self):
        exhibition = self.exhibition(at(21, 10))
        self.card(exhibition, at(21, 11), artwork=self.artworks[1], line='처음 고른 한 점')
        self.card(exhibition, at(21, 12), artwork=self.artworks[4], line='다시 고른 한 점')

        entries = self.history()[0]['exhibitions']

        self.assertEqual(len(entries), 1)   # 카드를 두 번 만들어도 전시는 한 번만 나온다
        self.assertEqual((entries[0]['card']['artwork_id'], entries[0]['card']['line']), (self.artworks[4].pk, '다시 고른 한 점'))

    def test_card_made_at_someone_elses_exhibition(self):
        """시연용 전시처럼 남이 만든 전시에서 만든 카드도 카드를 만든 날의 기록으로 모인다"""
        demo = self.exhibition(at(15), user=None, title='시연용 전시')
        self.card(demo, at(21, 15), line='남의 전시에서 고른 한 점')

        history = self.history()

        self.assertEqual([day['date'] for day in history], ['2026-12-21'])   # 전시를 만든 15일이 아니다
        entry = history[0]['exhibitions'][0]
        self.assertEqual((entry['id'], entry['title'], entry['card']['line']), (demo.pk, '시연용 전시', '남의 전시에서 고른 한 점'))
        self.assertEqual(len(entry['thumbnails']), 6)

    # ------------------------------------------------------------
    # 내 기록만
    # ------------------------------------------------------------
    def test_only_my_records(self):
        others = self.exhibition(at(21), user=self.other, title='남의 전시')
        guest = self.exhibition(at(21), user=None, title='비회원 전시')
        self.card(others, at(21), user=self.other)
        self.reflection(at(21), '남의 감상', user=self.other)
        mine = self.exhibition(at(21), title='내 전시')
        self.card(mine, at(21), user=self.other, line='내 전시에서 남이 만든 카드')

        history = self.history()

        self.assertEqual(len(history), 1)
        self.assertEqual([e['title'] for e in history[0]['exhibitions']], ['내 전시'])
        self.assertIsNone(history[0]['exhibitions'][0]['card'])   # 남이 만든 카드는 내 오늘의 한 점이 아니다
        self.assertEqual(history[0]['reflections'], [])
        self.assertNotIn(guest.pk, [e['id'] for e in history[0]['exhibitions']])

    def test_needs_login(self):
        self.client.credentials()

        self.assertEqual(self.client.get(URL).status_code, 401)

    def test_does_not_show_who_i_am_or_what_i_typed(self):
        """응답에는 회원 정보나 마음 입력 원문이 들어갈 자리가 없다 (US5)"""
        self.exhibition(at(21))

        entry = self.history()[0]['exhibitions'][0]

        self.assertEqual(set(entry), {'id', 'title', 'mood_keywords', 'thumbnails', 'card'})

    def test_does_not_query_per_record(self):
        """기록이 늘어도 쿼리 수가 늘지 않는다"""
        for day in range(10, 20):
            exhibition = self.exhibition(at(day))
            self.card(exhibition, at(day, 13))
            self.reflection(at(day, 14))

        # 토큰 확인 + 카드 + 전시 + 전시 작품 + 작품 + 감상
        with self.assertNumQueries(6):
            self.client.get(URL)
