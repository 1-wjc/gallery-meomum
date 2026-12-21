"""create_test_exhibitions.py : AI 를 부르지 않고 시험용 전시 2개를 DB 에 만든다 (WBS 4.8)

전시 생성 API(3.2) 없이도, GMS 크레딧을 쓰지 않고도 전시실·카드 화면을 실제 API 로 볼 수 있다.
    - 시험용 전시: 평범한 비율의 유명 작품 6점 (같은 작가 2점 포함)
    - 점검용 전시: 긴 족자·두루마리, 아주 긴 제목, 작가 미상처럼 화면이 깨지기 쉬운 작품 6점
같은 제목의 전시가 이미 있으면 다시 만들지 않는다. 시연용 전시(is_demo)는 5.1 에서 따로 만든다.

사용 예시 (backend/ 에서, loaddata 와 download_images 뒤에):
    python manage.py create_test_exhibitions
"""

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from artworks.models import Artwork
from exhibitions.models import Exhibition, ExhibitionItem

# ------------------------------------------------------------
# 설정
# ------------------------------------------------------------

Role = ExhibitionItem.Role
ROLES = [Role.EMPATHY, Role.EMPATHY, Role.TRANSITION, Role.TRANSITION, Role.CALM, Role.CALM]
# 해설은 지어내지 않도록 안내 문구만 넣는다 (NF08)
COMMENTARY = '시험용 해설입니다. 실제 전시에서는 이 자리에 작품 해설이 보입니다.'

# 전시 제목 -> 걸리는 순서대로 Met objectID (모두 fixtures/artworks.json 에 있는 작품)
EXHIBITIONS = {
    '시험용 전시': ['436535', '436121', '437881', '437879', '435809', '437658'],
    '점검용 전시': ['36457', '335287', '49156', '267124', '40081', '816189'],
}


class Command(BaseCommand):
    help = 'AI 를 부르지 않고 시험용 전시 2개를 만듭니다.'

    def handle(self, *args, **options):
        for title, source_ids in EXHIBITIONS.items():
            exhibition = Exhibition.objects.filter(title=title, user=None).first()
            if exhibition:
                self.stdout.write(f'[있음] {title} -> /exhibitions/{exhibition.pk}')
                continue

            # 1. 작품을 찾는다. fixture 를 넣지 않았으면 멈춘다
            artworks = {a.source_id: a for a in Artwork.objects.filter(source='met', source_id__in=source_ids)}
            missing = [source_id for source_id in source_ids if source_id not in artworks]
            if missing:
                raise CommandError(f'작품 {missing} 이 없습니다. loaddata fixtures/artworks.json 을 먼저 실행하세요.')

            # 2. 전시와 작품 6점을 함께 저장한다 -> 중간에 실패하면 전시도 남기지 않는다
            with transaction.atomic():
                exhibition = Exhibition.objects.create(title=title, mood_keywords=['시험'])
                ExhibitionItem.objects.bulk_create(
                    ExhibitionItem(
                        exhibition=exhibition, artwork=artworks[source_id],
                        position=position, role=role, commentary=COMMENTARY,
                    )
                    for position, (source_id, role) in enumerate(zip(source_ids, ROLES, strict=True), 1)
                )
            self.stdout.write(self.style.SUCCESS(f'[만듦] {title} -> /exhibitions/{exhibition.pk}'))
