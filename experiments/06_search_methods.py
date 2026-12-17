"""06_search_methods.py : 마음 → 작품 검색 방법 비교 (WBS 2.4 보완, 2.5 준비)

05 에서 임베딩 문서는 B(기본 정보 + 분위기 설명)로 정했다. 하지만 결과가 덜 그럴듯했다:
제목 단어에 끌려가고('awakened mind' 서예), 검색어는 추상적인 감정 단어인데 작품 설명은 장면 묘사라 말투가 다르다.

비교하는 방법 (위에서부터 하나씩 더한다)
    0_검색어    지금 방식: 영어 검색어 2~3개 -> B 문서
    1_장면      마음을 '어울리는 그림의 장면 묘사'로 바꿔 -> B 문서
    2_장면M     장면 묘사 -> 분위기 설명만 담은 M 문서 (제목·작가·태그를 뺀다)
    3_정서      2 + 밝기·긴장도가 먼 작품 감점, 민감 작품 제외
    4_재선택20  3 의 상위 20점 중 LLM 이 설명을 읽고 5점 고르기
    5_재선택60  상위 60점 중 고르기
    7_B30       후보를 M 이 아니라 DB 에 저장하는 B 문서에서 30점 뽑아 고르기 (실제로 쓸 조합)
    8_M30       같은 조건에서 M 문서
    6_전체      검색 없이 민감 작품만 뺀 전체에서 고르기 (검색이 얼마나 놓치는지 보는 상한선)
채점: gpt-4.1-mini 가 문장과 그림만 보고(어느 방법이 골랐는지 모르게) 1~5점. 방법끼리 비교하는 용도이고 최종 판정은 사람이 한다.
튜닝용 10문장(05 와 같음)과 확인용 새 10문장을 나눠, 한쪽에만 맞춘 방법인지 본다.

사용 예시 (프로젝트 루트에서): backend/venv_backend/Scripts/python -X utf8 experiments/06_search_methods.py
"""

import html
import importlib.util
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

# 05 의 질의·문서 함수를 그대로 쓴다 (파일 이름이 숫자로 시작해 일반 import 가 안 된다). Django 설정도 05 가 한다
spec = importlib.util.spec_from_file_location('search_ab', Path(__file__).with_name('05_search_ab.py'))
ab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ab)

from artworks.llm import embed_texts, parse_json, run_llm  # noqa: E402
from artworks.management.commands.describe_moods import image_data_url  # noqa: E402

# ------------------------------------------------------------
# 설정
# ------------------------------------------------------------

CACHE = ab.OUTPUT / 'search_methods_cache.json'
TOP_K = 5
# LLM 이 다시 고를 후보: (문서, 후보 수). 1000 = 전체
POOLS = {'4_재선택20': ('M', 20), '5_재선택60': ('M', 60), '6_전체': ('M', 1000), '7_B30': ('B', 30), '8_M30': ('M', 30)}
MOOD_WEIGHT = 0.04     # 밝기·긴장도 1 차이마다 뺄 점수 (상위 20점의 유사도 차이가 보통 0.1 안팎이라 순위를 바꿀 만한 크기)
WORKERS = 8
GOOD = 4               # 채점 4점 이상이면 '어울린다'
JUDGE_MODEL = 'gpt-4.1-mini'   # 고르는 모델(gpt-6-luna)과 다른 계열 -> 자기 선택을 후하게 채점하지 않게

TUNE = ab.QUERIES
CHECK = [
    '친구와 다투고 나서 하루 종일 마음이 불편하다',
    '시험이 끝나서 홀가분하다',
    '요즘 잠이 잘 오지 않는다',
    '창밖을 멍하니 바라보고 싶은 오후다',
    '앞으로 어떻게 살아야 할지 막막하다',
    '어릴 때 살던 동네가 문득 그립다',
    '사소한 일에 자꾸 화가 난다',
    '좋아하는 사람이 생겨서 자꾸 웃음이 난다',
    '열심히 했는데 결과가 좋지 않아 허탈하다',
    '이불 속에서 나가고 싶지 않은 겨울 아침이다',
]

SCENE_PROMPT = """아래 문장을 적은 사람이 "내 마음 같다"고 느낄 그림을 떠올리고 JSON으로만 답하시오.
{{"scene": "...", "valence": 1~5, "arousal": 1~5, "mood_keywords": ["...", "...", "..."]}}

- scene: 그 그림의 색, 빛, 구도, 인물이나 풍경, 분위기를 영어 2~3문장으로 묘사한다. 감정 이름만 늘어놓지 말고 눈에 보이는 장면으로 쓴다. painting, artwork 같은 말은 쓰지 않는다
- valence: 그림의 정서. 1 비탄·공포 / 2 슬픔·쓸쓸함·불안 / 3 담담함 / 4 평화롭고 편안함 / 5 기쁨·생기
- arousal: 화면의 움직임과 긴장. 1 멈춘 듯 고요함 / 2 차분함 / 3 보통 / 4 강함 / 5 격렬함
- mood_keywords: 한국어 분위기 키워드 3개

<문장>{mood}</문장>"""

PICK_PROMPT = """아래 문장을 적은 사람이 "내 마음 같다"고 느낄 작품 5점을 후보에서 골라 JSON으로만 답하시오.
{{"picks": [번호, 번호, 번호, 번호, 번호]}}

- 어울리는 순서로 쓴다. 제목의 단어가 아니라 장면과 분위기로 고른다

<문장>{mood}</문장>
<후보>
{candidates}
</후보>"""

JUDGE_PROMPT = """어떤 사람이 오늘의 마음을 아래처럼 적었다. 이 그림을 보여 주면 "내 마음 같다" 하고 느낄지 채점해 JSON으로만 답하시오.
{{"score": 1~5}}

1 전혀 상관없거나 거슬린다 / 2 억지로 연결해야 한다 / 3 어느 정도 통한다 / 4 잘 어울린다 / 5 바로 내 마음 같다

<문장>{mood}</문장>"""


def ask(prompt, check, tries=3, **kwargs):
    """LLM 에 묻고 check 를 통과한 JSON 을 돌려준다. 형식이 틀리거나 오류면 다시 묻고, 끝내 실패하면 None"""
    for attempt in range(tries):
        try:
            result = parse_json(run_llm(prompt, **kwargs)[0])
            if isinstance(result, dict) and check(result):
                return result
        except Exception as err:
            print(f'[재시도 {attempt + 1}] {type(err).__name__}: {str(err)[:80]}')
            time.sleep(2)
    return None


def main():
    artworks = list(ab.Artwork.objects.exclude(mood_description='').select_related('artist').order_by('id'))
    moods = TUNE + CHECK
    base = ab.build(artworks)
    cache = json.loads(CACHE.read_text(encoding='utf8')) if CACHE.exists() else {'scene': {}, 'pick': {}, 'judge': {}, 'words': {}}

    def save():
        CACHE.write_text(json.dumps(cache, ensure_ascii=False), encoding='utf8')

    # 1. 작품 벡터 B, M 과 질의 해석
    if 'M' not in cache:
        cache['M'] = embed_texts([a.mood_description for a in artworks])
    B, M = ab.normalize(base['B']), ab.normalize(cache['M'])
    is_score = lambda v: isinstance(v, int) and 1 <= v <= 5
    for mood in moods:
        if mood not in cache['words']:
            if mood in base['queries']:
                cache['words'][mood] = base['queries'][mood]['vector']
            else:
                r = ask(ab.INTERPRET_PROMPT.format(mood=mood), lambda r: r.get('queries'))
                cache['words'][mood] = embed_texts(['; '.join(r['queries'])])[0]
        if mood not in cache['scene']:
            r = ask(SCENE_PROMPT.format(mood=mood), lambda r: r.get('scene') and is_score(r.get('valence')) and is_score(r.get('arousal')))
            cache['scene'][mood] = {**r, 'vector': embed_texts([r['scene']])[0]}
    save()

    # 2. 방법마다 상위 5점
    valence = np.array([a.valence for a in artworks])
    arousal = np.array([a.arousal for a in artworks])
    sensitive = np.array([a.is_sensitive for a in artworks])
    top = lambda scores, k=TOP_K: [int(i) for i in np.argsort(scores)[::-1][:k]]
    results = {}
    seconds = {}
    for mood in moods:
        s = cache['scene'][mood]
        scene = ab.normalize(s['vector'])
        penalty = MOOD_WEIGHT * (abs(valence - s['valence']) + abs(arousal - s['arousal'])) + sensitive * 1.0
        fitted = {'M': M @ scene - penalty, 'B': B @ scene - penalty}
        ids = {a.source_id: i for i, a in enumerate(artworks)}
        picked = {}
        for method, (document, size) in POOLS.items():
            key = f'{method}|{mood}'
            pool = [i for i in top(fitted[document], size) if not sensitive[i]]
            if key not in cache['pick']:
                lines = '\n'.join(f'{n}. {artworks[i].mood_description}' for n, i in enumerate(pool, 1))
                start = time.time()
                r = ask(PICK_PROMPT.format(mood=mood, candidates=lines),
                        lambda r: len(set(r.get('picks', []))) == TOP_K and all(isinstance(n, int) and 1 <= n <= len(pool) for n in r['picks']))
                cache['pick'][key] = [artworks[pool[n - 1]].source_id for n in r['picks']] if r else None
                seconds.setdefault(method, []).append(time.time() - start)
                save()
            picked[method] = [ids[p] for p in cache['pick'][key]] if cache['pick'][key] else pool[:TOP_K]
        results[mood] = {
            '0_검색어': top(B @ ab.normalize(cache['words'][mood])),
            '1_장면': top(B @ scene),
            '2_장면M': top(M @ scene),
            '3_정서': top(fitted['M']),
            **picked,
        }
    for method, values in seconds.items():
        print(f'[시간] {method} 고르기 평균 {np.mean(values):.1f}초, 최대 {max(values):.1f}초')

    # 3. 채점: 같은 (문장, 작품)은 한 번만 -> 방법끼리 같은 점수로 비교된다
    pairs = {(mood, i) for mood in moods for tops in results[mood].values() for i in tops}
    todo = [(mood, i) for mood, i in sorted(pairs) if f'{mood}|{artworks[i].source_id}' not in cache['judge']]
    print(f'[채점] {len(pairs)}쌍 중 {len(todo)}쌍')

    def judge(pair):
        mood, i = pair
        r = ask(JUDGE_PROMPT.format(mood=mood), lambda r: is_score(r.get('score')), image_url=image_data_url(artworks[i]), model=JUDGE_MODEL, reasoning=None)
        return f'{mood}|{artworks[i].source_id}', r and r['score']

    with ThreadPoolExecutor(WORKERS) as pool_:
        for key, score in pool_.map(judge, todo):
            if score:
                cache['judge'][key] = score
    save()
    score_of = lambda mood, i: cache['judge'].get(f'{mood}|{artworks[i].source_id}', 0)

    # 4. 결과: 평균, 4점 이상 비율, 그럴듯한 질의 수(5점 중 3점 이상이 4점 이상), 서로 다른 작품 수
    for name, group in (('튜닝용', TUNE), ('확인용', CHECK)):
        print(f'\n[{name} 10문장]  평균 / 어울림 비율 / 그럴듯한 문장 / 공감 2점 평균 / 서로 다른 작품')
        for method in results[TUNE[0]]:
            rows = [[score_of(m, i) for i in results[m][method]] for m in group]
            flat = [x for r in rows for x in r]
            unique = len({i for m in group for i in results[m][method]})
            print(f'  {method:8} {np.mean(flat):.2f} / {np.mean([x >= GOOD for x in flat]):.0%} / '
                  f'{sum(sum(x >= GOOD for x in r) >= 3 for r in rows)} / {np.mean([r[:2] for r in rows]):.2f} / {unique}')

    # 5. 사람이 볼 보고서
    sections = []
    for number, mood in enumerate(moods, 1):
        body = ''.join(
            f'<h3>{method[2:]}</h3><div class="row">' + ''.join(ab.card(artworks[i], score_of(mood, i)) for i in results[mood][method]) + '</div>'
            for method in ('0_검색어', '7_B30', '8_M30'))
        sections.append(f'<section><h2>{number}. {html.escape(mood)}</h2><p>{html.escape(cache["scene"][mood]["scene"])}</p>{body}</section>')
    style = ab_style()
    (ab.OUTPUT / 'search_methods.html').write_text(
        f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>검색 방법 비교</title><style>{style}</style></head><body>'
        f'<h1>검색 방법 비교</h1><p>작품 아래 첫 숫자는 AI 채점(1~5)</p>{"".join(sections)}</body></html>', encoding='utf8')
    (ab.OUTPUT / 'search_methods.json').write_text(json.dumps(
        {m: {k: [artworks[i].source_id for i in v] for k, v in r.items()} for m, r in results.items()}, ensure_ascii=False), encoding='utf8')


def ab_style():
    """보고서 CSS"""
    return ("body{font-family:'Malgun Gothic',sans-serif;margin:40px;color:#1d1d1f}h2{margin-top:48px}h3{font-size:14px;color:#6e6e73}"
            '.row{display:flex;gap:12px}.card{width:190px;display:flex;flex-direction:column;gap:4px;font-size:12px}'
            '.card img{width:190px;height:190px;object-fit:contain;background:#f5f5f7}.card span{color:#6e6e73}')


if __name__ == '__main__':
    main()


# 결론 (12/17, gpt-6-luna. 튜닝용 10문장 / 확인용 새 10문장에서 '어울림' 비율):
# - 0_검색어 58% / 52%, 1_장면 60% / 48%, 2_장면M 56% / 46% -> 말투를 맞추는 것만으로는 나아지지 않았다
# - 3_정서 62% / 56% -> 조금 나아진다. 종교 수난 장면이 몰리는 문제는 민감 작품 제외로 풀린다
# - 4_재선택20 76% / 74%, 5_재선택60 70% / 76%, 6_전체 70% / 68% -> 효과는 LLM 재선택에서 나온다. 후보 수 차이는 오차 수준
# - 7_B30 84% / 76% (그럴듯한 문장 9 / 8), 8_M30 78% / 68% -> B 문서 + 후보 30점으로 확정. 재선택 1회에 약 3초
# - 2.4 판정: Go (10문장 중 7개 이상)
# - 약한 마음: 화(17), 연애의 설렘(18), 새로운 시작(4), 겨울 이불 속(20) -> 어울리는 작품 자체가 적다
# - 남은 문제: 무거운 마음에 같은 작품이 되풀이되고, 누드가 섞인다 (is_sensitive 는 누드를 거르지 않는다)
