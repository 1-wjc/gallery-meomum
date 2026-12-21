"""curation.py : 마음 한 줄로 작품을 고른다 (계획서 4-6)

    마음 해석(LLM) -> 후보 30점 검색(임베딩) -> 재선택(LLM) -> 감정 곡선 정렬(curve.py)

방식과 프롬프트는 experiments/06_search_methods.py 에서 비교해 정했다 (12/17).
마음 입력 원문(mood)은 DB·로그·print 어디에도 남기지 않는다 (NF01).

사용 예시:
    from exhibitions.curation import curate
    result = curate('오늘은 아무 말도 하고 싶지 않다')
    result['mood_keywords']   # ['고요', '피로', '침묵']
    result['items']           # [('empathy', 작품), ('empathy', 작품), ('transition', 작품), ('transition', 작품), ('calm', 작품), ('calm', 작품)]
"""

from artworks.search import search_artworks
from .ai import AiError, ask_json, embed
from .curve import CALM_SCENE, arrange_curve
from .models import AiLog

# ------------------------------------------------------------
# 설정
# ------------------------------------------------------------

SELECT_COUNT = 5         # 재선택으로 고를 작품 수. 앞 순서 2점이 공감 자리에 걸리고 나머지는 예비
KEYWORD_COUNT = 3        # 분위기 키워드 수
KEYWORD_MAX_LENGTH = 12  # 키워드 길이 -> 길면 입력 문장을 그대로 옮겨 적은 것일 수 있어 받지 않는다

INTERPRET_PROMPT = """아래 문장을 적은 사람이 "내 마음 같다"고 느낄 그림을 떠올리고 JSON으로만 답하시오.
{{"scene": "...", "valence": 1~5, "arousal": 1~5, "mood_keywords": ["...", "...", "..."]}}

- scene: 그 그림의 색, 빛, 구도, 인물이나 풍경, 분위기를 영어 2~3문장으로 묘사한다. 감정 이름만 늘어놓지 말고 눈에 보이는 장면으로 쓴다. painting, artwork 같은 말은 쓰지 않는다
- valence: 그림의 정서. 1 비탄·공포 / 2 슬픔·쓸쓸함·불안 / 3 담담함 / 4 평화롭고 편안함 / 5 기쁨·생기
- arousal: 화면의 움직임과 긴장. 1 멈춘 듯 고요함 / 2 차분함 / 3 보통 / 4 강함 / 5 격렬함
- mood_keywords: 한국어 분위기 키워드 3개. 문장을 그대로 옮기지 않고 한 단어로 쓴다

<문장>{mood}</문장>"""

SELECT_PROMPT = """아래 문장을 적은 사람이 "내 마음 같다"고 느낄 작품 {count}점을 후보에서 골라 JSON으로만 답하시오.
{{"picks": [번호, ...]}}

- 어울리는 순서로 {count}개를 쓴다. 제목의 단어가 아니라 장면과 분위기로 고른다

<문장>{mood}</문장>
<후보>
{candidates}
</후보>"""


# ------------------------------------------------------------
# 1. 마음 해석
# ------------------------------------------------------------

def is_interpretation(result):
    """마음 해석 응답이 형식에 맞는지 확인한다"""
    scene, keywords = result.get('scene'), result.get('mood_keywords')
    return (
        isinstance(scene, str) and bool(scene.strip())
        and all(type(result.get(key)) is int and 1 <= result[key] <= 5 for key in ('valence', 'arousal'))
        and isinstance(keywords, list) and len(keywords) == KEYWORD_COUNT
        and all(isinstance(word, str) and 0 < len(word.strip()) <= KEYWORD_MAX_LENGTH for word in keywords)
    )


def interpret_mood(mood):
    """마음 문장을 받아 {scene, valence, arousal, mood_keywords} 를 돌려준다"""
    result = ask_json(
        AiLog.Feature.INTERPRET,
        INTERPRET_PROMPT.format(mood=mood),
        is_valid=is_interpretation,
        to_log=lambda r: ', '.join(r['mood_keywords']),   # 장면 묘사도 입력에서 나온 것이라 키워드만 남긴다
    )
    result['mood_keywords'] = [word.strip() for word in result['mood_keywords']]
    return result


# ------------------------------------------------------------
# 2. 재선택
# ------------------------------------------------------------

def select_artworks(mood, candidates):
    """마음 문장과 후보 작품을 받아 LLM 이 어울리는 순서로 고른 작품을 돌려준다"""
    count = min(SELECT_COUNT, len(candidates))
    lines = '\n'.join(f'{number}. {artwork.mood_description}' for number, artwork in enumerate(candidates, 1))

    def is_valid(result):
        picks = result.get('picks')
        return (
            isinstance(picks, list) and len(picks) == count
            and all(type(number) is int and 1 <= number <= len(candidates) for number in picks)
            and len(set(picks)) == count
        )

    try:
        result = ask_json(
            AiLog.Feature.SELECT,
            SELECT_PROMPT.format(mood=mood, count=count, candidates=lines),
            is_valid=is_valid,
            to_log=lambda r: ', '.join(str(candidates[number - 1].pk) for number in r['picks']),   # 작품 id
        )
    except AiError:
        # 재선택만 실패하면 전시를 포기하지 않고 유사도 순서대로 쓴다
        return candidates[:count]
    return [candidates[number - 1] for number in result['picks']]


# ------------------------------------------------------------
# 3. 마음 -> 전시에 걸 작품 6점
# ------------------------------------------------------------

def curate(mood):
    """마음 문장을 받아 {mood_keywords, items} 를 돌려준다. items 는 걸리는 순서대로 (역할, 작품) 6개. 마음 해석·임베딩이 실패하면 AiError"""
    interpretation = interpret_mood(mood)
    # 평온 기준 장면도 같은 요청에 넣어 함께 임베딩한다 -> 호출이 늘지 않는다
    scene_vector, calm_vector = embed([interpretation['scene'], CALM_SCENE])
    candidates = search_artworks(scene_vector, valence=interpretation['valence'], arousal=interpretation['arousal'])
    selected = select_artworks(mood, candidates)
    return {
        'mood_keywords': interpretation['mood_keywords'],
        'items': arrange_curve(selected, candidates, scene_vector, calm_vector, arousal=interpretation['arousal']),
    }
