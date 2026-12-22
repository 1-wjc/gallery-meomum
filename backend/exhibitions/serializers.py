"""serializers.py : 전시·카드를 API 응답(JSON) 모양으로 바꾼다

    ExhibitionSerializer(exhibition).data   -> API 명세 ①② 응답
    CardSerializer(card).data               -> API 명세 ⑤ 응답
"""

from rest_framework import serializers

from artworks.serializers import CardArtworkSerializer, GalleryArtworkSerializer
from .models import Card, Exhibition, ExhibitionItem


class ExhibitionItemSerializer(serializers.ModelSerializer):
    """벽에 걸린 작품 1점 + 해설"""
    artwork = GalleryArtworkSerializer(read_only=True)

    class Meta:
        model = ExhibitionItem
        fields = ('position', 'role', 'commentary', 'artwork',)


class ExhibitionSerializer(serializers.ModelSerializer):
    """전시 1개와 작품 6점 (API 명세 ①② 응답)"""
    # related_name='items' + Meta.ordering=['position'] -> 걸리는 순서대로 6점
    items = ExhibitionItemSerializer(many=True, read_only=True)

    class Meta:
        model = Exhibition
        # user·is_demo·created_at 은 화면에 필요 없고, 누가 만든 전시인지 드러내지 않는다
        fields = ('id', 'title', 'mood_keywords', 'items',)


class ExhibitionCreateSerializer(serializers.Serializer):
    """전시 만들기 요청 {"mood": "마음 한 줄"} 의 형식만 검사한다. 앞뒤 공백을 뺀 1~100자 (F01)"""
    mood = serializers.CharField(max_length=100)


class CardCreateSerializer(serializers.Serializer):
    """카드 만들기 요청 {"artwork_id": 345} 의 형식만 검사한다"""
    artwork_id = serializers.IntegerField(min_value=1)


class CardSerializer(serializers.ModelSerializer):
    """오늘의 한 점 카드 (API 명세 ⑤ 응답)"""
    exhibition_title = serializers.CharField(source='exhibition.title', read_only=True)
    artwork = CardArtworkSerializer(read_only=True)

    class Meta:
        model = Card
        fields = ('id', 'exhibition_title', 'line', 'artwork',)
