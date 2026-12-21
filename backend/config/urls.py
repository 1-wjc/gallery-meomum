"""urls.py : 프로젝트 전체 URL. API 는 각 앱의 urls.py 에서 /api/v1/ 아래로 연결한다"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/accounts/', include('accounts.urls')),
    path('api/v1/', include('exhibitions.urls')),
    path('api/v1/', include('reflections.urls')),
    path('api/v1/', include('visits.urls')),
    # API 를 만들 때 아래 줄의 주석을 풀고 앱에 urls.py 를 만든다
    # path('api/v1/', include('artworks.urls')),
]

# 개발 중에는 Django 가 /media/ 의 작품 이미지를 직접 제공한다
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
