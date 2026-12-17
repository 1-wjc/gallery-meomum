"""collect_met.py : Met Collection API 에서 하이라이트 중 벽에 걸 수 있는 퍼블릭 도메인 평면 작품을 모은다 (WBS 2.1)

모든 부서의 Met 하이라이트(API 의 isHighlight, Met 가 소장품 중 인기 있고 중요한 작품으로 지정)를 확인해
퍼블릭 도메인이고 이미지가 있으며 벽에 걸 수 있는 평면 작품만 저장한다.
평면 판단과 기법 묶음은 artworks/techniques.py.
Met v1 /search 는 2026-10-01 에 중단됐다 -> v1.1 /search (limit·offset, 앞쪽 1만 건까지) 를 쓴다.

사용 예시 (backend/ 에서):
    python manage.py collect_met --reset --fixture fixtures/artworks.json
"""

import json
import time
from collections import Counter

import requests
from django.core.management import call_command
from django.core.management.base import BaseCommand

from artworks.models import Artist, Artwork
from artworks.techniques import GROUP_NAMES, artist_name, classify_technique, is_trade_card

# ------------------------------------------------------------
# 설정
# ------------------------------------------------------------

API_V1 = 'https://collectionapi.metmuseum.org/public/collection/v1'
API_V11 = 'https://collectionapi.metmuseum.org/public/collection/v1.1'
PAGE_SIZE = 500              # v1.1 검색 한 번에 받을 ID 수
MAX_OFFSET = 10000           # v1.1 검색은 앞쪽 1만 건까지만 페이지를 넘길 수 있다
SLEEP = 0.5                  # 요청 사이 간격(초). 0.1초에서 403(자동 접근 차단)이 났다
RETRY_WAITS = [3, 6, 12]     # 403 일 때 기다릴 시간(초)
HEADERS = {'User-Agent': 'gallery-meomum-student-project/0.1'}


class Command(BaseCommand):
    help = 'Met 하이라이트 중 벽에 걸 수 있는 퍼블릭 도메인 평면 작품을 모아 저장합니다.'

    def add_arguments(self, parser):
        parser.add_argument('--reset', action='store_true', help='수집 전에 기존 작가·작품을 모두 지운다')
        parser.add_argument('--fixture', type=str, default='', help='수집 뒤 작가·작품을 내보낼 fixture 경로')
        parser.add_argument('--reject-log', type=str, default='', help='퍼블릭 도메인·이미지는 있는데 평면 규칙에서 빠진 하이라이트를 적을 JSON 경로')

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
            if response.status_code != 404:
                self.stdout.write(f'[응답 {response.status_code}] {url}')
            return None
        return None

    def search_ids(self, params):
        """v1.1 검색 결과 ID 를 앞쪽 1만 건 안에서 모두 돌려준다"""
        ids = []
        for offset in range(0, MAX_OFFSET, PAGE_SIZE):
            page = self.get_json(f'{API_V11}/search', {**params, 'limit': PAGE_SIZE, 'offset': offset})
            got = (page or {}).get('objectIDs') or []
            ids += got
            if len(got) < PAGE_SIZE:
                break
        return ids

    def detail(self, object_id):
        """작품 상세를 받아, 쓸 수 있으면 (상세, 기법 묶음) 을, 아니면 (상세, None) 을 돌려준다"""
        obj = self.get_json(f'{API_V1}/objects/{object_id}')
        self.checked += 1
        if not obj or obj.get('isPublicDomain') is not True or not obj.get('primaryImage'):
            return obj, None
        if not (obj.get('title') or '').strip() or is_trade_card(obj):
            return obj, None
        return obj, classify_technique(obj)

    # ------------------------------------------------------------
    # 저장
    # ------------------------------------------------------------

    def save(self, obj, technique):
        """작품 상세와 기법 묶음을 받아 작가·작품을 저장한다"""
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
                'is_highlight': obj.get('isHighlight') is True,
                'source_image_url': obj['primaryImage'],
                'is_public_domain': True,
            },
        )

    # ------------------------------------------------------------
    # 실행
    # ------------------------------------------------------------

    def handle(self, *args, **options):
        if options['reset']:
            # 임베딩도 작품에 묶여 함께 지워진다
            Artwork.objects.all().delete()
            Artist.objects.all().delete()
            self.stdout.write('[초기화] 기존 작가·작품 삭제')

        self.checked = 0
        rejected = []   # 퍼블릭 도메인·이미지는 있는데 평면 규칙에서 빠진 것 -> 규칙을 넓힐지 사람이 본다
        existing = set(Artwork.objects.filter(source='met').values_list('source_id', flat=True))

        # 1. 부서마다 하이라이트 ID 를 받아 상세를 확인하고 저장한다
        departments = (self.get_json(f'{API_V1}/departments') or {}).get('departments', [])
        for department in departments:
            department_id = department['departmentId']
            ids = self.search_ids({'q': '*', 'isHighlight': 'true', 'hasImages': 'true', 'departmentId': department_id})
            saved = 0
            for object_id in ids:
                if str(object_id) in existing:
                    continue   # 이어서 수집할 때 이미 저장한 작품은 건너뛴다
                obj, technique = self.detail(object_id)
                if technique:
                    self.save(obj, technique)
                    existing.add(str(object_id))
                    saved += 1
                elif obj and obj.get('isPublicDomain') is True and obj.get('primaryImage'):
                    rejected.append({k: obj.get(k) for k in (
                        'objectID', 'department', 'classification', 'objectName', 'medium', 'title', 'artistDisplayName', 'objectURL')})
            self.stdout.write(f'  부서 {department_id} {department["displayName"]}: 하이라이트 {len(ids)}점 중 {saved}점 새로 저장')

        # 2. 기법 묶음별 수와 규칙에서 빠진 작품을 보여 준다
        counts = Counter(Artwork.objects.values_list('technique', flat=True))
        self.stdout.write(f'[결과] 전체 {Artwork.objects.count()}점')
        for key, name in GROUP_NAMES.items():
            self.stdout.write(f'  {name}: {counts[key]}')
        if rejected:
            by_class = Counter((r['department'], r['classification'] or '(분류 없음)') for r in rejected)
            self.stdout.write(f'[평면 규칙에서 빠진 퍼블릭 도메인 하이라이트] {len(rejected)}점')
            for (department, classification), n in by_class.most_common(25):
                self.stdout.write(f'  {department} / {classification}: {n}')
            if options['reject_log']:
                with open(options['reject_log'], 'w', encoding='utf8') as f:
                    json.dump(rejected, f, ensure_ascii=False, indent=1)

        self.stdout.write(f'[작가] {Artist.objects.count()}명, 작가 정보 있음 {Artist.objects.exclude(display_bio=None).count()}명')
        self.stdout.write(self.style.SUCCESS(f'작품 상세 확인 {self.checked}점, 전체 {Artwork.objects.count()}점'))

        # 3. 두 사람이 같은 데이터로 loaddata 할 수 있게 fixture 로 내보낸다
        if options['fixture']:
            call_command('dumpdata', 'artworks.Artist', 'artworks.Artwork', indent=2, output=options['fixture'])
            self.stdout.write(self.style.SUCCESS(f'fixture 저장: {options["fixture"]}'))
