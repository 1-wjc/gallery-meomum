"""models.py : 회원 모델 (ERD 4-2 의 users)

Django 기본 User 를 상속해 우리 프로젝트의 사용자 모델로 쓴다.
settings.AUTH_USER_MODEL = 'accounts.User' -> 다른 모델은 settings.AUTH_USER_MODEL 로 가리킨다.
"""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """회원 1명. 아이디·비밀번호(해시)는 AbstractUser 에서 물려받고 닉네임만 더한다"""
    # 감상에 보이는 이름. 회원가입 때 받는다 (관리자 계정은 비워 둘 수 있게 blank 허용)
    nickname = models.CharField(max_length=20, blank=True)

    class Meta:
        db_table = 'users'

    def __str__(self):
        return self.nickname or self.username
