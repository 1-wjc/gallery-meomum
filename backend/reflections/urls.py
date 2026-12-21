"""urls.py : 감상·공감·감상 모음 API. config/urls.py 에서 /api/v1/ 아래로 연결된다"""

from django.urls import path

from . import views

urlpatterns = [
    path('artworks/<int:artwork_pk>/reflections/', views.artwork_reflections),
    path('reflections/', views.reflection_list),
    path('reflections/<int:reflection_pk>/', views.reflection_detail),
    path('reflections/<int:reflection_pk>/likes/', views.reflection_likes),
]
