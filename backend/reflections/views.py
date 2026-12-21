"""views.py : 작품별 감상·공감·감상 모음 API (API 명세 ⑬~⑯)

    GET    /api/v1/artworks/{id}/reflections/      작품의 감상 목록 (누구나)
    POST   /api/v1/artworks/{id}/reflections/      {"content": "1~200자", "exhibition_id": 12} -> 감상 (회원)
    PUT    /api/v1/reflections/{id}/               {"content": "..."} -> 감상 (쓴 사람만)
    DELETE /api/v1/reflections/{id}/               (쓴 사람만)
    GET    /api/v1/reflections/?ordering=likes     감상 모음, 20개씩 (누구나)
    POST   /api/v1/reflections/{id}/likes/         공감 -> {"likes": 5, "liked": true} (회원)
    DELETE /api/v1/reflections/{id}/likes/         공감 취소 -> {"likes": 4, "liked": false} (회원)
"""

from django.db.models import BooleanField, Count, Exists, OuterRef, Value
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle

from artworks.models import Artwork
from exhibitions.models import ExhibitionItem
from .models import Reflection, ReflectionLike
from .serializers import ReflectionFeedSerializer, ReflectionSerializer, ReflectionWriteSerializer

PAGE_SIZE = 20   # 감상 모음 한 쪽에 보이는 감상 수


class WriteRateThrottle(UserRateThrottle):
    """감상을 새로 쓰는 요청(POST)만 센다 (settings 의 'user', 전시 생성·카드 만들기와 합쳐서 1분 30번)"""

    def allow_request(self, request, view):
        # 같은 주소로 오는 목록 조회(GET)는 세지 않는다 -> 교실처럼 여러 명이 같은 IP 로 읽어도 막히지 않게
        if request.method != 'POST':
            return True
        return super().allow_request(request, view)


def with_counts(reflections, user):
    """감상 목록에 공감 수(like_count)와 이 사람이 공감했는지(liked)를 붙여 돌려준다. 최근 글이 먼저"""
    if user.is_authenticated:
        liked = Exists(ReflectionLike.objects.filter(reflection=OuterRef('pk'), user=user))
    else:
        liked = Value(False, output_field=BooleanField())
    # 감상마다 쿼리가 따로 나가지 않게 글쓴이를 함께 불러오고, 공감 수는 DB 에서 센다
    return (
        reflections.select_related('user')
        .annotate(like_count=Count('likes'), liked=liked)
        .order_by('-created_at', '-pk')
    )


def reflection_response(reflection, request, status_code):
    """방금 쓰거나 고친 감상 1개를 목록(⑬)과 같은 모양으로 돌려준다"""
    reflection = with_counts(Reflection.objects.filter(pk=reflection.pk), request.user).get()
    serializer = ReflectionSerializer(reflection, context={'request': request})
    return Response(serializer.data, status=status_code)


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticatedOrReadOnly])
@throttle_classes([WriteRateThrottle])
def artwork_reflections(request, artwork_pk):
    artwork = get_object_or_404(Artwork, pk=artwork_pk)
    if request.method == 'GET':
        reflections = with_counts(artwork.reflections.all(), request.user)
        serializer = ReflectionSerializer(reflections, many=True, context={'request': request})
        return Response(serializer.data)
    elif request.method == 'POST':
        # 1. 요청 형식 확인: content 가 비었거나 200자를 넘으면 400
        request_serializer = ReflectionWriteSerializer(data=request.data)
        request_serializer.is_valid(raise_exception=True)
        data = request_serializer.validated_data

        # 2. 어느 전시에서 남겼는지는 그 전시에 이 작품이 걸려 있을 때만 적는다
        #    -> 지워진 전시 번호가 와도 감상은 저장한다 (전시는 감상의 덧붙인 정보일 뿐이다)
        exhibition_id = data.get('exhibition_id')
        if exhibition_id and not ExhibitionItem.objects.filter(exhibition_id=exhibition_id, artwork=artwork).exists():
            exhibition_id = None

        # 3. 저장하고 목록의 감상 1개와 같은 모양으로 돌려준다
        reflection = Reflection.objects.create(
            user=request.user,
            artwork=artwork,
            exhibition_id=exhibition_id,
            content=data['content'],
        )
        return reflection_response(reflection, request, status.HTTP_201_CREATED)


@api_view(['PUT', 'DELETE'])
@permission_classes([IsAuthenticated])
def reflection_detail(request, reflection_pk):
    reflection = get_object_or_404(Reflection, pk=reflection_pk)
    # 내가 쓴 감상만 고치고 지울 수 있다 (F32)
    if reflection.user_id != request.user.pk:
        return Response({'detail': '내가 쓴 감상만 고칠 수 있어요.'}, status=status.HTTP_403_FORBIDDEN)

    if request.method == 'PUT':
        request_serializer = ReflectionWriteSerializer(data=request.data)
        request_serializer.is_valid(raise_exception=True)
        # 글만 바꾼다. 어느 작품·전시의 감상인지는 바꾸지 않는다
        reflection.content = request_serializer.validated_data['content']
        reflection.save(update_fields=['content', 'updated_at'])
        return reflection_response(reflection, request, status.HTTP_200_OK)
    elif request.method == 'DELETE':
        reflection.delete()   # 이 감상에 달린 공감도 함께 지워진다 (on_delete=CASCADE)
        return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(['GET'])
def reflection_list(request):
    if request.method == 'GET':
        # 감상 모음은 어느 작품의 감상인지 함께 보이므로 작품도 같이 불러온다
        reflections = with_counts(Reflection.objects.select_related('artwork'), request.user)
        # ordering=likes 면 공감이 많은 순, 그 밖에는 최근순 (공감 수가 같으면 최근 글이 먼저)
        if request.query_params.get('ordering') == 'likes':
            reflections = reflections.order_by('-like_count', '-created_at', '-pk')

        paginator = PageNumberPagination()
        paginator.page_size = PAGE_SIZE
        page = paginator.paginate_queryset(reflections, request)
        serializer = ReflectionFeedSerializer(page, many=True, context={'request': request})
        # {"count": 전체 수, "next": 다음 쪽 주소 또는 null, "previous": ..., "results": [감상 20개]}
        return paginator.get_paginated_response(serializer.data)


@api_view(['POST', 'DELETE'])
@permission_classes([IsAuthenticated])
def reflection_likes(request, reflection_pk):
    reflection = get_object_or_404(Reflection, pk=reflection_pk)
    if request.method == 'POST':
        # 감상 하나에 한 번만 (F33) -> 이미 공감했으면 새로 만들지 않고 200
        _, created = ReflectionLike.objects.get_or_create(user=request.user, reflection=reflection)
        status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response({'likes': reflection.likes.count(), 'liked': True}, status=status_code)
    elif request.method == 'DELETE':
        # 공감한 적이 없어도 결과는 같으므로 그대로 200
        ReflectionLike.objects.filter(user=request.user, reflection=reflection).delete()
        return Response({'likes': reflection.likes.count(), 'liked': False})
