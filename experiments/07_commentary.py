"""07_commentary.py : 해설·전시 제목·카드 한 줄을 어떻게 부를지 비교한다 (WBS 2.8 준비)

전시 1회 생성은 20초 안에 끝나야 한다 (NF05). 큐레이션이 5~9초를 쓰므로 해설과 제목에 남는 시간은 약 10초다.
해설을 작품마다 따로 부르면 호출이 작품 수만큼 늘어난다 -> 묶어 부르는 방법과 걸린 시간·결과를 비교한다.

비교하는 방법 (작품 6점 기준. 전시 작품 수가 5점이든 6점이든 같은 코드로 돈다)
    A_개별      해설을 작품마다 1번씩 차례로 + 제목 1번
    B_묶음      해설을 1번에 모두 + 제목 1번
    C_한번에    해설과 제목을 1번에 모두
확인하는 것: 걸린 시간, 형식을 지킨 비율, 정보에 없는 사실을 지어내는지 (출력을 사람이 읽는다)

사용 예시 (프로젝트 루트에서, 백엔드 가상환경):
    backend/venv_backend/Scripts/python -X utf8 experiments/07_commentary.py
"""

import argparse
import os
import random
import sys
import time
from pathlib import Path

import django

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from artworks.llm import parse_json, run_llm  # noqa: E402  (django.setup 뒤에 import 해야 한다)
from artworks.models import Artwork  # noqa: E402

# ------------------------------------------------------------
# 설정
# ------------------------------------------------------------

EXHIBITIONS = 3      # 시험할 전시 수
ARTWORK_COUNT = 6    # 전시 1개의 작품 수 (12/21 6점으로 바꾸는 PR 이 올라와 있어 많은 쪽으로 잰다)
SEED = 7             # 같은 작품으로 다시 돌릴 수 있게 고정
TIMEOUT = 40         # 걸린 시간을 재는 것이 목적이라 넉넉히 기다린다
BANNED = ('치유', '상담')   # 문구 원칙 (NF13)
TITLE_MAX = 15       # 전시 제목 글자 수 (F08)
LINE_MAX = 30        # 카드 한 줄 글자 수
KEYWORDS = [['고요', '피로', '침묵'], ['그리움', '저녁', '먼 곳'], ['설렘', '시작', '떨림']]

RULES = """- 정보에 적힌 사실만 쓴다. 이 작품이나 작가에 대해 따로 알고 있는 내용(제작 배경, 일화, 소장처, 미술사 평가)은 쓰지 않는다
- 화면의 색, 빛, 구도, 인물의 표정처럼 정보에 없는 묘사는 지어내지 않는다
- 느낌을 나타내는 말, 감상을 이끌거나 권하는 말은 쓰지 않는다. 보는 사람이 자기 감상을 하도록 사실만 전한다
- 해설은 문장으로 풀지 않고 전시 캡션처럼 명사로 끝나는 짧은 구절로 쓴다. '~다', '~입니다', '~요'로 끝내지 않는다. 구절마다 마침표를 찍고 한 칸 띄워 한 줄로 이어 쓴다
- 작가 이름과 작품 제목은 해설에 쓰지 않는다 (화면에 따로 보인다)
- 첫 구절: 만든 때와 재료. 예: '1662년경, 캔버스에 유화.' 'ca.'는 '~년경'으로 쓴다
- 둘째 구절: 주제에 적힌 낱말을 우리말로 옮겨 무엇을 담았는지 쓰고 작품 종류(회화·드로잉·판화·사진·서예 등)로 끝낸다. 예: '실내와 여성, 지도, 주전자를 담은 회화.' 제목과 주제에 글자로 적혀 있지 않은 대상은 그럴듯해도 말하지 않는다. '주제'라는 낱말은 쓰지 않는다. 주제가 없으면 이 구절은 쓰지 않는다
- 셋째 구절: 작가의 국적과 태어나고 세상을 떠난 해. 예: '네덜란드 작가 (1632–1675).' 활동한 시기만 적혀 있으면 '인도 작가 (1725년경–1760년경 활동).' 지명은 쓰지 않는다. 작가가 알려지지 않았으면 이 구절은 쓰지 않는다
- '치유', '상담'이라는 말과 기도·축복 같은 종교 의례 표현은 쓰지 않는다"""

ONE_PROMPT = """아래 정보만으로 이 작품의 해설을 한국어 2~3문장으로 쓰고 JSON으로만 답하시오.
{{"commentary": "..."}}

{rules}

<작품>
{facts}
</작품>"""

BATCH_PROMPT = """아래 작품 {count}점의 해설을 각각 한국어 2~3문장으로 쓰고 JSON으로만 답하시오.
{{"commentaries": ["1번 작품 해설", "2번 작품 해설", ...]}}

- 작품마다 그 작품의 정보만 쓴다. 다른 작품과 비교하거나 정보를 섞지 않는다
{rules}

{works}"""

TITLE_RULES = """- 제목은 공백을 포함해 {title_max}자 이내 한 줄. 마침표와 따옴표는 쓰지 않는다
- 제목에는 작가 이름이나 작품 제목을 넣지 않고, 분위기를 담은 짧은 구절로 쓴다 (예: 말이 멎은 자리)"""

TITLE_PROMPT = """아래 분위기 키워드와 작품 {count}점으로 꾸린 전시의 제목을 한국어로 지어 JSON으로만 답하시오.
{{"title": "..."}}

{title_rules}
- '치유', '상담'이라는 말과 기도·축복 같은 종교 의례 표현은 쓰지 않는다

<분위기>{keywords}</분위기>
{works}"""

ALL_PROMPT = """아래 분위기 키워드와 작품 {count}점으로 꾸린 전시의 제목과, 작품마다의 해설을 한국어로 써서 JSON으로만 답하시오.
{{"title": "...", "commentaries": ["1번 작품 해설", "2번 작품 해설", ...]}}

{title_rules}
- 해설은 작품마다 짧은 구절 1~3개. 그 작품의 정보만 쓰고 다른 작품과 비교하거나 정보를 섞지 않는다. 분위기 키워드는 해설에 쓰지 않는다
{rules}

<분위기>{keywords}</분위기>
{works}"""

LINE_PROMPT = """아래 작품 앞에 오늘 머문 사람이 간직할 카드에 적을 한 줄을 한국어로 지어 JSON으로만 답하시오.
{{"line": "..."}}

- 공백을 포함해 {line_max}자 이내 한 문장. 따옴표와 마침표는 쓰지 않는다
- 주제에 적힌 낱말 하나(주제가 없으면 제목에 적힌 대상 하나)와 분위기 키워드 하나를 엮어 오늘의 마음을 담는다. 키워드를 그대로 늘어놓지 않는다. 제목과 주제에 글자로 적혀 있지 않은 대상은 말하지 않는다
- 작가 이름과 작품 제목은 넣지 않는다 (카드에 따로 적힌다)
- '치유', '상담'이라는 말과 기도·축복 같은 종교 의례 표현은 쓰지 않는다

<분위기>{keywords}</분위기>
<작품>
{facts}
</작품>"""


# ------------------------------------------------------------
# 1. 프롬프트에 넣을 작품 정보
# ------------------------------------------------------------

def artwork_facts(artwork):
    """작품 기본 정보와 작가 정보를 줄마다 하나씩 적는다. 분위기 설명(AI 생성)은 넣지 않는다 (NF08)"""
    lines = [f'제목: {artwork.title}']
    if artwork.artist:
        bio = ' '.join(text for text in (artwork.artist.display_bio, artwork.artist.bio_text) if text)
        lines.append(f'작가: {artwork.artist.name}' + (f' ({bio})' if bio else ''))
    else:
        lines.append('작가: 알려지지 않음')
    for label, value in (('연도', artwork.year), ('분류', artwork.classification), ('기법·재료', artwork.medium), ('주제', ', '.join(artwork.tags))):
        if value:
            lines.append(f'{label}: {value}')
    return '\n'.join(lines)


def numbered_works(artworks):
    """작품 여러 점의 정보를 <작품 1> ... 로 감싼다"""
    return '\n'.join(f'<작품 {number}>\n{artwork_facts(artwork)}\n</작품 {number}>' for number, artwork in enumerate(artworks, 1))


# ------------------------------------------------------------
# 2. 호출과 형식 확인
# ------------------------------------------------------------

def ask(prompt):
    """프롬프트를 보내 (JSON 또는 None, 걸린 초) 를 돌려준다"""
    start = time.monotonic()
    try:
        text, _ = run_llm(prompt, timeout=TIMEOUT)
    except Exception as err:   # 실험이라 어떤 오류든 실패로 센다
        print(f'[호출 실패] {type(err).__name__}')
        return None, time.monotonic() - start
    result = parse_json(text)
    return result if isinstance(result, dict) else None, time.monotonic() - start


def is_commentary(text):
    """해설이 비어 있지 않고 금지어가 없으며 2~3문장인지 본다"""
    if not isinstance(text, str) or not text.strip() or any(word in text for word in BANNED):
        return False
    sentences = [part for part in text.replace('!', '.').replace('?', '.').split('.') if part.strip()]
    return 1 <= len(sentences) <= 4   # 'ca. 1680' 같은 마침표가 섞여 한 문장쯤은 어긋날 수 있다


def is_title(text):
    return isinstance(text, str) and 0 < len(text.strip()) <= TITLE_MAX and not any(word in text for word in BANNED)


def are_commentaries(result, count):
    texts = (result or {}).get('commentaries')
    return isinstance(texts, list) and len(texts) == count and all(is_commentary(text) for text in texts)


# ------------------------------------------------------------
# 3. 방법 A·B·C 와 카드 한 줄
# ------------------------------------------------------------

def method_a(artworks, keywords):
    """해설을 작품마다 따로 + 제목 1번. (해설 목록, 제목, 걸린 초 목록)"""
    commentaries, seconds = [], []
    for artwork in artworks:
        result, took = ask(ONE_PROMPT.format(rules=RULES, facts=artwork_facts(artwork)))
        commentaries.append((result or {}).get('commentary'))
        seconds.append(took)
    title, took = ask_title(artworks, keywords)
    return commentaries, title, seconds + [took]


def ask_title(artworks, keywords):
    result, took = ask(TITLE_PROMPT.format(
        count=len(artworks), title_rules=TITLE_RULES.format(title_max=TITLE_MAX), keywords=', '.join(keywords), works=numbered_works(artworks)))
    return (result or {}).get('title'), took


def method_b(artworks, keywords):
    """해설을 1번에 모두 + 제목 1번"""
    result, took = ask(BATCH_PROMPT.format(count=len(artworks), rules=RULES, works=numbered_works(artworks)))
    commentaries = result['commentaries'] if are_commentaries(result, len(artworks)) else [None] * len(artworks)
    title, title_took = ask_title(artworks, keywords)
    return commentaries, title, [took, title_took]


def method_c(artworks, keywords):
    """해설과 제목을 1번에 모두"""
    result, took = ask(ALL_PROMPT.format(
        count=len(artworks), title_rules=TITLE_RULES.format(title_max=TITLE_MAX), rules=RULES, keywords=', '.join(keywords), works=numbered_works(artworks)))
    commentaries = result['commentaries'] if are_commentaries(result, len(artworks)) else [None] * len(artworks)
    return commentaries, (result or {}).get('title'), [took]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--methods', default='ABC', help='돌릴 방법 (예: C 만 다시 보려면 --methods C)')
    args = parser.parse_args()

    # 1. 전시에 걸 수 있는 작품에서 전시 3개 분량을 뽑는다
    random.seed(SEED)
    pool = list(Artwork.objects.select_related('artist').filter(is_sensitive=False, is_nude=False))
    exhibitions = [random.sample(pool, ARTWORK_COUNT) for _ in range(EXHIBITIONS)]

    # 2. 방법마다 걸린 시간과 결과
    totals = {}
    for name, method in (('A_개별', method_a), ('B_묶음', method_b), ('C_한번에', method_c)):
        if name[0] not in args.methods:
            continue
        totals[name] = []
        for artworks, keywords in zip(exhibitions, KEYWORDS):
            commentaries, title, seconds = method(artworks, keywords)
            ok = sum(is_commentary(text) for text in commentaries)
            totals[name].append(sum(seconds))
            print(f'\n[{name}] 합계 {sum(seconds):.1f}초 (호출 {len(seconds)}번, 가장 긴 호출 {max(seconds):.1f}초) / 해설 형식 {ok}/{len(artworks)} / 제목 {title!r} {"O" if is_title(title) else "X"}')
            for artwork, text in zip(artworks, commentaries):
                artist = artwork.artist.name if artwork.artist else '작가 미상'
                print(f'  - {artwork.title[:50]} / {artist} / {artwork.year} / {artwork.medium[:30]} / {artwork.tags}')
                print(f'    {text}')

    # 3. 카드 한 줄
    print('\n[카드 한 줄]')
    for artworks, keywords in zip(exhibitions, KEYWORDS):
        for artwork in artworks[:2]:
            result, took = ask(LINE_PROMPT.format(line_max=LINE_MAX, keywords=', '.join(keywords), facts=artwork_facts(artwork)))
            line = (result or {}).get('line')
            print(f'  {took:.1f}초 {len(line or "")}자 {line!r} <- {keywords} / {artwork.title[:40]}')

    print('\n[요약] 전시 1개에 걸린 시간(초)')
    for name, seconds in totals.items():
        print(f'  {name}: ' + ', '.join(f'{s:.1f}' for s in seconds) + f' -> 평균 {sum(seconds) / len(seconds):.1f}')


if __name__ == '__main__':
    main()


# 결론 (12/21, gpt-6-luna, 작품 6점 전시 3개):
# - A_개별 16.1 / 16.6 / 13.5초 (평균 15.4초, 호출 7번) -> 큐레이션 5~9초와 합치면 20초(NF05)를 넘는다. 18번 중 3번은 형식이 틀려 다시 물어야 했다
# - B_묶음 6.2 / 7.0 / 4.3초 (평균 5.8초, 호출 2번), C_한번에 5.6 / 4.2 / 4.8초 (평균 4.9초, 호출 1번). 둘 다 해설 형식 18/18, 제목 3/3
# - C 로 확정: 가장 빠르고 호출이 1번이라 비용도 가장 적다. 분위기 키워드가 해설에 섞이지 않았고, 작품끼리 정보가 섞이지도 않았다
# - 처음 규칙은 모든 해설이 '~라는 주제를 천천히 바라보세요'로 끝나고 작가 정보를 괄호째 옮겼다
#   -> 문장마다 쓸 내용(만든 사람·때·재료 / 작가 국적·생몰년 / 바라볼 대상)을 정해 주니 3문장이 고르게 나온다. 이 규칙으로 C 는 5.9 / 6.5 / 6.0초
# - 정보에 없는 사실: 읽어 본 36개 해설에서 찾지 못했다. 제목에서 알 수 있는 내용('창가의 남자', '걷고 있는 곰')까지만 쓴다
# - 카드 한 줄: 1번에 1.2~3.0초, 18~24자. 대상 하나와 키워드 하나를 엮게 하니 작품마다 다른 문장이 나온다
# - 12/21 추가: 바라보기를 권하는 마지막 문장은 개인의 감상을 방해할 수 있어 뺐다
#   -> 문장 대신 명사로 끝나는 캡션으로 (재료 / 담은 것 / 작가 국적·생몰년). 만든 해·작가 이름·제목은 화면에 따로 보여 해설에서 뺐다
#   -> 최종 프롬프트는 backend/exhibitions/commentary.py 에 있다 (구절 목록으로 받아 줄바꿈으로 잇는다. 이 파일의 프롬프트는 비교 당시의 것)
# - 남은 일: 표현은 사용자 테스트 전 품질 조정(5.1)에서 다시 본다
