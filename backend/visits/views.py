"""views.py : 관람 신호·관람자 수 API (API 명세 ③④)

    POST /api/v1/visits/heartbeat/         {"client_id": "uuid", "exhibition_id": 12, "artwork_id": 345} -> 204
    GET  /api/v1/artworks/{id}/viewers/    {"artwork_id": 345, "viewers": 3}
"""

from datetime import timedelta

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from artworks.models import Artwork
from exhibitions.models import ExhibitionItem
from .models import Visit
from .serializers import HeartbeatSerializer

VIEWER_WINDOW_SECONDS = 30   # 이 시간 안에 신호를 보낸 사람만 "지금 이 작품 앞에 있다"고 센다 (F17)


# 요청 횟수 제한을 걸지 않는다 -> 한 사람이 5초마다 보내고, 교실처럼 여러 명이 같은 IP 를 쓰기 때문
@api_view(['POST'])
def heartbeat(request):
    if request.method == 'POST':
        # 1. 요청 형식 확인: client_id 가 UUID 가 아니거나 번호가 빠지면 400
        serializer = HeartbeatSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        # 2. 그 전시에 걸린 작품인지 확인한다 -> 없는 전시, 없는 작품, 전시에 걸리지 않은 작품 모두 404
        is_hung = ExhibitionItem.objects.filter(
            exhibition_id=data['exhibition_id'],
            artwork_id=data['artwork_id'],
        ).exists()
        if not is_hung:
            return Response({'detail': '전시에 걸린 작품을 찾지 못했어요.'}, status=status.HTTP_404_NOT_FOUND)

        # 3. 방문자 1명당 1행을 고쳐 쓴다 -> 다른 작품으로 옮기면 앞 작품의 인원에서 바로 빠진다
        #    last_seen_at 은 저장할 때마다 지금 시각으로 바뀐다 (auto_now)
        Visit.objects.update_or_create(
            client_id=data['client_id'],
            defaults={'exhibition_id': data['exhibition_id'], 'artwork_id': data['artwork_id']},
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(['GET'])
def viewer_count(request, artwork_pk):
    artwork = get_object_or_404(Artwork, pk=artwork_pk)
    if request.method == 'GET':
        # 어느 전시에서 보고 있든 같은 작품 앞이면 함께 센다
        since = timezone.now() - timedelta(seconds=VIEWER_WINDOW_SECONDS)
        viewers = Visit.objects.filter(artwork=artwork, last_seen_at__gte=since).count()
        return Response({'artwork_id': artwork.pk, 'viewers': viewers})
