"""serializers.py : 관람 신호 요청 형식 (API 명세 ③)"""

from rest_framework import serializers


class HeartbeatSerializer(serializers.Serializer):
    """관람 신호 {"client_id": "uuid", "exhibition_id": 12, "artwork_id": 345} 의 형식만 검사한다"""
    client_id = serializers.UUIDField()   # 브라우저가 탭마다 만든 임의 값. 회원 정보와 연결하지 않는다
    exhibition_id = serializers.IntegerField(min_value=1)
    artwork_id = serializers.IntegerField(min_value=1)
