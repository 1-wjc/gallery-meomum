"""collect_themes.py : 대표작만으로 부족한 마음(겨울·새로운 시작·설렘·화·쓸쓸함)을 채울 작품을 Met 에서 모은다

자격(퍼블릭 도메인·이미지·벽에 걸 평면)은 collect_met 과 같고, 고르는 기준은 artworks/themes.py.
collect_met 으로 대표작을 넣은 뒤에 실행한다. 이미 있는 작품은 건너뛴다.
후보 약 3,200점의 상세를 확인해 30분쯤 걸린다 -> --cache 를 주면 받은 만큼 적어 두고, 끊겨도 이어서 받는다.
전시 중 여부는 날마다 바뀐다 -> 결과는 fixture 로 고정해 공유한다.

사용 예시 (backend/ 에서):
    python manage.py collect_themes --cache themes_cache.json --dry-run    # 고르기만 하고 저장하지 않는다
    python manage.py collect_themes --cache themes_cache.json
"""

import json
from collections import Counter
from pathlib import Path

from artworks.management.commands.collect_met import API_V1, Command as MetCommand
from artworks.models import Artwork
from artworks.techniques import GROUP_NAMES, artist_name
from artworks.themes import THEMES, rank_of, select_works, themes_of

CACHE_EVERY = 100   # 상세를 이만큼 받을 때마다 캐시를 저장한다


class Command(MetCommand):
    help = '대표작만으로 부족한 마음을 채울 작품을 Met 주제 태그로 모아 저장합니다.'

    def add_arguments(self, parser):
        parser.add_argument('--cache', type=str, default='', help='작품 상세 요약을 적어 둘 JSON 경로')
        parser.add_argument('--dry-run', action='store_true', help='고른 결과만 보여 주고 저장하지 않는다')

    def summary(self, object_id):
        """작품 상세를 받아 고르는 데 필요한 값만 돌려준다. 자격이 안 되면 technique 이 None"""
        obj, technique = self.detail(object_id)
        if not technique:
            return {'technique': None}
        return {
            'technique': technique,
            'title': obj['title'],
            'artist': artist_name(obj),
            'tags': [t['term'] for t in (obj.get('tags') or []) if t.get('term')],
            'timeline': obj.get('isTimelineWork') is True,
            'on_view': bool((obj.get('GalleryNumber') or '').strip()),
        }

    def handle(self, *args, **options):
        self.checked = 0
        works = Artwork.objects.filter(source='met').select_related('artist')
        # 대표작만 기준으로 삼는다 -> 이 명령을 다시 돌려도 같은 작품을 고른다
        highlights = [(a.title, a.artist.name if a.artist else '') for a in works.filter(is_highlight=True)]
        highlight_ids = set(works.filter(is_highlight=True).values_list('source_id', flat=True))

        # 1. 주제 태그로 후보를 찾는다 (평면 작품이 나온 부서만)
        departments = (self.get_json(f'{API_V1}/departments') or {}).get('departments', [])
        used = {'European Paintings', 'The American Wing', 'Robert Lehman Collection', 'The Robert Lehman Collection',
                'Drawings and Prints', 'Asian Art', 'Islamic Art', 'Photographs', 'Medieval Art', 'The Cloisters'}
        cache_path = Path(options['cache']) if options['cache'] else None
        cache = json.loads(cache_path.read_text(encoding='utf8')) if cache_path and cache_path.exists() else {}
        ids = set(cache)
        if not cache.get('complete'):
            for word in [w for words in THEMES.values() for w in words]:
                for department in [d for d in departments if d['displayName'] in used]:
                    ids |= {str(i) for i in self.search_ids({'q': word, 'tags': 'true', 'hasImages': 'true', 'departmentId': department['departmentId']})}
        ids -= highlight_ids | {'complete'}
        self.stdout.write(f'[후보] {len(ids):,}점')

        # 2. 상세를 확인해 자격이 되는 작품만 남긴다
        for object_id in sorted(ids, key=int):
            if object_id not in cache:
                cache[object_id] = self.summary(object_id)
                if cache_path and self.checked % CACHE_EVERY == 0:
                    cache_path.write_text(json.dumps(cache, ensure_ascii=False), encoding='utf8')
        cache['complete'] = True
        if cache_path:
            cache_path.write_text(json.dumps(cache, ensure_ascii=False), encoding='utf8')
        rows = {int(i): cache[i] for i in ids if cache[i]['technique']}

        # 3. 기준대로 고른다
        picked = select_works(rows, highlights)
        highlight_artists = {artist for _, artist in highlights if artist}
        themes = Counter(theme for i in picked for theme in themes_of(rows[i]['tags']))
        self.stdout.write(f'[선정] 자격 통과 {len(rows):,}점 중 {len(picked)}점')
        self.stdout.write(f'  마음: ' + ' / '.join(f'{theme} {themes[theme]}' for theme in THEMES))
        self.stdout.write(f'  순위: {dict(sorted(Counter(rank_of(rows[i], highlight_artists) for i in picked).items()))}')
        if options['dry_run']:
            return

        # 4. 고른 작품의 상세를 다시 받아 저장한다 (요약에는 연도·재료·이미지 주소가 없다)
        existing = set(works.values_list('source_id', flat=True))
        saved = 0
        for object_id in picked:
            if str(object_id) in existing:
                continue
            obj, technique = self.detail(object_id)
            if not technique:
                self.stdout.write(f'[건너뜀] {object_id} 상세를 다시 받지 못했거나 자격이 바뀌었다')
                continue
            self.save(obj, technique)
            saved += 1
        counts = Counter(Artwork.objects.values_list('technique', flat=True))
        self.stdout.write('  기법: ' + ' / '.join(f'{name} {counts[key]}' for key, name in GROUP_NAMES.items()))
        self.stdout.write(self.style.SUCCESS(f'새로 저장 {saved}점, 전체 {Artwork.objects.count()}점'))
