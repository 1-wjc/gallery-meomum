from django.contrib import admin

from .models import Reflection, ReflectionLike


@admin.register(Reflection)
class ReflectionAdmin(admin.ModelAdmin):
    """부적절한 감상은 여기서 지운다 (계획서 8장)"""
    list_display = ('id', 'user', 'artwork', 'content', 'created_at')
    search_fields = ('content',)


@admin.register(ReflectionLike)
class ReflectionLikeAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'reflection', 'created_at')
