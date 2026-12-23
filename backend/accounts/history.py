"""history.py : 회원의 관람 기록을 날짜별로 묶는다 (마이페이지, API 명세 ⑩)

사용 예시:
    from accounts.history import build_history
    build_history(user)
    -> [{'date': '2026-12-21', 'exhibitions': [...], 'reflections': [...]}, ...]   # 최근 날짜가 먼저
"""

from django.db.models import Count
from django.utils import timezone

from artworks.serializers import public_image_url
from exhibitions.models import Card, Exhibition
from reflections.models import Reflection


def local_date(moment):
    """저장된 시각(UTC)을 서울 날짜 문자열로 바꾼다 -> 밤 12시 앞뒤의 기록이 다른 날로 나뉜다"""
    return timezone.localtime(moment).date().isoformat()


def card_entry(card):
    """오늘의 한 점 카드 1장을 응답 모양으로 바꾼다. 고른 작품의 제목과 이미지 주소를 함께 준다"""
    return {
        'artwork_id': card.artwork_id,
        'artwork_title': card.artwork.title,
        'image_url': public_image_url(card.artwork),   # 화면에 쓸 수 없는 이미지면 빈 문자열 (NF02)
        'line': card.line,
    }


def exhibition_entry(exhibition, card):
    """전시 1개와 그 전시에서 만든 내 카드(없으면 None)를 응답 모양으로 바꾼다"""
    # 걸린 순서대로 작품 썸네일. 화면에 쓸 수 없는 이미지는 뺀다 (NF02)
    thumbnails = [public_image_url(item.artwork) for item in exhibition.items.all()]
    return {
        'id': exhibition.pk,
        'title': exhibition.title,
        'mood_keywords': exhibition.mood_keywords,   # 마음 입력 원문은 저장하지 않으므로 키워드만 보인다
        'thumbnails': [url for url in thumbnails if url],
        'card': card_entry(card) if card else None,
    }


def build_history(user):
    """회원을 받아 날짜별 관람 기록 목록을 돌려준다. 최근 날짜가 먼저, 하루 안에서도 최근 기록이 먼저"""
    days = {}   # '2026-12-21' -> {'exhibitions': [(시각, 내용)], 'reflections': [(시각, 내용)]}

    def add(kind, moment, entry):
        day = days.setdefault(local_date(moment), {'exhibitions': [], 'reflections': []})
        day[kind].append((moment, entry))

    # 1. 전시마다 내가 마지막으로 만든 카드 1장 (오늘의 한 점)
    my_cards = {}
    for card in Card.objects.filter(user=user).select_related('artwork').order_by('created_at', 'pk'):
        my_cards[card.exhibition_id] = card   # 같은 전시에서 다시 만들면 나중 것이 남는다

    # 2. 내가 만든 전시 -> 전시를 만든 날의 기록
    with_items = Exhibition.objects.prefetch_related('items__artwork')   # 작품 6점을 한 번에 불러온다
    my_exhibition_ids = set()
    for exhibition in with_items.filter(user=user):
        my_exhibition_ids.add(exhibition.pk)
        add('exhibitions', exhibition.created_at, exhibition_entry(exhibition, my_cards.get(exhibition.pk)))

    # 3. 남이 만든 전시(시연용 전시, 받은 주소)에서 만든 카드 -> 카드를 만든 날의 기록
    visited = {pk: card for pk, card in my_cards.items() if pk not in my_exhibition_ids}
    if visited:
        for exhibition in with_items.filter(pk__in=visited):
            card = visited[exhibition.pk]
            add('exhibitions', card.created_at, exhibition_entry(exhibition, card))

    # 4. 내가 남긴 감상 -> 감상을 쓴 날의 기록
    reflections = Reflection.objects.filter(user=user).select_related('artwork').annotate(like_count=Count('likes'))
    for reflection in reflections:
        add('reflections', reflection.created_at, {
            'id': reflection.pk,
            'artwork_id': reflection.artwork_id,
            'artwork_title': reflection.artwork.title,
            'image_url': public_image_url(reflection.artwork),   # 화면에 쓸 수 없는 이미지면 빈 문자열 (NF02)
            'content': reflection.content,
            'likes': reflection.like_count,
        })

    # 5. 날짜도, 하루 안의 기록도 최근 것이 먼저
    return [
        {
            'date': date,
            'exhibitions': [entry for _, entry in sorted(day['exhibitions'], key=lambda pair: pair[0], reverse=True)],
            'reflections': [entry for _, entry in sorted(day['reflections'], key=lambda pair: pair[0], reverse=True)],
        }
        for date, day in sorted(days.items(), reverse=True)
    ]
