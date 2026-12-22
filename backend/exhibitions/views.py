"""views.py : 전시 생성·조회·오늘의 한 점 카드 API (API 명세 ①②⑤)

    POST /api/v1/exhibitions/             {"mood": "마음 한 줄"} -> 전시와 작품 6점, 해설
    GET  /api/v1/exhibitions/{id}/        전시와 작품 6점, 해설
    POST /api/v1/exhibitions/{id}/card/   {"artwork_id": 345} -> 카드
"""

from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle

from .ai import AiError
from .builder import build_exhibition
from .card_line import make_card_line
from .models import Card, Exhibition
from .serializers import CardCreateSerializer, CardSerializer, ExhibitionCreateSerializer, ExhibitionSerializer

# LLM 을 부르는 요청(전시 생성, 카드 만들기)에 거는 횟수 제한. 비회원은 IP, 회원은 회원마다 센다 (settings 의 'anon', 'user')
AI_THROTTLES = [AnonRateThrottle, UserRateThrottle]


@api_view(['POST'])
@throttle_classes(AI_THROTTLES)
def exhibition_create(request):
    if request.method == 'POST':
        # 1. 요청 형식 확인: mood 가 비었거나 100자를 넘으면 400. 오류 응답에 입력 문장을 되돌려 쓰지 않는다
        request_serializer = ExhibitionCreateSerializer(data=request.data)
        request_serializer.is_valid(raise_exception=True)
        mood = request_serializer.validated_data['mood']   # 이 함수 밖으로는 build_exhibition 에만 넘긴다 (NF01)

        # 2. 전시를 만든다. 로그인 상태면 회원 기록 (마이페이지)
        user = request.user if request.user.is_authenticated else None
        try:
            exhibition = build_exhibition(mood, user)
        except AiError:
            # AI 가 답하지 못했다 -> 미리 만들어 둔 시연용 전시 3개 중 하나로 안내한다 (없으면 null)
            demo_id = Exhibition.objects.filter(is_demo=True).order_by('?').values_list('pk', flat=True).first()
            return Response(
                {'detail': '전시를 꾸리지 못했어요. 잠시 후 다시 열어 주세요.', 'demo_exhibition_id': demo_id},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        # 3. 조회(②)와 같은 모양으로 돌려준다
        exhibition = Exhibition.objects.prefetch_related('items__artwork__artist').get(pk=exhibition.pk)
        serializer = ExhibitionSerializer(exhibition)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(['GET'])
def exhibition_detail(request, exhibition_pk):
    # 작품 6점과 작가를 한 번에 불러온다 -> 작품마다 쿼리가 따로 나가지 않게
    exhibitions = Exhibition.objects.prefetch_related('items__artwork__artist')
    exhibition = get_object_or_404(exhibitions, pk=exhibition_pk)
    if request.method == 'GET':
        serializer = ExhibitionSerializer(exhibition)
        return Response(serializer.data)


@api_view(['POST'])
@throttle_classes(AI_THROTTLES)   # 카드 한 줄도 LLM 이 만든다
def card_create(request, exhibition_pk):
    exhibition = get_object_or_404(Exhibition, pk=exhibition_pk)
    if request.method == 'POST':
        # 1. 요청 형식 확인: artwork_id 가 없거나 숫자가 아니면 400
        request_serializer = CardCreateSerializer(data=request.data)
        request_serializer.is_valid(raise_exception=True)
        artwork_id = request_serializer.validated_data['artwork_id']

        # 2. 고른 작품이 이 전시에 걸린 6점 중 하나인지 확인한다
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
