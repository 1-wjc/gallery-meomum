"""models.py : 전시·전시 작품·카드·AI 호출 로그 모델 (ERD 4-2 의 exhibitions, exhibition_items, cards, ai_logs)"""

from django.conf import settings
from django.db import models


class Exhibition(models.Model):
    """마음 입력 1번으로 만들어진 전시 1개"""
    # 로그인 상태로 만들면 회원 기록 (마이페이지). 비회원 전시는 비어 있다. 탈퇴하면 함께 삭제
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True, related_name='exhibitions')
    title = models.CharField(max_length=100)   # LLM 이 지은 전시 제목
    mood_keywords = models.JSONField()          # ['고요', '피로', '침묵']. 입력 원문은 저장하지 않는다
    is_demo = models.BooleanField(default=False)   # 시연용 전시 (AI 장애 대비)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'exhibitions'

    def __str__(self):
        return f'[{self.pk}] {self.title}'


class ExhibitionItem(models.Model):
    """전시 벽에 걸린 작품 1점과 해설. 전시 1개에 6줄"""

    class Role(models.TextChoices):
        EMPATHY = 'empathy', '공감'          # 1~2번째
        TRANSITION = 'transition', '전환'    # 3~4번째
        CALM = 'calm', '평온'                # 5~6번째

    # related_name='items' -> exhibition.items.all() 로 6점을 꺼낸다
    exhibition = models.ForeignKey(Exhibition, on_delete=models.CASCADE, related_name='items')
    artwork = models.ForeignKey('artworks.Artwork', on_delete=models.CASCADE)
    position = models.PositiveSmallIntegerField()   # 1~6, 벽에 걸리는 순서
    role = models.CharField(max_length=20, choices=Role.choices)
    commentary = models.TextField()   # 해설: 사실만 적은 짧은 구절 1~3개

    class Meta:
        db_table = 'exhibition_items'
        ordering = ['position']
        constraints = [
            # 한 전시에 같은 순서 번호가 두 번 나오지 않게 한다
            models.UniqueConstraint(fields=['exhibition', 'position'], name='unique_item_position'),
        ]

    def __str__(self):
        return f'{self.exhibition_id}-{self.position} {self.role}'


class Card(models.Model):
    """오늘의 한 점 카드"""
    # 로그인 상태로 만들면 회원 기록 (마이페이지). 비회원 카드는 비어 있다. 탈퇴하면 함께 삭제
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True, related_name='cards')
    exhibition = models.ForeignKey(Exhibition, on_delete=models.CASCADE, related_name='cards')
    artwork = models.ForeignKey('artworks.Artwork', on_delete=models.CASCADE)   # 전시 작품 6점 중 1점
    line = models.CharField(max_length=100)   # LLM 이 만든 카드 한 줄
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'cards'

    def __str__(self):
        return f'[{self.pk}] {self.line}'


class AiLog(models.Model):
    """AI 호출 1번의 기록 (운영용: 비용·응답 시간·실패율 확인)"""

    class Feature(models.TextChoices):
        INTERPRET = 'interpret', '마음 해석'
        SELECT = 'select', '작품 재선택'
        COMMENTARY = 'commentary', '해설'
        TITLE = 'title', '전시 제목'
        CARD_LINE = 'card_line', '카드 한 줄'
        EMBED = 'embed', '임베딩'

    class Status(models.TextChoices):
        SUCCESS = 'success', '성공'
        FAIL = 'fail', '실패'

    # 전시를 만들기 전(마음 해석)이나 실패한 호출도 남기므로 비워 둘 수 있다
    exhibition = models.ForeignKey(Exhibition, on_delete=models.SET_NULL, null=True, blank=True, related_name='ai_logs')
    feature = models.CharField(max_length=20, choices=Feature.choices)
    model = models.CharField(max_length=50)
    prompt = models.TextField(null=True, blank=True)   # interpret·select 는 입력 원문이 들어 있어 저장하지 않는다
    response = models.TextField(blank=True)            # interpret 는 분위기 키워드만
    tokens_used = models.PositiveIntegerField(null=True, blank=True)   # 비용 계산
    latency_ms = models.PositiveIntegerField()   # 응답 시간 (밀리초)
    status = models.CharField(max_length=10, choices=Status.choices)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'ai_logs'

    def __str__(self):
        return f'{self.feature} {self.status} {self.latency_ms}ms'
