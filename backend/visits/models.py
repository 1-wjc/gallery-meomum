"""models.py : 관람자 수 계산용 모델 (ERD 4-2 의 visits)"""

from django.db import models


class Visit(models.Model):
    """방문자 1명이 지금 머무는 작품. heartbeat 마다 같은 행을 고쳐 쓴다 (관람 기록은 남기지 않음)"""
    client_id = models.UUIDField(unique=True)   # 브라우저가 만든 임의 값. 1명당 1행
    exhibition = models.ForeignKey('exhibitions.Exhibition', on_delete=models.CASCADE)
    artwork = models.ForeignKey('artworks.Artwork', on_delete=models.CASCADE)   # 지금 머무는 작품
    last_seen_at = models.DateTimeField(auto_now=True)   # 저장할 때마다 지금 시각으로 바뀐다

    class Meta:
        db_table = 'visits'

    def __str__(self):
        return f'{self.client_id} -> {self.artwork_id}'
