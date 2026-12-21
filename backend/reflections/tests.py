"""tests.py : 감상·공감·감상 모음 API (API 명세 ⑬~⑯) 테스트

    pytest reflections/tests.py
"""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from artworks.models import Artwork
from exhibitions.models import Exhibition, ExhibitionItem
from .models import Reflection, ReflectionLike

User = get_user_model()

FEED_URL = '/api/v1/reflections/'


def artwork_url(artwork):
    return f'/api/v1/artworks/{artwork.pk}/reflections/'


def detail_url(reflection):
    return f'/api/v1/reflections/{reflection.pk}/'


def likes_url(reflection):
    return f'/api/v1/reflections/{reflection.pk}/likes/'


# 비밀번호 해시를 빠른 것으로 바꿔 테스트 시간을 줄인다 (실제 서비스는 Django 기본 PBKDF2)
@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class ReflectionApiTest(TestCase):

    def setUp(self):
        cache.clear()   # 요청 횟수 제한 기록은 캐시에 남으므로 테스트마다 비운다
        self.client = APIClient()
        self.me = User.objects.create_user(username='wonjun', password='pass-1234!', nickname='원준')
        self.other = User.objects.create_user(username='hyunjae', password='pass-1234!', nickname='현재')
        self.artwork, self.second = [
            Artwork.objects.create(
                source='met', source_id=str(number), title=f'작품 {number}', image=f'artworks/{number}.jpg',
                source_image_url='https://example.com/a.jpg', is_public_domain=True,
            )
            for number in range(2)
        ]

    def login(self, user=None):
        """그 회원의 토큰을 헤더에 넣는다. 주지 않으면 나(me)"""
        token, _ = Token.objects.get_or_create(user=user or self.me)
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token.key}')

    def logout(self):
        self.client.credentials()

    def write(self, content='오래 바라보게 된다', artwork=None, user=None, minutes_ago=0):
        """감상을 DB 에 바로 만든다. minutes_ago 로 쓴 시각을 과거로 옮긴다"""
        reflection = Reflection.objects.create(user=user or self.me, artwork=artwork or self.artwork, content=content)
        if minutes_ago:
            Reflection.objects.filter(pk=reflection.pk).update(created_at=timezone.now() - timedelta(minutes=minutes_ago))
        return reflection

    def like(self, reflection, *users):
        for user in users:
            ReflectionLike.objects.create(user=user, reflection=reflection)

    def post(self, data, artwork=None):
        return self.client.post(artwork_url(artwork or self.artwork), data, format='json')

    # ------------------------------------------------------------
    # ⑬ 작품별 감상 목록
    # ------------------------------------------------------------
    def test_list_is_open_and_empty_at_first(self):
        response = self.client.get(artwork_url(self.artwork))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])

    def test_list_shape_for_guest(self):
        reflection = self.write(user=self.other)
        self.like(reflection, self.me)

        item = self.client.get(artwork_url(self.artwork)).json()[0]

        self.assertEqual(set(item), {'id', 'nickname', 'content', 'likes', 'liked', 'is_mine', 'created_at'})
        self.assertEqual(item['id'], reflection.pk)
        self.assertEqual(item['nickname'], '현재')   # 아이디가 아니라 닉네임
        self.assertEqual(item['content'], '오래 바라보게 된다')
        self.assertEqual((item['likes'], item['liked'], item['is_mine']), (1, False, False))

    def test_list_marks_my_reflection_and_my_like(self):
        mine = self.write('내가 쓴 감상', minutes_ago=1)
        liked = self.write('내가 공감한 감상', user=self.other)
        self.like(liked, self.me, self.other)
        self.login()

        by_id = {item['id']: item for item in self.client.get(artwork_url(self.artwork)).json()}

        self.assertEqual((by_id[mine.pk]['is_mine'], by_id[mine.pk]['liked'], by_id[mine.pk]['likes']), (True, False, 0))
        self.assertEqual((by_id[liked.pk]['is_mine'], by_id[liked.pk]['liked'], by_id[liked.pk]['likes']), (False, True, 2))

    def test_list_is_newest_first_and_only_this_artwork(self):
        old = self.write('먼저 쓴 감상', minutes_ago=10)
        new = self.write('나중에 쓴 감상')
        self.write('다른 작품의 감상', artwork=self.second)

        ids = [item['id'] for item in self.client.get(artwork_url(self.artwork)).json()]

        self.assertEqual(ids, [new.pk, old.pk])

    def test_list_does_not_query_per_reflection(self):
        """감상이 늘어도 쿼리 수가 늘지 않는다 (글쓴이·공감 수를 한 번에 가져온다)"""
        for number in range(5):
            self.like(self.write(f'감상 {number}', user=self.other), self.me)
        self.login()

        with self.assertNumQueries(3):   # 토큰 확인 + 작품 + 감상 목록
            self.client.get(artwork_url(self.artwork))

    def test_list_unknown_artwork(self):
        self.assertEqual(self.client.get('/api/v1/artworks/9999/reflections/').status_code, 404)

    # ------------------------------------------------------------
    # ⑬ 감상 작성
    # ------------------------------------------------------------
    def test_create_saves_my_reflection(self):
        self.login()
        response = self.post({'content': '  빛이 오래 남는다  '})

        self.assertEqual(response.status_code, 201)
        reflection = Reflection.objects.get()
        self.assertEqual((reflection.user, reflection.artwork, reflection.exhibition), (self.me, self.artwork, None))
        self.assertEqual(reflection.content, '빛이 오래 남는다')   # 앞뒤 공백은 뺀다
        body = response.json()
        self.assertEqual(body['id'], reflection.pk)
        self.assertEqual((body['nickname'], body['likes'], body['liked'], body['is_mine']), ('원준', 0, False, True))

    def test_create_needs_login(self):
        response = self.post({'content': '감상'})

        self.assertEqual(response.status_code, 401)
        self.assertEqual(Reflection.objects.count(), 0)

    def test_create_checks_length(self):
        self.login()
        self.assertEqual(self.post({'content': '가' * 200}).status_code, 201)   # 200자까지

        for content in ('', '   ', '가' * 201, None):
            with self.subTest(content=content):
                response = self.post({} if content is None else {'content': content})

                self.assertEqual(response.status_code, 400)
                expected = '감상은 200자까지 쓸 수 있어요.' if content and len(content) > 200 else '감상을 적어 주세요.'
                self.assertEqual(response.json(), {'content': [expected]})
        self.assertEqual(Reflection.objects.count(), 1)

    def test_create_unknown_artwork(self):
        self.login()
        response = self.client.post('/api/v1/artworks/9999/reflections/', {'content': '감상'}, format='json')

        self.assertEqual(response.status_code, 404)

    def test_create_links_exhibition_only_when_artwork_hangs_there(self):
        self.login()
        exhibition = Exhibition.objects.create(title='전시', mood_keywords=['고요'])
        ExhibitionItem.objects.create(exhibition=exhibition, artwork=self.artwork, position=1, role='empathy', commentary='해설')

        hung = self.post({'content': '전시에서 남긴 감상', 'exhibition_id': exhibition.pk})
        not_hung = self.post({'content': '걸리지 않은 작품', 'exhibition_id': exhibition.pk}, artwork=self.second)
        missing = self.post({'content': '지워진 전시', 'exhibition_id': 9999})
        empty = self.post({'content': '전시 없이', 'exhibition_id': None})

        self.assertEqual([r.status_code for r in (hung, not_hung, missing, empty)], [201, 201, 201, 201])
        linked = dict(Reflection.objects.values_list('content', 'exhibition'))
        self.assertEqual(linked, {
            '전시에서 남긴 감상': exhibition.pk, '걸리지 않은 작품': None, '지워진 전시': None, '전시 없이': None,
        })

    def test_create_rejects_exhibition_id_that_is_not_a_number(self):
        self.login()
        response = self.post({'content': '감상', 'exhibition_id': 'abc'})

        self.assertEqual(response.status_code, 400)
        self.assertIn('exhibition_id', response.json())

    def test_create_is_rate_limited_but_reading_is_not(self):
        """쓰기는 1분에 30번까지. 같은 주소의 목록 조회는 세지 않는다"""
        self.login()
        statuses = [self.post({'content': f'감상 {number}'}).status_code for number in range(31)]

        self.assertEqual(statuses[:30], [201] * 30)
        self.assertEqual(statuses[30], 429)
        self.assertEqual(Reflection.objects.count(), 30)
        self.assertEqual(self.client.get(artwork_url(self.artwork)).status_code, 200)   # 막힌 뒤에도 읽을 수 있다
        self.logout()
        guest = {self.client.get(artwork_url(self.artwork)).status_code for _ in range(40)}
        self.assertEqual(guest, {200})

    # ------------------------------------------------------------
    # ⑭ 감상 수정·삭제
    # ------------------------------------------------------------
    def test_update_my_reflection(self):
        reflection = self.write('처음 쓴 감상')
        self.like(reflection, self.other)
        an_hour_ago = timezone.now() - timedelta(hours=1)
        Reflection.objects.update(created_at=an_hour_ago, updated_at=an_hour_ago)
        self.login()

        response = self.client.put(detail_url(reflection), {'content': '고쳐 쓴 감상'}, format='json')

        self.assertEqual(response.status_code, 200)
        self.assertEqual((response.json()['content'], response.json()['likes']), ('고쳐 쓴 감상', 1))
        reflection.refresh_from_db()
        self.assertEqual(reflection.content, '고쳐 쓴 감상')
        self.assertEqual(reflection.created_at, an_hour_ago)   # 쓴 시각은 그대로, 고친 시각만 바뀐다
        self.assertGreater(reflection.updated_at, an_hour_ago)

    def test_update_checks_length(self):
        reflection = self.write('처음 쓴 감상')
        self.login()

        for content in ('', '가' * 201):
            with self.subTest(content=content):
                response = self.client.put(detail_url(reflection), {'content': content}, format='json')

                self.assertEqual(response.status_code, 400)
        reflection.refresh_from_db()
        self.assertEqual(reflection.content, '처음 쓴 감상')

    def test_delete_my_reflection_with_its_likes(self):
        reflection = self.write()
        self.like(reflection, self.other)
        self.login()

        self.assertEqual(self.client.delete(detail_url(reflection)).status_code, 204)
        self.assertEqual(Reflection.objects.count(), 0)
        self.assertEqual(ReflectionLike.objects.count(), 0)

    def test_only_writer_can_update_or_delete(self):
        reflection = self.write('남이 쓴 감상', user=self.other)
        self.login()

        update = self.client.put(detail_url(reflection), {'content': '바꿔치기'}, format='json')
        delete = self.client.delete(detail_url(reflection))

        self.assertEqual((update.status_code, delete.status_code), (403, 403))
        reflection.refresh_from_db()
        self.assertEqual(reflection.content, '남이 쓴 감상')

    def test_detail_needs_login_and_existing_reflection(self):
        reflection = self.write()
        self.assertEqual(self.client.put(detail_url(reflection), {'content': '감상'}, format='json').status_code, 401)
        self.assertEqual(self.client.delete(detail_url(reflection)).status_code, 401)

        self.login()
        self.assertEqual(self.client.delete('/api/v1/reflections/9999/').status_code, 404)
        self.assertEqual(Reflection.objects.count(), 1)

    # ------------------------------------------------------------
    # ⑮ 감상 모음
    # ------------------------------------------------------------
    def test_feed_shape(self):
        reflection = self.write(artwork=self.second, user=self.other)

        response = self.client.get(FEED_URL)

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual((body['count'], body['next'], body['previous']), (1, None, None))
        item = body['results'][0]
        self.assertEqual(set(item), {
            'id', 'nickname', 'content', 'likes', 'liked', 'is_mine', 'created_at',
            'artwork_id', 'artwork_title', 'image_url',
        })
        self.assertEqual((item['id'], item['artwork_id'], item['artwork_title']), (reflection.pk, self.second.pk, '작품 1'))
        self.assertEqual(item['image_url'], '/media/artworks/1.jpg')

    def test_feed_hides_image_that_is_not_public_domain(self):
        self.artwork.is_public_domain = False
        self.artwork.save()
        self.write()

        self.assertEqual(self.client.get(FEED_URL).json()['results'][0]['image_url'], '')

    def test_feed_orders_by_recent_or_likes(self):
        popular = self.write('공감이 많은 옛 감상', minutes_ago=30)
        quiet = self.write('공감이 없는 감상', artwork=self.second, minutes_ago=20)
        recent = self.write('방금 쓴 감상', user=self.other)
        self.like(popular, self.me, self.other)
        self.like(recent, self.me)

        def ids(query=''):
            return [item['id'] for item in self.client.get(FEED_URL + query).json()['results']]

        self.assertEqual(ids(), [recent.pk, quiet.pk, popular.pk])                   # 기본은 최근순
        self.assertEqual(ids('?ordering=recent'), [recent.pk, quiet.pk, popular.pk])
        self.assertEqual(ids('?ordering=likes'), [popular.pk, recent.pk, quiet.pk])
        self.assertEqual(ids('?ordering=wrong'), [recent.pk, quiet.pk, popular.pk])  # 모르는 값은 최근순

    def test_feed_shows_my_like(self):
        reflection = self.write(user=self.other)
        self.like(reflection, self.me)
        self.login()

        item = self.client.get(FEED_URL).json()['results'][0]

        self.assertEqual((item['likes'], item['liked'], item['is_mine']), (1, True, False))

    def test_feed_pages_by_twenty(self):
        for number in range(25):
            self.write(f'감상 {number}', minutes_ago=25 - number)

        first = self.client.get(FEED_URL).json()
        second = self.client.get(FEED_URL + '?page=2').json()

        self.assertEqual((first['count'], len(first['results']), len(second['results'])), (25, 20, 5))
        self.assertIn('page=2', first['next'])
        self.assertIsNone(second['next'])
        self.assertEqual(first['results'][0]['content'], '감상 24')   # 가장 최근 글
        self.assertEqual(second['results'][-1]['content'], '감상 0')
        self.assertEqual(self.client.get(FEED_URL + '?page=3').status_code, 404)

    def test_feed_does_not_query_per_reflection(self):
        for number in range(5):
            self.write(f'감상 {number}', artwork=self.second, user=self.other)

        with self.assertNumQueries(2):   # 전체 수 + 감상 목록 (비회원이라 토큰 확인 없음)
            self.client.get(FEED_URL)

    # ------------------------------------------------------------
    # ⑯ 공감
    # ------------------------------------------------------------
    def test_like_and_unlike(self):
        reflection = self.write(user=self.other)
        self.like(reflection, self.other)
        self.login()

        liked = self.client.post(likes_url(reflection))
        self.assertEqual((liked.status_code, liked.json()), (201, {'likes': 2, 'liked': True}))

        unliked = self.client.delete(likes_url(reflection))
        self.assertEqual((unliked.status_code, unliked.json()), (200, {'likes': 1, 'liked': False}))
        self.assertEqual(list(ReflectionLike.objects.values_list('user', flat=True)), [self.other.pk])

    def test_like_only_once(self):
        """같은 감상에 두 번 눌러도 공감은 1개다"""
        reflection = self.write(user=self.other)
        self.login()

        first = self.client.post(likes_url(reflection))
        second = self.client.post(likes_url(reflection))

        self.assertEqual((first.status_code, second.status_code), (201, 200))
        self.assertEqual(second.json(), {'likes': 1, 'liked': True})
        self.assertEqual(ReflectionLike.objects.count(), 1)

    def test_unlike_without_like(self):
        reflection = self.write(user=self.other)
        self.login()

        response = self.client.delete(likes_url(reflection))

        self.assertEqual((response.status_code, response.json()), (200, {'likes': 0, 'liked': False}))

    def test_like_needs_login_and_existing_reflection(self):
        reflection = self.write()
        self.assertEqual(self.client.post(likes_url(reflection)).status_code, 401)
        self.assertEqual(self.client.delete(likes_url(reflection)).status_code, 401)

        self.login()
        self.assertEqual(self.client.post('/api/v1/reflections/9999/likes/').status_code, 404)
        self.assertEqual(ReflectionLike.objects.count(), 0)

    # ------------------------------------------------------------
    # 다른 기록이 지워질 때
    # ------------------------------------------------------------
    def test_withdraw_deletes_my_reflections_and_likes_only(self):
        """탈퇴하면 내 감상과 내가 누른 공감만 지워진다 (F29)"""
        mine = self.write('내 감상')
        others = self.write('남의 감상', user=self.other)
        self.like(mine, self.other)           # 내 감상에 달린 남의 공감 -> 감상과 함께 지워진다
        self.like(others, self.me, self.other)
        self.login()

        self.assertEqual(self.client.delete('/api/v1/accounts/user/').status_code, 204)

        self.assertEqual(list(Reflection.objects.all()), [others])
        self.assertEqual(list(ReflectionLike.objects.values_list('user', 'reflection')), [(self.other.pk, others.pk)])

    def test_reflection_stays_when_exhibition_is_deleted(self):
        """전시가 지워져도(만든 회원의 탈퇴) 다른 사람의 감상은 남는다"""
        exhibition = Exhibition.objects.create(user=self.other, title='전시', mood_keywords=['고요'])
        reflection = Reflection.objects.create(user=self.me, artwork=self.artwork, exhibition=exhibition, content='감상')

        self.other.delete()

        reflection.refresh_from_db()
        self.assertIsNone(reflection.exhibition)
