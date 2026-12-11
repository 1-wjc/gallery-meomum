"""settings.py : 갤러리 머묾 Django 설정

비밀값(SECRET_KEY, GMS_KEY)은 backend/.env 에서 읽는다.
.env 가 없으면 .env.example 을 복사해 만든다.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# settings.py 의 두 단계 위 -> backend/ 폴더
BASE_DIR = Path(__file__).resolve().parent.parent

# backend/.env 를 읽어 os.environ 에 넣는다
load_dotenv(BASE_DIR / '.env')


# ------------------------------------------------------------
# 보안
# ------------------------------------------------------------

# .env 에 없으면 개발용 값으로 실행은 되게 한다 (배포 때는 반드시 .env 에 둘 것)
SECRET_KEY = os.getenv('SECRET_KEY', 'django-insecure-dev-only-change-me')

# .env 의 DEBUG=False 일 때만 끈다
DEBUG = os.getenv('DEBUG', 'True') == 'True'

ALLOWED_HOSTS = ['127.0.0.1', 'localhost']


# ------------------------------------------------------------
# 앱 (우리 앱 -> 서드파티 -> Django 기본 앱)
# ------------------------------------------------------------

INSTALLED_APPS = [
    'accounts',
    'artworks',
    'exhibitions',
    'visits',
    'rest_framework',
    'corsheaders',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',   # CommonMiddleware 보다 위에 있어야 한다
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'


# ------------------------------------------------------------
# DB
# ------------------------------------------------------------

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# 회원 모델 -> 첫 migrate 전에 정해야 한다 (나중에 바꾸기 매우 어렵다)
AUTH_USER_MODEL = 'accounts.User'


# ------------------------------------------------------------
# 비밀번호 검증 (admin 계정용)
# ------------------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]


# ------------------------------------------------------------
# 언어·시간
# ------------------------------------------------------------

LANGUAGE_CODE = 'ko-kr'
TIME_ZONE = 'Asia/Seoul'
USE_I18N = True
USE_TZ = True   # DB 에는 UTC 로 저장하고, 보여 줄 때 서울 시간으로 바꾼다


# ------------------------------------------------------------
# 정적 파일·미디어 (작품 이미지)
# ------------------------------------------------------------

STATIC_URL = 'static/'

# 축소한 작품 이미지를 /media/artworks/345.jpg 처럼 제공한다
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'


# ------------------------------------------------------------
# DRF·CORS
# ------------------------------------------------------------

REST_FRAMEWORK = {
    'DEFAULT_THROTTLE_RATES': {
        'anon': '10/min',   # 전시 생성(LLM 7회 호출) 남용 방지. 뷰에서 throttle_classes 로 켠다
    },
}

# Vite 개발 서버에서 오는 요청만 허용
CORS_ALLOWED_ORIGINS = [
    'http://127.0.0.1:5173',
    'http://localhost:5173',
]
