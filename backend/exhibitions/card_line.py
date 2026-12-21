"""card_line.py : 오늘의 한 점 카드에 들어갈 한 줄을 LLM 으로 만든다 (계획서 4-7)

    make_card_line(exhibition, artwork) -> '걷는 곰 곁에서 오늘의 떨림을 고른다'

작품 정보와 전시의 분위기 키워드만 쓴다. 마음 입력 원문은 저장하지 않으므로 여기서도 쓰지 않는다.
LLM 이 끝내 답하지 못하면 DEFAULT_LINE 을 돌려준다 -> 카드는 언제나 만들어진다.
"""

from .ai import AiError, ask_json
from .commentary import artwork_facts, is_clean
from .models import AiLog

# ------------------------------------------------------------
# 설정
# ------------------------------------------------------------

LINE_MAX = 30   # 카드 한 줄 글자 수. 카드 이미지(TodayCard.vue)는 3줄까지만 그린다 (Card.line 은 최대 100자)
# LLM 이 실패했을 때 쓰는 문장
DEFAULT_LINE = '오늘, 이 작품 앞에 잠시 머물렀다'

PROMPT = """아래 작품 앞에 오늘 머문 사람이 간직할 카드에 적을 한 줄을 한국어로 지어 JSON으로만 답하시오.
{{"line": "..."}}

- 공백을 포함해 {line_max}자 이내 한 문장. 따옴표와 마침표는 쓰지 않는다
- 주제에 적힌 낱말 하나(주제가 없으면 제목에 적힌 대상 하나)와 분위기 키워드 하나를 엮어 오늘의 마음을 담는다. 키워드를 그대로 늘어놓지 않는다. 제목과 주제에 글자로 적혀 있지 않은 대상은 말하지 않는다
- 작가 이름과 작품 제목은 넣지 않는다 (카드에 따로 적힌다)
- '치유', '상담'이라는 말과 기도·축복 같은 종교 의례 표현은 쓰지 않는다

<분위기>{keywords}</분위기>
<작품>
{facts}
</작품>"""


def make_card_line(exhibition, artwork):
    """전시와 작품을 받아 카드 한 줄(문자열)을 돌려준다"""
    try:
        result = ask_json(
            AiLog.Feature.CARD_LINE,
            PROMPT.format(line_max=LINE_MAX, keywords=', '.join(exhibition.mood_keywords), facts=artwork_facts(artwork)),
            is_valid=lambda r: is_clean(r.get('line'), LINE_MAX),
            to_log=lambda r: r['line'],
            exhibition=exhibition,
        )
    except AiError:
        return DEFAULT_LINE
    return result['line'].strip().rstrip('.')
