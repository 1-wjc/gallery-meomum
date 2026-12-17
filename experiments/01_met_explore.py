"""01_met_explore.py : Met Collection API 탐색 — 수집 기준(부서·분류·수량)을 정하기 위한 표본 조사

부서마다 작품을 무작위로 뽑아 퍼블릭 도메인 비율, 원본 이미지 유무, 분류 분포, 작가 정보 유무를 본다.
결과로 WBS 2.1 수집 명령(collect_met)의 부서별 목표 수량과 허용 분류를 정한다.

사용 예시 (프로젝트 루트에서):
    backend/venv_backend/Scripts/python experiments/01_met_explore.py
    backend/venv_backend/Scripts/python experiments/01_met_explore.py --sample 50
"""

import argparse
import random
import time
from collections import Counter

import requests

# ------------------------------------------------------------
# 설정
# ------------------------------------------------------------

API_URL = 'https://collectionapi.metmuseum.org/public/collection/v1'
# 0.1초 간격에서 403(자동 접근 차단)이 났다 -> 간격을 늘리고 403 이면 기다렸다 다시 시도
SLEEP = 0.5          # 요청 사이 간격(초)
RETRY_WAITS = [3, 6, 12]   # 403 일 때 기다릴 시간(초)
HEADERS = {'User-Agent': 'gallery-meomum-student-project/0.1'}
SEED = 42            # 다시 돌려도 같은 표본이 나오게 고정
# 액자에 걸 수 있는 평면 작품이 많을 것으로 보이는 부서 (부서 id: 이름)
DEPARTMENTS = {
    11: 'European Paintings',
    9: 'Drawings and Prints',
    6: 'Asian Art',
    19: 'Photographs',
    15: 'The Robert Lehman Collection',
    21: 'Modern Art',
    1: 'American Decorative Arts',
}


# ------------------------------------------------------------
# API 호출
# ------------------------------------------------------------

def get_json(url, params=None):
    """url 을 GET 해 JSON 을 돌려준다. 403 이면 기다렸다 다시 시도하고, 끝내 실패하면 None"""
    for wait in RETRY_WAITS + [None]:
        try:
            response = requests.get(url, params=params, headers=HEADERS, timeout=10)
        except requests.RequestException as err:
            print(f'[접속 실패] {url} {err}')
            return None
        if response.status_code == 200:
            return response.json()
        if response.status_code == 403 and wait:
            print(f'[차단 403] {wait}초 뒤 다시 시도: {url}')
            time.sleep(wait)
            continue
        print(f'[응답 {response.status_code}] {url}')
        return None
    return None


def department_ids(department_id):
    """부서 id 를 받아 그 부서의 objectID 목록을 돌려준다"""
    data = get_json(f'{API_URL}/objects', {'departmentIds': department_id})
    return data['objectIDs'] if data and data.get('objectIDs') else []


def object_detail(object_id):
    """objectID 를 받아 작품 상세 JSON 을 돌려준다"""
    time.sleep(SLEEP)
    return get_json(f'{API_URL}/objects/{object_id}')


# ------------------------------------------------------------
# 표본 조사
# ------------------------------------------------------------

def survey(department_id, name, sample_size, rng):
    """부서 하나에서 sample_size 점을 뽑아 통계를 출력하고, 쓸 수 있는 작품 수를 돌려준다"""
    ids = department_ids(department_id)
    print(f'\n[부서 {department_id}] {name} — 전체 {len(ids):,}점')
    if not ids:
        return 0

    sample = rng.sample(ids, min(sample_size, len(ids)))
    usable = Counter()           # 퍼블릭 도메인 + 원본 이미지 있음 -> 분류별 수
    stats = Counter()
    for object_id in sample:
        obj = object_detail(object_id)
        if not obj:
            stats['실패'] += 1
            continue
        public = obj.get('isPublicDomain') is True
        has_image = bool(obj.get('primaryImage'))
        stats['퍼블릭 도메인'] += public
        stats['원본 이미지'] += has_image
        stats['작가 이름'] += bool(obj.get('artistDisplayName'))
        stats['작가 정보(display_bio)'] += bool(obj.get('artistDisplayBio'))
        if public and has_image:
            usable[obj.get('classification') or '(분류 없음)'] += 1

    n = len(sample)
    for key in ('퍼블릭 도메인', '원본 이미지', '작가 이름', '작가 정보(display_bio)', '실패'):
        print(f'  {key:<22} {stats[key]:>3} / {n}')
    total_usable = sum(usable.values())
    print(f'  쓸 수 있는 작품 (퍼블릭 도메인 + 이미지) {total_usable} / {n} -> 부서 전체 추정 {len(ids) * total_usable // max(n, 1):,}점')
    print(f'  분류: {dict(usable.most_common())}')
    return total_usable


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--sample', type=int, default=30, help='부서마다 뽑을 표본 수')
    parser.add_argument('--departments', type=int, nargs='*', help='조사할 부서 id (생략하면 전부)')
    args = parser.parse_args()

    rng = random.Random(SEED)
    targets = {k: v for k, v in DEPARTMENTS.items() if not args.departments or k in args.departments}
    print(f'[시작] 부서 {len(targets)}곳, 부서마다 {args.sample}점 표본')
    for department_id, name in targets.items():
        survey(department_id, name, args.sample, rng)
    print('\n[끝]')


if __name__ == '__main__':
    main()


# 결론 (12/11, 부서마다 20~30점 표본):
# - European Paintings(11): 쓸 수 있는 비율 97%, 거의 Paintings -> 핵심 부서
# - Drawings and Prints(9): 37%, Prints·Drawings -> 사용
# - Asian Art(6): 80% 이지만 도자기·옥 등 입체물이 많다 -> Paintings·Prints 만
# - Photographs(19): 25%, Photographs -> 사용
# - Robert Lehman(15): 액자틀·금속공예가 섞임 -> Paintings·Drawings 만 소량
# - Modern Art(21): 퍼블릭 도메인 0% -> 제외 / American Decorative Arts(1): 분류 없는 공예품 -> 제외
# - 0.1초 간격에서 403(자동 접근 차단) -> 0.5초 간격 + 403 이면 3·6·12초 기다렸다 다시 시도
# -> collect_met: 모든 부서의 하이라이트 중 벽에 걸 평면 작품만 (판단 규칙은 artworks/techniques.py)
