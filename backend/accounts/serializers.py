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


class SignupSerializer(RegisterSerializer):
    """dj-rest-auth 회원가입에 닉네임을 더하고 이메일을 뺀다. 아이디 중복·비밀번호 규칙·두 칸 일치는 부모가 검사한다"""
    email = None   # 부모의 이메일 칸을 없앤다 -> 보내도 받지 않고 저장하지 않는다 (NF14)
    nickname = serializers.CharField(max_length=20)   # 감상에 보이는 이름. 앞뒤 공백은 잘라 내고, 비어 있으면 400

    def validate(self, data):
        data = super().validate(data)
        # 아이디와 비슷한 비밀번호는 아이디를 알아야 검사할 수 있다 -> 칸별 검사가 끝난 여기서 한다
        try:
            validate_password(data['password1'], User(username=data['username']))
        except DjangoValidationError as err:
            raise serializers.ValidationError({'password1': err.messages})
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
