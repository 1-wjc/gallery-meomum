"""card_line.py : 오늘의 한 점 카드에 들어갈 한 줄을 만든다

    make_card_line(exhibition, artwork) -> '오늘, 이 작품 앞에 잠시 머물렀다'

지금은 고정 문장을 돌려준다.
=> 카드 한 줄 생성(WBS 2.8)이 나오면 이 함수 안을 LLM 호출(작품 정보 + 분위기 키워드)로 바꾼다.
   호출하는 뷰(card_create)는 그대로 둔다.
"""

# LLM 이 없거나 실패했을 때 쓰는 문장 (Card.line 최대 100자)
DEFAULT_LINE = '오늘, 이 작품 앞에 잠시 머물렀다'


def make_card_line(exhibition, artwork):
    """전시와 작품을 받아 카드 한 줄(문자열)을 돌려준다"""
    return DEFAULT_LINE
