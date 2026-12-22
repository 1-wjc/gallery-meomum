"""tests.py : 회원 API (API 명세 ⑥~⑨) 테스트

    python manage.py test accounts
"""

from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient
from rest_framework.throttling import SimpleRateThrottle

from artworks.models import Artwork
from exhibitions.models import Card, Exhibition, ExhibitionItem

User = get_user_model()

PASSWORD = 'meomum-pass-2026'
SIGNUP = {'username': 'wonjun', 'password1': PASSWORD, 'password2': PASSWORD, 'nickname': '원준'}


# 비밀번호 해시를 빠른 것으로 바꿔 테스트 시간을 줄인다 (실제 서비스는 Django 기본 PBKDF2)
@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class AccountApiTest(TestCase):

    def setUp(self):
        cache.clear()   # 요청 횟수 제한 기록은 캐시에 남으므로 테스트마다 비운다
        self.client = APIClient()

    def signup(self, **changes):
        return self.client.post('/api/v1/accounts/signup/', {**SIGNUP, **changes}, format='json')

    def login_as(self, username='wonjun', nickname='원준'):
        """회원을 만들고 그 회원의 토큰을 헤더에 넣는다"""
        user = User.objects.create_user(username=username, password=PASSWORD, nickname=nickname)
        token = Token.objects.create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token.key}')
        return user

    # ------------------------------------------------------------
    # ⑥ 회원가입
    # ------------------------------------------------------------

    def test_signup_returns_token_and_saves_only_what_we_ask(self):
        response = self.signup(email='someone@example.com')   # 이메일을 보내도 받지 않는다
        self.assertEqual(response.status_code, 201)
        user = User.objects.get(username='wonjun')
        self.assertEqual(response.json(), {'key': user.auth_token.key})
        self.assertEqual(user.nickname, '원준')
        self.assertEqual(user.email, '')
        self.assertNotEqual(user.password, PASSWORD)          # 해시로 저장
        self.assertTrue(user.check_password(PASSWORD))
        self.assertFalse(user.is_staff)

    def test_signup_does_not_create_session(self):
        response = self.signup()
        self.assertEqual(list(response.cookies), [])   # 토큰만 쓴다 -> 쿠키를 내려보내지 않는다
        self.assertEqual(Session.objects.count(), 0)

    def test_signup_trims_nickname(self):
        self.signup(nickname='  원준  ')
        self.assertEqual(User.objects.get().nickname, '원준')

    def test_signup_rejects_bad_input(self):
        User.objects.create_user(username='taken', password=PASSWORD)
        cases = {
            'username': {'username': 'taken'},                                 # 중복 아이디
            'non_field_errors': {'password2': PASSWORD + 'x'},                 # 비밀번호 불일치
            'password1': {'password1': '12345678', 'password2': '12345678'},   # 규칙 위반 (숫자만, 흔한 비밀번호)
            'nickname': {'nickname': '   '},                                   # 빈 닉네임
        }
        for field, changes in cases.items():
            response = self.signup(**changes)
            self.assertEqual(response.status_code, 400, field)
            self.assertIn(field, response.json(), field)
        self.assertEqual(self.signup(nickname='가' * 21).status_code, 400)       # 20자 초과
        response = self.signup(password1='wonjun-1', password2='wonjun-1')                             # 아이디와 비슷한 비밀번호
        self.assertEqual(response.status_code, 400)
        self.assertIn('password1', response.json())
        self.assertEqual(self.signup(username='TAKEN').status_code, 400)                               # 대소문자만 다른 아이디
        self.assertEqual(User.objects.count(), 1)

    def test_signup_messages_use_our_tone(self):
        """오류 문구는 칸 아래에 그대로 보이므로 화면 말투(~해요)로 준다"""
        User.objects.create_user(username='taken', password=PASSWORD)
        cases = [
            ({'username': 'taken'}, 'username', ['이미 쓰고 있는 아이디예요.']),
            ({'username': 'TAKEN'}, 'username', ['이미 쓰고 있는 아이디예요.']),
            ({'username': 'a b!'}, 'username', ['아이디에는 글자, 숫자와 @ . + - _ 만 쓸 수 있어요.']),
            ({'password1': 'q7x', 'password2': 'q7x'}, 'password1', ['비밀번호는 8자 이상으로 만들어 주세요.']),
            ({'password1': '12345678', 'password2': '12345678'}, 'password1',
             ['너무 흔한 비밀번호예요. 다른 비밀번호를 써 주세요.', '숫자로만 된 비밀번호는 쓸 수 없어요.']),
            ({'password1': 'wonjun-1', 'password2': 'wonjun-1'}, 'password1', ['아이디와 너무 비슷한 비밀번호예요.']),
            ({'password2': PASSWORD + 'x'}, 'non_field_errors', ['비밀번호가 서로 달라요.']),
            ({'nickname': '   '}, 'nickname', ['닉네임을 적어 주세요.']),
            ({'nickname': '가' * 21}, 'nickname', ['닉네임은 20자까지 쓸 수 있어요.']),
        ]
        for changes, field, messages in cases:
            with self.subTest(changes=changes):
                response = self.signup(**changes)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json(), {field: messages})

    # ------------------------------------------------------------
    # ⑦ 로그인 ⑧ 로그아웃
    # ------------------------------------------------------------

    def test_login_returns_same_token_as_signup(self):
        key = self.signup().json()['key']
        response = self.client.post('/api/v1/accounts/login/', {'username': 'wonjun', 'password': PASSWORD}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'key': key})
        self.assertEqual(len(response.cookies), 0)

    def test_login_rejects_wrong_password_and_unknown_user(self):
        self.signup()
        for data in ({'username': 'wonjun', 'password': 'wrong'}, {'username': 'nobody', 'password': PASSWORD}):
            response = self.client.post('/api/v1/accounts/login/', data, format='json')
            self.assertEqual(response.status_code, 400)
            self.assertNotIn('key', response.json())

    def test_login_and_signup_share_rate_limit(self):
        with patch.dict(SimpleRateThrottle.THROTTLE_RATES, {'dj_rest_auth': '3/min'}):
            codes = [
                self.client.post('/api/v1/accounts/login/', {'username': 'nobody', 'password': 'wrong'}, format='json').status_code
                for _ in range(4)
            ]
            self.assertEqual(codes, [400, 400, 400, 429])
            self.assertEqual(self.signup().status_code, 429)
        self.assertEqual(User.objects.count(), 0)

    def test_logout_deletes_token(self):
        self.login_as()
        self.assertEqual(self.client.post('/api/v1/accounts/logout/').status_code, 200)
        self.assertEqual(Token.objects.count(), 0)
        # 폐기한 토큰으로는 더 들어올 수 없다
        self.assertEqual(self.client.get('/api/v1/accounts/user/').status_code, 401)

    def test_logout_needs_token(self):
        self.assertEqual(self.client.post('/api/v1/accounts/logout/').status_code, 401)
        self.login_as()
        self.assertEqual(self.client.get('/api/v1/accounts/logout/').status_code, 405)   # GET 으로는 로그아웃되지 않는다
        self.assertEqual(Token.objects.count(), 1)

    # ------------------------------------------------------------
    # ⑨ 내 정보·탈퇴
    # ------------------------------------------------------------

    def test_user_detail(self):
        user = self.login_as()
        response = self.client.get('/api/v1/accounts/user/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'id': user.pk, 'username': 'wonjun', 'nickname': '원준'})

    def test_user_detail_needs_valid_token(self):
        self.assertEqual(self.client.get('/api/v1/accounts/user/').status_code, 401)
        self.assertEqual(self.client.delete('/api/v1/accounts/user/').status_code, 401)
        self.client.credentials(HTTP_AUTHORIZATION='Token not-a-real-token')
        self.assertEqual(self.client.get('/api/v1/accounts/user/').status_code, 401)

    def test_withdraw_deletes_only_my_records(self):
        other = User.objects.create_user(username='other', password=PASSWORD)
        me = self.login_as()
        artwork = Artwork.objects.create(source='met', source_id='1', title='작품', source_image_url='https://example.com/a.jpg')
        mine, others, guest = [
            Exhibition.objects.create(user=user, title='전시', mood_keywords=['고요'])
            for user in (me, other, None)
        ]
        for exhibition in (mine, others, guest):
            ExhibitionItem.objects.create(exhibition=exhibition, artwork=artwork, position=1, role='empathy', commentary='해설')
        Card.objects.create(user=me, exhibition=mine, artwork=artwork, line='한 줄')
        Card.objects.create(user=me, exhibition=others, artwork=artwork, line='남의 전시에서 만든 내 카드')
        Card.objects.create(user=other, exhibition=others, artwork=artwork, line='한 줄')

        self.assertEqual(self.client.delete('/api/v1/accounts/user/').status_code, 204)

        self.assertEqual(list(User.objects.all()), [other])
        self.assertEqual(Token.objects.count(), 0)
        self.assertEqual(set(Exhibition.objects.all()), {others, guest})   # 남의 전시·비회원 전시는 남는다
        self.assertEqual(ExhibitionItem.objects.count(), 2)
        self.assertEqual(list(Card.objects.values_list('user', flat=True)), [other.pk])
        self.assertEqual(Artwork.objects.count(), 1)                       # 작품은 지워지지 않는다

    # ------------------------------------------------------------
    # 토큰이 다른 API 에서도 통하는지 (선택 인증: 로그인 상태면 회원 기록)
    # ------------------------------------------------------------

    def test_token_links_card_to_member(self):
        artwork = Artwork.objects.create(source='met', source_id='1', title='작품', source_image_url='https://example.com/a.jpg')
        exhibition = Exhibition.objects.create(title='전시', mood_keywords=['고요'])
        ExhibitionItem.objects.create(exhibition=exhibition, artwork=artwork, position=1, role='empathy', commentary='해설')
        url = f'/api/v1/exhibitions/{exhibition.pk}/card/'

        self.assertEqual(self.client.post(url, {'artwork_id': artwork.pk}, format='json').status_code, 201)   # 비회원
        me = self.login_as()
        self.assertEqual(self.client.post(url, {'artwork_id': artwork.pk}, format='json').status_code, 201)   # 회원
        self.assertEqual(list(Card.objects.order_by('id').values_list('user', flat=True)), [None, me.pk])
