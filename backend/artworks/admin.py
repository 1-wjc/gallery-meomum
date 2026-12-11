from django.contrib import admin

from .models import Artist, Artwork, ArtworkEmbedding


@admin.register(Artist)
class ArtistAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'display_bio')
    search_fields = ('name',)


@admin.register(Artwork)
class ArtworkAdmin(admin.ModelAdmin):
    list_display = ('id', 'title', 'artist', 'year', 'classification', 'is_public_domain')
    list_filter = ('classification', 'is_public_domain')
    search_fields = ('title', 'artist__name')


@admin.register(ArtworkEmbedding)
class ArtworkEmbeddingAdmin(admin.ModelAdmin):
    list_display = ('id', 'artwork', 'model')
    list_filter = ('model',)
    exclude = ('vector',)   # 숫자 1,536개라 화면에 펼치면 너무 길다
