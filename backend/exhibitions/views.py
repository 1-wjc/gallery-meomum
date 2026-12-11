"""views.py : 전시 조회·오늘의 한 점 카드 API (API 명세 ②⑤)

    GET  /api/v1/exhibitions/{id}/        전시와 작품 5점, 해설
    POST /api/v1/exhibitions/{id}/card/   {"artwork_id": 345} -> 카드
"""

from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .card_line import make_card_line
from .models import Card, Exhibition
from .serializers import CardCreateSerializer, CardSerializer, ExhibitionSerializer


@api_view(['GET'])
def exhibition_detail(request, exhibition_pk):
    # 작품 5점과 작가를 한 번에 불러온다 -> 작품마다 쿼리가 따로 나가지 않게
    exhibitions = Exhibition.objects.prefetch_related('items__artwork__artist')
    exhibition = get_object_or_404(exhibitions, pk=exhibition_pk)
    if request.method == 'GET':
        serializer = ExhibitionSerializer(exhibition)
        return Response(serializer.data)


@api_view(['POST'])
def card_create(request, exhibition_pk):
    exhibition = get_object_or_404(Exhibition, pk=exhibition_pk)
    if request.method == 'POST':
        # 1. 요청 형식 확인: artwork_id 가 없거나 숫자가 아니면 400
        request_serializer = CardCreateSerializer(data=request.data)
        request_serializer.is_valid(raise_exception=True)
        artwork_id = request_serializer.validated_data['artwork_id']

        # 2. 고른 작품이 이 전시에 걸린 5점 중 하나인지 확인한다
        item = exhibition.items.select_related('artwork__artist').filter(artwork_id=artwork_id).first()
        if item is None:
            return Response({'detail': '이 전시에 걸린 작품을 골라 주세요.'}, status=status.HTTP_400_BAD_REQUEST)

        # 3. 카드 한 줄을 만들고 저장한다. 로그인 상태면 회원 기록 (마이페이지)
        user = request.user if request.user.is_authenticated else None
        card = Card.objects.create(
            user=user,
            exhibition=exhibition,
            artwork=item.artwork,
            line=make_card_line(exhibition, item.artwork),
        )
        serializer = CardSerializer(card)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
