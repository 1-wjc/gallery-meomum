"""commentary.py : 전시에 걸 작품들의 해설과 전시 제목을 LLM 호출 1번으로 만든다 (계획서 4-7)

작품마다 따로 부르면 6점에 약 15초가 걸린다 -> 한 번에 묶어 약 6초 (experiments/07_commentary.py, 12/21).
프롬프트에는 작품 기본 정보와 작가 정보만 넣는다. AI 가 만든 분위기 설명(mood_description)은 넣지 않는다 (NF08).

사용 예시:
    from exhibitions.commentary import write_exhibition_texts
    texts = write_exhibition_texts(artworks, ['고요', '피로', '침묵'])
    texts['title']          # '말이 멎은 자리'
    texts['commentaries']   # ['...', '...', ...]  artworks 와 같은 순서
"""

from .ai import AiError, ask_json
from .models import AiLog

# ------------------------------------------------------------
# 설정
# ------------------------------------------------------------

TITLE_MAX = 15                  # 전시 제목 글자 수 (F08)
COMMENTARY_MAX = 300            # 해설 1개 글자 수. 3문장이면 보통 100~150자 -> 넘으면 규칙을 어기고 길게 쓴 것
BANNED_WORDS = ('치유', '상담')   # 문구 원칙 (NF13). 들어 있으면 다시 묻는다

PROMPT = """아래 분위기 키워드와 작품 {count}점으로 꾸린 전시의 제목과, 작품마다의 해설을 한국어로 써서 JSON으로만 답하시오.
{{"title": "...", "commentaries": ["1번 작품 해설", "2번 작품 해설", ...]}}

- 제목은 공백을 포함해 {title_max}자 이내 한 줄. 마침표와 따옴표는 쓰지 않는다
- 제목에는 작가 이름이나 작품 제목을 넣지 않고, 분위기를 담은 짧은 구절로 쓴다 (예: 말이 멎은 자리)
- 해설은 작품마다 1~3문장. 그 작품의 정보만 쓰고 다른 작품과 비교하거나 정보를 섞지 않는다. 분위기 키워드는 해설에 쓰지 않는다
- 정보에 적힌 사실만 쓴다. 이 작품이나 작가에 대해 따로 알고 있는 내용(제작 배경, 일화, 소장처, 미술사 평가)은 쓰지 않는다
- 화면의 색, 빛, 구도, 인물의 표정처럼 정보에 없는 묘사는 지어내지 않는다
- 감상을 이끌거나 권하는 말, 느낌을 나타내는 말은 쓰지 않는다. 보는 사람이 자기 감상을 하도록 사실만 전한다
- 첫 문장: 누가 언제 어떤 재료로 만든 무엇인지 쓴다. 작가 이름은 한글로 옮기지 않고 정보에 적힌 표기 그대로 쓰며, 괄호 안 내용은 옮기지 않는다. 작품 제목은 되풀이하지 않는다. 'ca.'는 '~년경'으로 쓴다
- 둘째 문장: 주제에 적힌 낱말을 우리말로 옮겨 무엇을 담은 작품인지 쓴다. 제목과 주제에 글자로 적혀 있지 않은 대상은 그럴듯해도 말하지 않는다. '주제'라는 낱말은 쓰지 않는다. 주제가 없으면 이 문장은 쓰지 않는다
- 셋째 문장: 작가의 국적과 태어나고 세상을 떠난 해(또는 활동한 시기)를 '프랑스 작가로 1841년에 태어나 1919년에 세상을 떠났다'처럼 우리말로 풀어 쓴다. 지명은 쓰지 않는다. 작가가 알려지지 않았으면 이 문장은 쓰지 않는다
- 모든 문장은 '~다'로 끝나는 담백한 글로 쓴다. '~입니다', '~습니다', '~요'는 쓰지 않는다. '치유', '상담'이라는 말과 기도·축복 같은 종교 의례 표현은 쓰지 않는다

<분위기>{keywords}</분위기>
{works}"""


# ------------------------------------------------------------
# 1. 프롬프트에 넣을 작품 정보
# ------------------------------------------------------------

def artwork_facts(artwork):
    """작품 기본 정보와 작가 정보를 줄마다 하나씩 적은 글을 돌려준다 -> '제목: ...\\n작가: ... (French, 1841–1919)\\n연도: 1878 ...'"""
    lines = [f'제목: {artwork.title}']
    if artwork.artist:
        # display_bio 는 Met 기본 정보(국적·생몰년), bio_text 는 크롤링한 사실 정보 (있을 때만)
        bio = ' '.join(text for text in (artwork.artist.display_bio, artwork.artist.bio_text) if text)
        lines.append(f'작가: {artwork.artist.name}' + (f' ({bio})' if bio else ''))
    else:
        lines.append('작가: 알려지지 않음')
    for label, value in (('연도', artwork.year), ('분류', artwork.classification), ('기법·재료', artwork.medium), ('주제', ', '.join(artwork.tags))):
        if value:
            lines.append(f'{label}: {value}')
    return '\n'.join(lines)


def is_clean(text, max_length):
    """비어 있지 않고 max_length 자 이내이며 금지어가 없는 글인지 확인한다"""
    return (
        isinstance(text, str) and 0 < len(text.strip()) <= max_length
        and not any(word in text for word in BANNED_WORDS)
    )


# ------------------------------------------------------------
# 2. LLM 이 끝내 답하지 못했을 때 쓰는 글
# ------------------------------------------------------------

def fallback_commentary(artwork):
    """작품 기본 정보만 이어 붙인 해설을 돌려준다 -> 'Auguste Renoir · 1878 · Oil on canvas'. 지어낸 내용이 들어갈 수 없다"""
    artist = artwork.artist.name if artwork.artist else '작가 미상'
    return ' · '.join(part for part in (artist, artwork.year, artwork.medium) if part)


def fallback_title(mood_keywords):
    """분위기 키워드를 이어 붙인 제목을 돌려준다 -> '고요 · 피로 · 침묵'"""
    return ' · '.join(mood_keywords)


# ------------------------------------------------------------
# 3. 해설과 제목 만들기
# ------------------------------------------------------------

def write_exhibition_texts(artworks, mood_keywords):
    """걸리는 순서의 작품 목록과 분위기 키워드를 받아 {title, commentaries} 를 돌려준다. commentaries 는 작품과 같은 순서"""
    works = '\n'.join(
        f'<작품 {number}>\n{artwork_facts(artwork)}\n</작품 {number}>' for number, artwork in enumerate(artworks, 1)
    )

    def is_valid(result):
        commentaries = result.get('commentaries')
        return (
            is_clean(result.get('title'), TITLE_MAX)
            and isinstance(commentaries, list) and len(commentaries) == len(artworks)
            and all(is_clean(text, COMMENTARY_MAX) for text in commentaries)
        )

    try:
        result = ask_json(
            AiLog.Feature.COMMENTARY,   # 제목도 같은 호출에서 나온다 -> 로그는 commentary 한 줄
            PROMPT.format(count=len(artworks), title_max=TITLE_MAX, keywords=', '.join(mood_keywords), works=works),
            is_valid=is_valid,
            to_log=lambda r: '\n'.join([r['title'], *r['commentaries']]),
        )
    except AiError:
        # 작품은 이미 골랐다 -> 전시를 포기하지 않고 기본 정보만으로 채운다
        return {
            'title': fallback_title(mood_keywords),
            'commentaries': [fallback_commentary(artwork) for artwork in artworks],
        }
    return {
        'title': result['title'].strip(),
        'commentaries': [text.strip() for text in result['commentaries']],
    }
