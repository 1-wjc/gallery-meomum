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
    'reflections',
    'visits',
    'rest_framework',
    'rest_framework.authtoken',   # 로그인 토큰
    'dj_rest_auth',
    'dj_rest_auth.registration',
    'allauth',                    # dj-rest-auth 회원가입이 쓴다
    'allauth.account',
    'allauth.socialaccount',      # 소셜 로그인은 쓰지 않지만 dj_rest_auth.registration 이 불러온다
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
    'allauth.account.middleware.AccountMiddleware',   # allauth 가 요구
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
        # 트랜잭션을 처음부터 쓰기로 시작한다 -> 여러 요청이 동시에 써도 차례를 기다린다
        # 기본값(읽기로 시작)은 읽은 뒤 쓰려는 순간 다른 쓰기가 있으면 기다리지 않고 'database is locked' 로 실패한다
        'OPTIONS': {'transaction_mode': 'IMMEDIATE'},
    }
}

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# 회원 모델 -> 첫 migrate 전에 정해야 한다 (나중에 바꾸기 매우 어렵다)
AUTH_USER_MODEL = 'accounts.User'


# ------------------------------------------------------------
# 비밀번호 검증 (회원가입·admin 계정)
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
    # 요청의 'Authorization: Token <key>' 헤더로 회원을 알아본다. 세션·쿠키 인증은 쓰지 않는다
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.AllowAny',   # 뷰마다 필요한 권한을 따로 건다
    ],
    'DEFAULT_THROTTLE_RATES': {
        'dj_rest_auth': '60/min',   # 로그인·회원가입: 비밀번호를 마구 넣어 보는 요청을 막는다 (같은 IP 기준)
        # 전시 생성(LLM 3회)·카드 만들기(LLM 1회) 남용 방지. 뷰에서 throttle_classes 로 켠다
        'anon': '10/min',   # 비회원: 같은 IP 기준
        'user': '30/min',   # 회원: 회원마다. 감상 쓰기도 여기에 합쳐서 센다
    },
}

# 회원 (dj-rest-auth + allauth 65): 아이디·비밀번호·닉네임만 받는다. 이메일은 받지 않는다 (NF14)
REST_AUTH = {
    'REGISTER_SERIALIZER': 'accounts.serializers.SignupSerializer',
    'SESSION_LOGIN': False,   # 토큰만 쓴다 -> 로그인해도 세션을 만들지 않는다
}
ACCOUNT_LOGIN_METHODS = {'username'}
ACCOUNT_SIGNUP_FIELDS = ['username*', 'password1*', 'password2*']
ACCOUNT_EMAIL_VERIFICATION = 'none'

# Vite 개발 서버에서 오는 요청만 허용
CORS_ALLOWED_ORIGINS = [
    'http://127.0.0.1:5173',
    'http://localhost:5173',
]
