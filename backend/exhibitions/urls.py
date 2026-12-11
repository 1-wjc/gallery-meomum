"""urls.py : 전시 API. config/urls.py 에서 /api/v1/ 아래로 연결된다"""

from django.urls import path

from . import views

urlpatterns = [
    # path('exhibitions/', views.exhibition_create),   # ① 전시 생성 (WBS 3.2)
    path('exhibitions/<int:exhibition_pk>/', views.exhibition_detail),
    path('exhibitions/<int:exhibition_pk>/card/', views.card_create),
]
