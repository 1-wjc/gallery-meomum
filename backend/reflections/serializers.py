"""serializers.py : 감상을 API 응답(JSON) 모양으로 바꾸고, 감상 쓰기 요청의 형식을 검사한다

    ReflectionSerializer(reflection, context={'request': request}).data       -> API 명세 ⑬ 의 감상 1개
    ReflectionFeedSerializer(reflection, context={'request': request}).data   -> API 명세 ⑮ 의 감상 1개 (작품 정보 포함)

두 시리얼라이저는 views.with_counts 로 공감 수(like_count)와 내 공감 여부(liked)를 붙인 감상을 받는다.
"""

from rest_framework import serializers

from artworks.serializers import public_image_url
from .models import Reflection


class ReflectionSerializer(serializers.ModelSerializer):
    """작품 상세의 감상 1개 (API 명세 ⑬)"""
    nickname = serializers.CharField(source='user.nickname', read_only=True)
    likes = serializers.IntegerField(source='like_count', read_only=True)
    liked = serializers.BooleanField(read_only=True)   # 내가 공감했는지. 비회원은 늘 false
    is_mine = serializers.SerializerMethodField()      # 내가 쓴 감상인지 -> 화면이 수정·삭제 버튼을 보인다

    class Meta:
        model = Reflection
        # 아이디(username)는 내보내지 않는다. 닉네임만 보인다
        fields = ('id', 'nickname', 'content', 'likes', 'liked', 'is_mine', 'created_at',)

    def get_is_mine(self, obj):
        return obj.user_id == self.context['request'].user.pk


class ReflectionFeedSerializer(ReflectionSerializer):
    """감상 모음의 감상 1개 (API 명세 ⑮). 어느 작품의 감상인지 함께 보인다"""
    artwork_title = serializers.CharField(source='artwork.title', read_only=True)
    image_url = serializers.SerializerMethodField()

    class Meta(ReflectionSerializer.Meta):
        fields = ReflectionSerializer.Meta.fields + ('artwork_id', 'artwork_title', 'image_url',)

    def get_image_url(self, obj):
        return public_image_url(obj.artwork)


class ReflectionWriteSerializer(serializers.Serializer):
    """감상 쓰기·고치기 요청 {"content": "1~200자", "exhibition_id": 12} 의 형식만 검사한다"""
    # 앞뒤 공백을 뺀 1~200자 (F31). 오류 문구는 화면에 그대로 보일 수 있어 화면 말투로 쓴다
    content = serializers.CharField(max_length=200, error_messages={
        'required': '감상을 적어 주세요.',
        'null': '감상을 적어 주세요.',
        'blank': '감상을 적어 주세요.',
        'max_length': '감상은 200자까지 쓸 수 있어요.',
    })
    exhibition_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)
