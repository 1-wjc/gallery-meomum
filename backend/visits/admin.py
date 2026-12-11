from django.contrib import admin

from .models import Visit


@admin.register(Visit)
class VisitAdmin(admin.ModelAdmin):
    list_display = ('id', 'client_id', 'exhibition', 'artwork', 'last_seen_at')
