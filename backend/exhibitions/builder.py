"""builder.py : 마음 한 줄로 전시 1개를 만들어 저장한다 (API 명세 ①, WBS 3.2)

    큐레이션(curation.py) -> 해설·제목(commentary.py) -> Exhibition·ExhibitionItem 저장 -> AI 호출 로그 연결

마음 입력 원문(mood)은 DB·로그·print 어디에도 남기지 않는다 (NF01). 저장하는 것은 분위기 키워드뿐이다.

사용 예시:
    from exhibitions.builder import build_exhibition
    exhibition = build_exhibition('오늘은 아무 말도 하고 싶지 않다', user=None)   # 마음 해석·임베딩이 실패하면 AiError
"""

from django.db import transaction

from .ai import collect_logs
from .commentary import write_exhibition_texts
from .curation import curate
from .models import AiLog, Exhibition, ExhibitionItem


def build_exhibition(mood, user=None):
    """마음 문장과 회원(비회원이면 None)을 받아 저장한 전시를 돌려준다. 마음 해석·임베딩이 실패하면 AiError"""
    # 1. 작품을 고르고 해설·제목을 만든다. 이 사이의 AI 호출 로그를 모아 둔다
    with collect_logs() as log_ids:
        curated = curate(mood)
        artworks = [artwork for _, artwork in curated['items']]
        texts = write_exhibition_texts(artworks, curated['mood_keywords'])

    # 2. 전시와 작품을 한꺼번에 저장한다 -> 중간에 실패해 작품이 모자란 전시가 남지 않게
    with transaction.atomic():
        exhibition = Exhibition.objects.create(user=user, title=texts['title'], mood_keywords=curated['mood_keywords'])
        ExhibitionItem.objects.bulk_create(
            ExhibitionItem(exhibition=exhibition, artwork=artwork, position=position, role=role, commentary=commentary)
            for position, ((role, artwork), commentary) in enumerate(zip(curated['items'], texts['commentaries']), 1)
        )
        # 3. 로그를 이 전시에 연결한다 -> 전시 1개에 든 호출 수·토큰·시간을 admin 에서 볼 수 있다
        AiLog.objects.filter(pk__in=log_ids).update(exhibition=exhibition)
    return exhibition
