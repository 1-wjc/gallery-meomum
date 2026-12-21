"""urls.py : 관람 신호·관람자 수 API. config/urls.py 에서 /api/v1/ 아래로 연결된다"""

from django.urls import path

from . import views

urlpatterns = [
    path('visits/heartbeat/', views.heartbeat),
    # 주소는 artworks/ 로 시작하지만 heartbeat 와 같은 Visit 모델을 쓰므로 이 앱에 둔다
    path('artworks/<int:artwork_pk>/viewers/', views.viewer_count),
]
