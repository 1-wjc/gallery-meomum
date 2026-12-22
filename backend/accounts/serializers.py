"""serializers.py : 회원가입 요청과 내 정보 응답 (API 명세 ⑥⑨)

    SignupSerializer    {"username", "password1", "password2", "nickname"} 를 검사하고 회원을 만든다
    UserSerializer(user).data   -> {'id': 3, 'username': '...', 'nickname': '...'}
"""

from dj_rest_auth.registration.serializers import RegisterSerializer
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

User = get_user_model()

# 비밀번호 규칙 위반 -> 화면 말투의 안내. Django 기본 문구('~입니다') 대신 칸 아래에 그대로 보인다
PASSWORD_MESSAGES = {
    'password_too_short': '비밀번호는 8자 이상으로 만들어 주세요.',
    'password_too_similar': '아이디와 너무 비슷한 비밀번호예요.',
    'password_too_common': '너무 흔한 비밀번호예요. 다른 비밀번호를 써 주세요.',
    'password_entirely_numeric': '숫자로만 된 비밀번호는 쓸 수 없어요.',
}


def check_password(password, user=None):
    """비밀번호가 규칙(settings 의 AUTH_PASSWORD_VALIDATORS)에 맞는지 보고, 어긋나면 화면 말투의 안내로 400 을 낸다"""
    try:
        validate_password(password, user)
    except DjangoValidationError as err:
        # 모르는 규칙이면 원래 문구를 쓴다 -> 규칙을 더해도 안내가 비지 않는다
        raise serializers.ValidationError([PASSWORD_MESSAGES.get(e.code, e.messages[0]) for e in err.error_list])


class SignupSerializer(RegisterSerializer):
    """dj-rest-auth 회원가입에 닉네임을 더하고 이메일을 뺀다. 오류 문구는 화면 말투(~해요)로 바꾼다"""
    email = None   # 부모의 이메일 칸을 없앤다 -> 보내도 받지 않고 저장하지 않는다 (NF14)
    # 감상에 보이는 이름. 앞뒤 공백은 잘라 내고, 비어 있으면 400
    nickname = serializers.CharField(max_length=20, error_messages={
        'required': '닉네임을 적어 주세요.',
        'null': '닉네임을 적어 주세요.',
        'blank': '닉네임을 적어 주세요.',
        'max_length': '닉네임은 20자까지 쓸 수 있어요.',
    })

    def validate_username(self, username):
        try:
            return super().validate_username(username)
        except DjangoValidationError as err:
            # 글자 규칙 위반은 코드가 'invalid', 그 밖에는 이미 있는 아이디
            invalid = any(e.code == 'invalid' for e in err.error_list)
            raise serializers.ValidationError(
                '아이디에는 글자, 숫자와 @ . + - _ 만 쓸 수 있어요.' if invalid else '이미 쓰고 있는 아이디예요.'
            )

    def validate_password1(self, password):
        check_password(password)
        return password

    def validate(self, data):
        if data['password1'] != data['password2']:
            raise serializers.ValidationError('비밀번호가 서로 달라요.')
        # 아이디와 비슷한 비밀번호는 아이디를 알아야 검사할 수 있다 -> 칸별 검사가 끝난 여기서 한다
        try:
            check_password(data['password1'], User(username=data['username']))
        except serializers.ValidationError as err:
            raise serializers.ValidationError({'password1': err.detail})
        return data

    def save(self, request):
        # 부모의 save 는 allauth 의 이메일 주소 처리까지 하며 세션을 만든다 -> 이메일을 받지 않으므로 회원만 만든다
        data = self.validated_data
        return User.objects.create_user(username=data['username'], password=data['password1'], nickname=data['nickname'])


class UserSerializer(serializers.ModelSerializer):
    """내 정보. 비밀번호 해시 같은 다른 칸은 내보내지 않는다"""

    class Meta:
        model = User
        fields = ('id', 'username', 'nickname',)
