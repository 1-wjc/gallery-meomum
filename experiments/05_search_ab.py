"""05_search_ab.py : 한국어 질의 10개 검색 테스트 (WBS 2.4 Go / No-Go) + 임베딩 문서 A/B 비교

A: 작품 기본 정보 (제목·작가·연도·분류·기법·재료·주제 태그) — 계획서 4-6
B: A + 분위기 설명 (describe_moods 가 만든 mood_description) — 제안서 3-1
같은 질의를 같은 검색어 벡터로 A·B 에서 찾아 상위 5점을 나란히 보여 준다.
판정: 질의마다 어느 쪽이 마음에 더 맞는지 사람이 고른다. 10개 중 6개 이상에서 B 가 나으면 B 채택 (12/11 합의)
Go / No-Go: 채택한 쪽에서 10개 중 7개 이상이 그럴듯하면 Go (계획서 5장)

질의 해석(마음 → 영어 검색어)은 계획서 4-7 프롬프트 초안 그대로 쓴다. 질의는 테스트용으로 직접 쓴 문장이다.

사용 예시 (프로젝트 루트에서, 백엔드 가상환경):
    backend/venv_backend/Scripts/python -X utf8 experiments/05_search_ab.py
    -> experiments/output/search_ab.html 을 브라우저로 열어 판정
"""

import html
import json
import os
import sys
from pathlib import Path

import django
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.conf import settings  # noqa: E402  (django.setup 뒤에 import 해야 한다)

from artworks.llm import embed_texts, parse_json, run_llm  # noqa: E402
from artworks.models import Artwork  # noqa: E402

# ------------------------------------------------------------
# 설정
# ------------------------------------------------------------

OUTPUT = ROOT / 'experiments' / 'output'
CACHE = OUTPUT / 'search_ab_cache.json'   # 작품 임베딩·질의 해석 결과 -> 다시 돌릴 때 GMS 를 또 부르지 않는다
TOP_K = 5

# 입장 화면 감정 카드(지친 하루·복잡한 생각·그리움·설렘·무기력·고요함)와 그 밖의 마음
QUERIES = [
    '오늘은 하루 종일 지쳐서 아무 말도 하고 싶지 않다',
    '머릿속이 복잡하고 생각이 멈추지 않는다',
    '멀리 있는 가족이 보고 싶다',
    '새로운 일을 앞두고 설레면서도 조금 떨린다',
    '아무것도 하기 싫고 의욕이 없다',
    '조용한 곳에서 혼자 가만히 있고 싶다',
    '실수한 일이 자꾸 떠올라 마음이 무겁다',
    '오랜만에 기분 좋은 하루를 보냈다',
    '사람들 속에 있어도 혼자인 것 같다',
    '비 오는 날처럼 차분하고 조금 쓸쓸하다',
]

# 계획서 4-7 마음 해석 프롬프트 초안
INTERPRET_PROMPT = """아래 문장의 분위기를 읽고, 미술 작품 검색에 쓸 영어 검색어 2~3개와 한국어 분위기 키워드 3개를 만드시오.
JSON으로만 답하시오: {{"queries": [...], "mood_keywords": [...]}}

<문장>{mood}</문장>"""


def document_a(artwork):
    """작품 기본 정보를 한 문장으로 묶는다 -> 'Wheat Field with Cypresses. Vincent van Gogh, 1889. Paintings, Oil on canvas. Subjects: ...'"""
    artist = artwork.artist.name if artwork.artist else 'Unknown artist'
    tags = ', '.join(artwork.tags) or 'none'
    return f'{artwork.title}. {artist}, {artwork.year}. {artwork.classification}, {artwork.medium}. Subjects: {tags}.'


def document_b(artwork):
    """A 뒤에 분위기 설명을 붙인다"""
    return f'{document_a(artwork)} Mood: {artwork.mood_description}'


def normalize(matrix):
    """행마다 길이 1로 맞춘다 -> 내적이 곧 코사인 유사도"""
    matrix = np.asarray(matrix, dtype=np.float32)
    return matrix / np.linalg.norm(matrix, axis=-1, keepdims=True)


# ------------------------------------------------------------
# 1. 작품 임베딩 A·B 와 질의 해석 (캐시)
# ------------------------------------------------------------

def build(artworks):
    cache = json.loads(CACHE.read_text(encoding='utf8')) if CACHE.exists() else {}
    ids = [a.source_id for a in artworks]
    if cache.get('ids') != ids:
        print(f'[임베딩] 작품 {len(artworks)}점 x A·B')
        cache = {'ids': ids, 'A': embed_texts([document_a(a) for a in artworks]),
                 'B': embed_texts([document_b(a) for a in artworks]), 'queries': {}}
    for mood in QUERIES:
        if mood in cache['queries']:
            continue
        result = parse_json(run_llm(INTERPRET_PROMPT.format(mood=mood))[0])
        if not result or not result.get('queries'):
            print(f'[해석 실패] {mood}')
            continue
        # 검색어 2~3개를 한 문장으로 묶어 임베딩 1회 (계획서: 전시 1회에 검색어 임베딩 1회)
        text = '; '.join(result['queries'])
        cache['queries'][mood] = {**result, 'vector': embed_texts([text])[0]}
        print(f'[해석] {mood} -> {text} / {result.get("mood_keywords")}')
    OUTPUT.mkdir(exist_ok=True)
    CACHE.write_text(json.dumps(cache), encoding='utf8')
    return cache


# ------------------------------------------------------------
# 2. 검색과 보고서
# ------------------------------------------------------------

def card(artwork, score):
    """작품 1점의 HTML 카드 (썸네일·제목·작가·점수·분위기 정보)"""
    src = (Path(settings.MEDIA_ROOT) / artwork.image.name).as_uri() if artwork.image else artwork.source_image_url
    artist = artwork.artist.name if artwork.artist else '작가 미상'
    mood = f'밝기 {artwork.valence} · 긴장 {artwork.arousal}{" · 민감" if artwork.is_sensitive else ""}'
    return (f'<div class="card"><img src="{src}" loading="lazy"><b>{html.escape(artwork.title[:60])}</b>'
            f'<span>{html.escape(artist)} · {html.escape(artwork.year)}</span><span>{score:.3f} · {mood}</span></div>')


def main():
    artworks = list(Artwork.objects.exclude(mood_description='').select_related('artist').order_by('id'))
    print(f'[데이터] 분위기 정보가 있는 작품 {len(artworks)}점')
    cache = build(artworks)
    vectors = {k: normalize(cache[k]) for k in ('A', 'B')}

    rows = []
    for number, mood in enumerate(QUERIES, 1):
        if mood not in cache['queries']:
            continue
        q = cache['queries'][mood]
        query_vector = normalize(q['vector'])
        print(f'\n[질의 {number}] {mood}  ->  {"; ".join(q["queries"])}')
        cells = {}
        tops = {}
        for key in ('A', 'B'):
            scores = vectors[key] @ query_vector
            top = np.argsort(scores)[::-1][:TOP_K]
            tops[key] = {artworks[i].source_id for i in top}
            print(f'  {key}: ' + ' | '.join(f'{artworks[i].title[:30]} ({scores[i]:.3f})' for i in top))
            cells[key] = ''.join(card(artworks[i], scores[i]) for i in top)
        overlap = len(tops['A'] & tops['B'])
        rows.append(
            f'<section><h2>{number}. {html.escape(mood)}</h2>'
            f'<p>검색어: {html.escape("; ".join(q["queries"]))} · 키워드: {html.escape(", ".join(q.get("mood_keywords", [])))}'
            f' · 겹친 작품 {overlap}/{TOP_K}</p>'
            f'<h3>A (기본 정보)</h3><div class="row">{cells["A"]}</div>'
            f'<h3>B (기본 정보 + 분위기 설명)</h3><div class="row">{cells["B"]}</div>'
            f'<p class="judge">판정: A / B / 비슷 · 그럴듯한가: 예 / 아니오</p></section>'
        )

    page = f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>검색 A/B 비교</title>
<style>
body {{ font-family: -apple-system, 'Malgun Gothic', sans-serif; margin: 40px; color: #1d1d1f; }}
h1 {{ font-weight: 600; }} h2 {{ margin-top: 48px; font-weight: 600; }} h3 {{ font-size: 14px; color: #6e6e73; font-weight: 500; }}
.row {{ display: flex; gap: 12px; }}
.card {{ width: 190px; display: flex; flex-direction: column; gap: 4px; font-size: 12px; }}
.card img {{ width: 190px; height: 190px; object-fit: contain; background: #f5f5f7; }}
.card span {{ color: #6e6e73; }} .judge {{ color: #0071e3; }}
</style></head><body>
<h1>한국어 질의 10개 · 임베딩 문서 A/B</h1>
<p>질의마다 어느 쪽 작품이 마음에 더 맞는지 고른다. 10개 중 6개 이상에서 B가 나으면 B 채택. 채택한 쪽에서 7개 이상 그럴듯하면 Go.</p>
{''.join(rows)}
</body></html>"""
    report = OUTPUT / 'search_ab.html'
    report.write_text(page, encoding='utf8')
    print(f'\n[보고서] {report}')


if __name__ == '__main__':
    main()
