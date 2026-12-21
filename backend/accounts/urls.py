"""urls.py : 회원 API. config/urls.py 에서 /api/v1/accounts/ 아래로 연결된다"""

from dj_rest_auth.views import LoginView, LogoutView
from django.urls import path
from rest_framework.permissions import IsAuthenticated
from rest_framework.throttling import ScopedRateThrottle

from . import views

# dj-rest-auth 의 urls 를 통째로 include 하지 않는다 -> 비밀번호 재설정·이메일 인증처럼 이메일이 필요한 주소가 함께 열린다
urlpatterns = [
    path('signup/', views.SignupView.as_view()),                                    # ⑥ -> 201 {"key": 토큰}
    path('login/', LoginView.as_view(throttle_classes=[ScopedRateThrottle])),       # ⑦ -> 200 {"key": 토큰}. 요청 횟수 제한
    path('logout/', LogoutView.as_view(permission_classes=[IsAuthenticated])),      # ⑧ 토큰 폐기. 토큰 없이 부르면 401
    path('user/', views.user_detail),                                               # ⑨ 내 정보 / 탈퇴
    path('history/', views.history),                                                # ⑩ 마이페이지 날짜별 관람 기록
]
