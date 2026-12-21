"""views.py : 회원가입·내 정보·회원 탈퇴·마이페이지 API (API 명세 ⑥⑨⑩). 로그인·로그아웃은 dj-rest-auth 뷰를 urls.py 에서 바로 쓴다

    POST   /api/v1/accounts/signup/    회원가입 -> 토큰
    GET    /api/v1/accounts/user/      내 정보
    DELETE /api/v1/accounts/user/      회원 탈퇴
    GET    /api/v1/accounts/history/   마이페이지 날짜별 관람 기록
"""

from dj_rest_auth.registration.views import RegisterView
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle

from .history import build_history
from .serializers import UserSerializer


class SignupView(RegisterView):
    """dj-rest-auth 회원가입에서 세션 로그인만 뺀다 (라이브러리 뷰를 상속하므로 이 뷰만 클래스형)"""
    throttle_classes = [ScopedRateThrottle]   # 요청 횟수 제한 (settings 의 'dj_rest_auth')

    def perform_create(self, serializer):
        # 부모는 가입 직후 세션 로그인까지 해서 쿠키(sessionid 등)를 내려보낸다 -> 토큰만 쓰므로 회원과 토큰만 만든다
        user = serializer.save(self.request)
        Token.objects.create(user=user)
        return user


@api_view(['GET', 'DELETE'])
@permission_classes([IsAuthenticated])
def user_detail(request):
    if request.method == 'GET':
        serializer = UserSerializer(request.user)
        return Response(serializer.data)
    elif request.method == 'DELETE':
        # 회원을 지우면 토큰과 그 회원의 전시·카드·감상·공감도 함께 지워진다 (모델의 on_delete=CASCADE)
        request.user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def history(request):
    if request.method == 'GET':
        # 내 기록만 돌려준다 -> 주소에 회원 번호를 받지 않고 토큰의 회원을 쓴다
        return Response(build_history(request.user))
