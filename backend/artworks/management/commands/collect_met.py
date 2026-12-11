"""collect_met.py : Met Collection API 에서 퍼블릭 도메인 평면 작품을 기법 묶음 비율대로 모아 저장한다 (WBS 2.1)

기법 묶음과 비율은 artworks/techniques.py (유화 35%, 수채·소묘 20%, 판화류 20%, 동양 수묵·목판화 15%, 사진 10%).
묶음마다 v1.1 검색으로 후보를 모은 뒤, 작품 상세를 받아 퍼블릭 도메인·이미지·기법을 확인한 작품만 저장한다.
Met v1 /search 는 2026-10-01 에 중단됐다 -> v1.1 /search (limit·offset, 앞쪽 1만 건까지) 를 쓴다.

사용 예시 (backend/ 에서):
    python manage.py collect_met --total 300 --reset     # 시험: 기존 작품을 지우고 300점
    python manage.py collect_met --total 1000            # 이어서 1,000점까지
    python manage.py collect_met --total 1000 --fixture fixtures/artworks.json
"""

import random
import time
from collections import Counter

import requests
from django.core.management import call_command
from django.core.management.base import BaseCommand

from artworks.models import Artist, Artwork
from artworks.techniques import GROUP_NAMES, TECHNIQUE_GROUPS, artist_name, classify_technique, group_targets, is_trade_card

# ------------------------------------------------------------
# 설정
# ------------------------------------------------------------

API_V1 = 'https://collectionapi.metmuseum.org/public/collection/v1'
API_V11 = 'https://collectionapi.metmuseum.org/public/collection/v1.1'
PAGE_SIZE = 500      # v1.1 검색 한 번에 받을 ID 수
MAX_OFFSET = 10000   # v1.1 검색은 앞쪽 1만 건까지만 페이지를 넘길 수 있다
SLEEP = 0.5          # 요청 사이 간격(초). 0.1초에서 403(자동 접근 차단)이 났다
RETRY_WAITS = [3, 6, 12]   # 403 일 때 기다릴 시간(초)
HEADERS = {'User-Agent': 'gallery-meomum-student-project/0.1'}
SEED = 42            # 다시 돌려도 같은 순서 -> 이어서 수집 가능


class Command(BaseCommand):
    help = 'Met Collection API 에서 퍼블릭 도메인 평면 작품을 기법 묶음 비율대로 모아 저장합니다.'

    def add_arguments(self, parser):
        parser.add_argument('--total', type=int, default=1000, help='전체 목표 수량')
        parser.add_argument('--reset', action='store_true', help='수집 전에 기존 작가·작품을 모두 지운다')
        parser.add_argument('--fixture', type=str, default='', help='수집 뒤 작가·작품을 내보낼 fixture 경로')

    # ------------------------------------------------------------
    # API 호출
    # ------------------------------------------------------------

    def get_json(self, url, params=None):
        """url 을 GET 해 JSON 을 돌려준다. 403 이면 기다렸다 다시 시도하고, 끝내 실패하면 None"""
        for wait in RETRY_WAITS + [None]:
            time.sleep(SLEEP)
            try:
                response = requests.get(url, params=params, headers=HEADERS, timeout=20)
            except requests.RequestException as err:
                self.stdout.write(f'[접속 실패] {url} {err}')
                return None
            if response.status_code == 200:
                return response.json()
            if response.status_code == 403 and wait:
                self.stdout.write(f'[차단 403] {wait}초 뒤 다시 시도')
                time.sleep(wait)
                continue
            self.stdout.write(f'[응답 {response.status_code}] {url}')
            return None
        return None

    def candidate_pages(self, query, department_id, rng):
        """검색어·부서의 후보 ID 를 무작위 페이지 순서로 하나씩 내놓는다 (generator)"""
        params = {'q': query, 'departmentId': department_id, 'hasImages': 'true'}
        first = self.get_json(f'{API_V11}/search', {**params, 'limit': 1})
        total = min(first['total'], MAX_OFFSET) if first else 0
        offsets = list(range(0, total, PAGE_SIZE))
        rng.shuffle(offsets)
        for offset in offsets:
            page = self.get_json(f'{API_V11}/search', {**params, 'limit': PAGE_SIZE, 'offset': offset})
            ids = (page or {}).get('objectIDs') or []
            rng.shuffle(ids)
            yield from ids

    # ------------------------------------------------------------
    # 저장
    # ------------------------------------------------------------

    def save_artwork(self, obj, technique):
        """작품 상세 JSON 과 기법 묶음을 받아 작가·작품을 저장한다"""
        artist = None
        name = artist_name(obj)   # 작가 미상은 '' -> artist 없이 저장
        if name:
            artist, _ = Artist.objects.get_or_create(name=name)
            bio = (obj.get('artistDisplayBio') or '').strip()
            if bio and not artist.display_bio:
                artist.display_bio = bio   # 'Dutch, Zundert 1853–1890 Auvers-sur-Oise' -> 해설 근거
                artist.save(update_fields=['display_bio'])
        Artwork.objects.update_or_create(
            source='met',
            source_id=str(obj['objectID']),
            defaults={
                'title': obj['title'][:300],
                'artist': artist,
                'year': (obj.get('objectDate') or '')[:50],
                'classification': obj['classification'],
                'medium': (obj.get('medium') or '')[:500],
                'technique': technique,
                'tags': [t['term'] for t in (obj.get('tags') or []) if t.get('term')],   # [{'term': 'Portraits', ...}] -> ['Portraits']
                'source_image_url': obj['primaryImage'],
                'is_public_domain': True,
            },
        )

    # ------------------------------------------------------------
    # 묶음 하나 수집
    # ------------------------------------------------------------

    def collect_group(self, group, target, existing, rng):
        """기법 묶음 하나를 target 점까지 채운다. 이번에 저장한 수를 돌려준다"""
        key = group['key']
        got = Artwork.objects.filter(technique=key).count()
        self.stdout.write(f'[{GROUP_NAMES[key]}] 목표 {target}점 (이미 {got}점)')
        if got >= target:
            return 0

        # 1. 검색어마다 후보를 번갈아 꺼내 기법이 한쪽에 몰리지 않게 한다
        streams = [self.candidate_pages(q, dep, rng) for q, dep in group['queries']]
        saved = checked = 0
        while got < target and streams:
            for stream in list(streams):
                object_id = next(stream, None)
                if object_id is None:
                    streams.remove(stream)
                    continue
                if str(object_id) in existing:
                    continue

                # 2. 상세를 받아 퍼블릭 도메인·이미지·제목·기법을 확인
                obj = self.get_json(f'{API_V1}/objects/{object_id}')
                checked += 1
                if not obj or obj.get('isPublicDomain') is not True or not obj.get('primaryImage'):
                    continue
                if not (obj.get('title') or '').strip() or is_trade_card(obj):
                    continue
                if classify_technique(obj) != key:
                    continue

                # 3. 통과한 작품만 저장
                self.save_artwork(obj, key)
                existing.add(str(object_id))
                got += 1
                saved += 1
                if got % 20 == 0:
                    self.stdout.write(f'  저장 {got} / {target} (확인 {checked}점)')
                if got >= target:
                    break
        self.stdout.write(f'  완료 {got} / {target} (이번에 확인 {checked}점)')
        return saved

    # ------------------------------------------------------------
    # 실행
    # ------------------------------------------------------------

    def handle(self, *args, **options):
        if options['reset']:
            # 시험 데이터 정리 -> 임베딩도 작품에 묶여 함께 지워진다
            Artwork.objects.all().delete()
            Artist.objects.all().delete()
            self.stdout.write('[초기화] 기존 작가·작품 삭제')

        rng = random.Random(SEED)
        existing = set(Artwork.objects.filter(source='met').values_list('source_id', flat=True))
        targets = group_targets(options['total'])
        self.stdout.write(f'[목표] 전체 {options["total"]}점 -> ' + ', '.join(f'{GROUP_NAMES[k]} {v}' for k, v in targets.items()))

        total_saved = 0
        for group in TECHNIQUE_GROUPS:
            total_saved += self.collect_group(group, targets[group['key']], existing, rng)

        # 결과 요약
        by_technique = Counter(Artwork.objects.values_list('technique', flat=True))
        self.stdout.write('[기법] ' + ', '.join(f'{GROUP_NAMES.get(k, k)} {v}' for k, v in by_technique.most_common()))
        self.stdout.write(f'[분류] {dict(Counter(Artwork.objects.values_list("classification", flat=True)).most_common())}')
        self.stdout.write(f'[작가] {Artist.objects.count()}명, 작가 정보 있음 {Artist.objects.exclude(display_bio=None).count()}명')
        self.stdout.write(self.style.SUCCESS(f'이번에 저장 {total_saved}점, 전체 {Artwork.objects.count()}점'))

        # fixture 로 내보내기 (두 사람이 같은 데이터로 loaddata)
        if options['fixture']:
            call_command('dumpdata', 'artworks.Artist', 'artworks.Artwork', indent=2, output=options['fixture'])
            self.stdout.write(self.style.SUCCESS(f'fixture 저장: {options["fixture"]}'))
