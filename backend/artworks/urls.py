"""urls.py : 작품 상세·닮은 작품 API. config/urls.py 에서 /api/v1/ 아래로 연결된다

작품 주소 아래의 감상(artworks/{id}/reflections/)은 reflections 앱, 관람자 수(artworks/{id}/viewers/)는 visits 앱에 있다.
"""

from django.urls import path

from . import views

urlpatterns = [
    path('artworks/<int:artwork_pk>/', views.artwork_detail),
    path('artworks/<int:artwork_pk>/similar/', views.artwork_similar),
]
