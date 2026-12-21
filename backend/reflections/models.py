"""models.py : 작품별 감상·공감 모델 (ERD 4-2 의 reflections, reflection_likes)"""

from django.conf import settings
from django.db import models


class Reflection(models.Model):
    """회원이 작품 1점에 남긴 감상. 모두에게 공개된다"""
    # 탈퇴하면 그 회원의 감상도 함께 삭제
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reflections')
    artwork = models.ForeignKey('artworks.Artwork', on_delete=models.CASCADE, related_name='reflections')
    # 어느 전시에서 남겼는지. 작품 상세에서 바로 쓰면 비어 있다
    # 전시가 지워져도(전시를 만든 회원의 탈퇴) 다른 사람의 감상은 남긴다 -> SET_NULL
    exhibition = models.ForeignKey(
        'exhibitions.Exhibition', on_delete=models.SET_NULL, null=True, blank=True, related_name='reflections',
    )
    content = models.CharField(max_length=200)   # 1~200자
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'reflections'

    def __str__(self):
        return f'{self.user_id} -> {self.artwork_id}: {self.content[:20]}'


class ReflectionLike(models.Model):
    """감상 1개에 회원 1명이 누른 공감"""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reflection_likes')
    # related_name='likes' -> reflection.likes.count() 로 공감 수를 센다
    reflection = models.ForeignKey(Reflection, on_delete=models.CASCADE, related_name='likes')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'reflection_likes'
        constraints = [
            # 감상 하나에 한 번만 공감할 수 있다
            models.UniqueConstraint(fields=['user', 'reflection'], name='unique_reflection_like'),
        ]

    def __str__(self):
        return f'{self.user_id} -> {self.reflection_id}'
