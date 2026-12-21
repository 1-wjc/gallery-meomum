"""views.py : 작품 상세·닮은 작품 API (API 명세 ⑪⑫)

    GET /api/v1/artworks/{id}/           작품 1점과 작가 기본 정보
    GET /api/v1/artworks/{id}/similar/   임베딩이 가까운 다른 작품 5점
"""

from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Artwork
from .search import similar_artworks
from .serializers import ArtworkListSerializer, ArtworkSerializer


@api_view(['GET'])
def artwork_detail(request, artwork_pk):
    artwork = get_object_or_404(Artwork.objects.select_related('artist'), pk=artwork_pk)
    if request.method == 'GET':
        serializer = ArtworkSerializer(artwork)
        return Response(serializer.data)


@api_view(['GET'])
def artwork_similar(request, artwork_pk):
    artwork = get_object_or_404(Artwork, pk=artwork_pk)
    if request.method == 'GET':
        # 임베딩이 없는 작품이면 빈 목록 -> 화면은 닮은 작품 자리를 숨긴다
        serializer = ArtworkListSerializer(similar_artworks(artwork), many=True)
        return Response(serializer.data)
