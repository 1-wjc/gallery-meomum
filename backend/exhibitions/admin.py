from django.contrib import admin

from .models import AiLog, Card, Exhibition, ExhibitionItem


class ExhibitionItemInline(admin.TabularInline):
    """전시 화면 안에서 작품 5점을 같이 보여 준다"""
    model = ExhibitionItem
    extra = 0


@admin.register(Exhibition)
class ExhibitionAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'user', 'mood_keywords', 'is_demo', 'created_at')
    list_filter = ('is_demo',)
    inlines = [ExhibitionItemInline]


@admin.register(Card)
class CardAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'exhibition', 'artwork', 'line', 'created_at')


@admin.register(AiLog)
class AiLogAdmin(admin.ModelAdmin):
    list_display = ('id', 'feature', 'model', 'status', 'tokens_used', 'latency_ms', 'created_at')
    list_filter = ('feature', 'status')
