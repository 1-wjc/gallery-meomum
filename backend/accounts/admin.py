from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """기본 회원 관리 화면에 닉네임만 더한다"""
    list_display = ('id', 'username', 'nickname', 'is_staff', 'date_joined')
    fieldsets = UserAdmin.fieldsets + (('추가 정보', {'fields': ('nickname',)}),)
