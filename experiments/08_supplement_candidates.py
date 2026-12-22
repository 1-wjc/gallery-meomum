"""08_supplement_candidates.py : 보충 수집 기준을 정하려고, 부족한 마음의 주제 태그를 가진 Met 작품이 기준별로 몇 점 나오는지 센다 (저장하지 않음)

하이라이트 450점은 명세서 NF1303(500점 이상)에 50점 모자라고, 화·설렘·새로운 시작·겨울에 어울리는 작품이 적다 (계획서 4-6, 10장).
하이라이트가 아닌 작품에서 채우려면 '어느 작품까지 받을지'를 가를 객관적인 신호가 필요하다 -> 신호별로 수를 세어 비교한다.

- 후보: 갈래별 주제 태그(THEMES)로 평면 작품이 있는 부서(DEPARTMENTS)를 검색한 결과
- 1차와 같은 규칙: 퍼블릭 도메인 + 원본 이미지 + 제목 + 벽에 걸 평면 + 기법 묶음 (collect_met 의 detail 을 그대로 쓴다)
- 태그는 작품 상세의 tags 에 그 낱말이 정확히 있어야 한다 (검색은 비슷한 낱말도 돌려준다)
- 인지도 신호: 미술사 연표 수록(isTimelineWork), 전시 중(GalleryNumber), 하이라이트 작가(DB 에 있는 작가)

사용 예시 (프로젝트 루트에서):
    backend/venv_backend/Scripts/python experiments/08_supplement_candidates.py --count-only
    backend/venv_backend/Scripts/python experiments/08_supplement_candidates.py --cache 08_details.json
"""

import argparse
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

# backend 의 Django 설정·수집 명령을 그대로 쓴다
BACKEND = Path(__file__).resolve().parent.parent / 'backend'
sys.path.insert(0, str(BACKEND))
os.chdir(BACKEND)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django  # noqa: E402

django.setup()

from artworks.management.commands.collect_met import Command  # noqa: E402
from artworks.models import Artist, Artwork  # noqa: E402
from artworks.techniques import GROUP_NAMES, artist_name  # noqa: E402

# ------------------------------------------------------------
# 설정
# ------------------------------------------------------------

# 부족한 마음 갈래 -> Met 주제 태그 (태그 낱말은 12/22 에 검색 결과가 있는 것만 골랐다. Sunrise·Sunset·Kissing 은 0건)
THEMES = {
    '겨울': ['Winter', 'Snow'],
    '새로운 시작': ['Spring', 'Dawn', 'Morning'],
    '설렘': ['Couples', 'Lovers', 'Dancing'],
    '화·격한 마음': ['Storms', 'Waves', 'Fire', 'Anger', 'Volcanoes'],
    '쓸쓸함(공감 자리)': ['Night', 'Rain', 'Evening', 'Moon'],
}
# 1차 수집에서 평면 작품이 나온 부서 (부서 id: 이름)
DEPARTMENTS = {
    11: 'European Paintings',
    1: 'The American Wing',
    15: 'Robert Lehman Collection',
    9: 'Drawings and Prints',
    6: 'Asian Art',
    14: 'Islamic Art',
    19: 'Photographs',
    17: 'Medieval Art',
    7: 'The Cloisters',
}
SIGNALS = ['연표 수록', '전시 중', '하이라이트 작가']
PER_ARTIST = 2   # 보충에서 작가 한 명에게 받을 최대 수 (쏠림 확인용)


def signals_of(obj, highlight_artists):
    """작품 상세를 받아 인지도 신호 이름의 집합을 돌려준다"""
    found = set()
    if obj.get('isTimelineWork') is True:
        found.add('연표 수록')
    if (obj.get('GalleryNumber') or '').strip():
        found.add('전시 중')
    if artist_name(obj) in highlight_artists:
        found.add('하이라이트 작가')
    return found


def main():
    sys.stdout.reconfigure(encoding='utf8')   # 윈도우 콘솔(cp949)에서 작가 이름의 é·ü 를 찍을 수 있게
    parser = argparse.ArgumentParser()
    parser.add_argument('--count-only', action='store_true', help='검색 결과 수만 세고 작품 상세는 받지 않는다')
    parser.add_argument('--cache', type=str, default='', help='받은 작품 상세를 적어 둘 JSON 경로 (다시 돌릴 때 이어서 받는다)')
    args = parser.parse_args()

    cmd = Command()   # 수집 명령의 API 호출·판단 로직을 재사용
    cmd.checked = 0
    existing = set(Artwork.objects.filter(source='met').values_list('source_id', flat=True))
    highlight_artists = set(Artist.objects.values_list('name', flat=True))

    # 1. 갈래·태그·부서마다 검색해 후보 ID 를 모은다
    tag_ids = defaultdict(set)   # 태그 -> objectID 집합
    for theme, tags in THEMES.items():
        for tag in tags:
            for department_id in DEPARTMENTS:
                tag_ids[tag] |= set(cmd.search_ids({'q': tag, 'tags': 'true', 'hasImages': 'true', 'departmentId': department_id}))
            tag_ids[tag] -= {int(i) for i in existing}
            print(f'[검색] {theme} / {tag}: {len(tag_ids[tag])}점')
    all_ids = sorted(set().union(*tag_ids.values()))
    print(f'[후보] 겹치는 것을 빼고 {len(all_ids):,}점 (이미 넣은 하이라이트 제외)')
    if args.count_only:
        return

    # 2. 작품 상세를 받아 1차와 같은 규칙으로 걸러낸다
    cache_path = Path(args.cache).resolve() if args.cache else None
    cache = json.loads(cache_path.read_text(encoding='utf8')) if cache_path and cache_path.exists() else {}
    usable = {}   # objectID -> 요약
    for n, object_id in enumerate(all_ids, 1):
        row = cache.get(str(object_id))
        if row is None:
            obj, technique = cmd.detail(object_id)
            row = {'technique': None}
            if obj and technique:
                row = {
                    'technique': technique,
                    'title': obj['title'],
                    'artist': artist_name(obj),
                    'tags': [t['term'] for t in (obj.get('tags') or []) if t.get('term')],
                    'signals': sorted(signals_of(obj, highlight_artists)),
                    'on_view': bool((obj.get('GalleryNumber') or '').strip()),
                    'highlight': obj.get('isHighlight') is True,
                }
            cache[str(object_id)] = row
            if cache_path and cmd.checked % 100 == 0:
                cache_path.write_text(json.dumps(cache, ensure_ascii=False), encoding='utf8')
        if row['technique']:
            usable[object_id] = row
        if n % 200 == 0:
            print(f'  확인 {n:,} / {len(all_ids):,} — 규칙 통과 {len(usable)}점', flush=True)
    if cache_path:
        cache_path.write_text(json.dumps(cache, ensure_ascii=False), encoding='utf8')
    print(f'[규칙 통과] {len(usable):,}점 (퍼블릭 도메인 + 이미지 + 벽에 걸 평면 + 기법 묶음)')

    # 3. 갈래마다 신호별 수를 센다 (태그가 정확히 있는 작품만)
    print('\n[갈래별] 규칙 통과 / 신호별 수 (괄호는 작가당 2점까지만 셌을 때)')
    chosen = {}   # 연표 수록 기준으로 고른 작품 (갈래가 겹치면 먼저 나온 갈래에 넣는다)
    for theme, tags in THEMES.items():
        rows = {i: r for i, r in usable.items() if set(tags) & set(r['tags'])}
        line = [f'{theme}: 통과 {len(rows)}']
        for signal in SIGNALS:
            hit = {i: r for i, r in rows.items() if signal in r['signals']}
            per_artist = Counter()
            capped = 0
            for i in sorted(hit):
                key = hit[i]['artist'] or f'미상-{i}'
                if per_artist[key] < PER_ARTIST:
                    per_artist[key] += 1
                    capped += 1
            line.append(f'{signal} {len(hit)}({capped})')
        both = [i for i, r in rows.items() if {'연표 수록', '전시 중'} <= set(r['signals'])]
        either = [i for i, r in rows.items() if {'연표 수록', '전시 중'} & set(r['signals'])]
        line.append(f'연표+전시 중 {len(both)}')
        line.append(f'연표 또는 전시 중 {len(either)}')
        print('  ' + ' / '.join(line))
        for i, r in rows.items():
            if '연표 수록' in r['signals']:
                chosen.setdefault(i, (theme, r))

    # 4. '연표 수록' 기준으로 고르면 어떤 구성이 되는지 본다
    print(f'\n[연표 수록 기준] 겹치는 것을 빼고 {len(chosen)}점')
    print('  갈래:', dict(Counter(theme for theme, _ in chosen.values())))
    print('  기법:', {GROUP_NAMES[k]: v for k, v in Counter(r['technique'] for _, r in chosen.values()).items()})
    artists = Counter(r['artist'] or '(작가 미상)' for _, r in chosen.values())
    print('  작품이 많은 작가:', ', '.join(f'{name} {count}' for name, count in artists.most_common(12)))
    print('  전시 중:', sum(r['on_view'] for _, r in chosen.values()), '/ 하이라이트 작가:', sum('하이라이트 작가' in r['signals'] for _, r in chosen.values()))
    capped = sum(min(count, PER_ARTIST) for name, count in artists.items() if name != '(작가 미상)') + artists['(작가 미상)']
    print(f'  작가당 {PER_ARTIST}점까지만 받으면 {capped}점')
    for theme in THEMES:
        titles = [f"{r['title'][:40]} ({r['artist'] or '미상'})" for t, r in chosen.values() if t == theme][:6]
        print(f'  {theme} 예: ' + ' | '.join(titles))
    print(f'\n[끝] 작품 상세 확인 {cmd.checked:,}점')


if __name__ == '__main__':
    main()


# 결론 (12/22, 후보 3,176점 전수 확인):
# - 자격 통과 1,775점 (판화 926, 동양 504, 수채·소묘 178, 유화 110, 사진 57) -> 다 받으면 판화로 쏠린다
# - 연표 수록만 쓰면 60점, 그중 새로운 시작은 3점 -> 신호 하나로는 부족해 순위(연표 -> 전시 중 -> 대표작 작가 -> 그 밖)로 쓴다
# - 연표 수록이 하이라이트와 가장 비슷한 신호다: 대표작 표본 45점 중 응답을 받은 38점에서 연표 30, 전시 중 22
# - 마음마다 40점, 작가당 2점으로 647점, 눈으로 보고 10점을 빼 637점 (목표 수별 비교 표는 계획서 3장)
# -> 확정한 규칙은 backend/artworks/themes.py, 수집은 collect_themes. 목표 수를 바꿔 보려면 themes.py 의 QUOTA 를 고치고 --dry-run
