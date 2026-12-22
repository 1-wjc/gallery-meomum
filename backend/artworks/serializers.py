"""serializers.py : 작품을 API 응답(JSON) 모양으로 바꾼다

    ArtworkListSerializer(artwork).data
    -> {'id': 345, 'title': '...', 'artist_name': '...', 'year': '1889',
        'classification': 'Paintings', 'image_url': '/media/artworks/345.jpg'}

    ArtworkSerializer(artwork).data   -> 위에 'artist_bio' 를 더한 작품 상세 (API 명세 ⑪)
    GalleryArtworkSerializer(artwork).data -> 위에 'medium' 을 더한 전시 작품 (API 명세 ①②)
"""

from rest_framework import serializers

from .models import Artwork


def public_image_url(artwork):
    """작품을 받아 화면에 써도 되는 이미지 주소를 돌려준다. 쓸 수 없으면 빈 문자열"""
    # 퍼블릭 도메인이 아니거나 아직 내려받지 않은 이미지는 주지 않는다 (NF02)
    if not artwork.is_public_domain or not artwork.image:
        return ''
    return artwork.image.url   # '/media/artworks/345.jpg' -> 프론트가 API 주소를 앞에 붙인다


class ArtworkListSerializer(serializers.ModelSerializer):
    """전시·카드 안에 들어가는 작품 1점 (API 명세 ①②의 artwork)"""
    # 작가는 FK 라 이름만 꺼낸다. 작자 미상이면 빈 문자열
    artist_name = serializers.SerializerMethodField()
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Artwork
        fields = ('id', 'title', 'artist_name', 'year', 'classification', 'image_url',)

    def get_artist_name(self, obj):
        return obj.artist.name if obj.artist else ''

    def get_image_url(self, obj):
        return public_image_url(obj)


class GalleryArtworkSerializer(ArtworkListSerializer):
    """전시실 벽에 거는 작품 1점 (API 명세 ①②의 artwork). 목록의 작품에 기법·재료를 더한다"""
    # 기법·재료 원문 ('Hanging scroll; ink on silk') -> 3D 전시실이 족자·두루마리를 가려 액자 없이 건다

    class Meta(ArtworkListSerializer.Meta):
        fields = ('id', 'title', 'artist_name', 'year', 'classification', 'medium', 'image_url',)


class ArtworkSerializer(ArtworkListSerializer):
    """작품 상세 (API 명세 ⑪). 목록의 작품에 작가 기본 정보를 더한다"""
    # Met 가 적은 작가 기본 정보 (국적·생몰년). 작자 미상이거나 정보가 없으면 빈 문자열
    artist_bio = serializers.SerializerMethodField()

    class Meta(ArtworkListSerializer.Meta):
        # AI 가 만든 분위기 설명·밝기·긴장도는 검색용이라 내보내지 않는다 (NF08)
        fields = ('id', 'title', 'artist_name', 'artist_bio', 'year', 'classification', 'image_url',)

    def get_artist_bio(self, obj):
        return (obj.artist.display_bio or '') if obj.artist else ''


class CardArtworkSerializer(ArtworkListSerializer):
    """카드 안의 작품 1점 (API 명세 ⑤의 artwork: 분류 없음)"""

    class Meta(ArtworkListSerializer.Meta):
        fields = ('id', 'title', 'artist_name', 'year', 'image_url',)
