"""04_mood_feasibility.py : 작품 분위기 정보 제안(김현재, 12/11)의 도입 타당성 확인

확인할 것
    1. GMS 에 작품 이미지를 넣어 분위기 JSON(description·valence·arousal·sensitive)을 받을 수 있는지, 토큰·시간은 얼마인지
    2. 수집한 작품 중 Met 응답에 Wikidata 링크(objectWikidata_URL, artistWikidata_URL)가 있는 수 (--wikidata 일 때만, 약 4분)

사용 예시 (프로젝트 루트에서, 백엔드 가상환경):
    backend/venv_backend/Scripts/python -X utf8 experiments/04_mood_feasibility.py
    backend/venv_backend/Scripts/python -X utf8 experiments/04_mood_feasibility.py --wikidata
"""

import base64
import io
import json
import os
import sys
import time
from pathlib import Path

import requests
from dotenv import load_dotenv
from openai import OpenAI
from PIL import Image

# ------------------------------------------------------------
# 설정
# ------------------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / 'backend' / 'fixtures' / 'artworks.json'
MET_OBJECT = 'https://collectionapi.metmuseum.org/public/collection/v1/objects/'
HEADERS = {'User-Agent': 'gallery-meomum-student-project/0.1'}
IMAGE_SIZE = 512   # 분위기 판단용으로 줄인 크기 (제안서 3-1)
# 기법 묶음마다 1점 이상, 밝은 풍경부터 민감한 장면(폭력·십자가형)까지 고른다 (objectID)
SAMPLES = ['436535', '36457', '261941', '334050', '336162', '436282']

PROMPT = """이 작품 이미지를 보고 JSON으로만 답하시오.
{{"description": "...", "valence": 1~5, "arousal": 1~5, "sensitive": true/false}}

- description: 색, 빛, 구도, 분위기를 영어 2~3문장으로. 보이는 것과 느낌만 쓰고, 역사·작가 의도 같은 사실은 쓰지 않는다
- valence: 1 매우 어둡고 무거움 ~ 5 밝고 따뜻함
- arousal: 1 매우 고요함 ~ 5 격렬함
- sensitive: 죽음, 폭력, 상처, 고통이 화면의 중심이면 true

<작품>{title}, {artist}, {year}, {medium}</작품>"""


def load_artworks():
    """fixture 를 읽어 source_id -> (작품 필드, 작가 이름) dict 를 돌려준다"""
    data = json.loads(FIXTURE.read_text(encoding='utf8'))
    artists = {d['pk']: d['fields']['name'] for d in data if d['model'] == 'artworks.artist'}
    return {
        d['fields']['source_id']: (d['fields'], artists.get(d['fields']['artist'], 'Unknown'))
        for d in data if d['model'] == 'artworks.artwork'
    }


def image_data_url(url):
    """Met 이미지 URL 을 받아 512px 로 줄인 JPEG data URL 을 돌려준다"""
    # 원본(수 MB) 대신 Met 의 web-large(약 600px) 를 받는다 -> '/original/' -> '/web-large/'
    response = requests.get(url.replace('/original/', '/web-large/'), headers=HEADERS, timeout=20)
    img = Image.open(io.BytesIO(response.content)).convert('RGB')
    img.thumbnail((IMAGE_SIZE, IMAGE_SIZE))
    buf = io.BytesIO()
    img.save(buf, 'JPEG', quality=85)
    return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()


def parse_json(text):
    """응답 텍스트에서 코드블록을 벗겨 JSON 으로 읽는다. 실패하면 None"""
    text = text.strip().removeprefix('```json').removeprefix('```').removesuffix('```').strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


# ------------------------------------------------------------
# 1. GMS 이미지 입력 확인
# ------------------------------------------------------------

def check_vision(artworks):
    load_dotenv(ROOT / 'backend' / '.env')
    client = OpenAI(api_key=os.getenv('GMS_KEY'), base_url=os.getenv('GMS_BASE_URL'))
    model = os.getenv('CHAT_MODEL')
    print(f'[모델] {model}')
    totals = {'input': 0, 'output': 0, 'reasoning': 0, 'seconds': 0.0, 'ok': 0}
    for source_id in SAMPLES:
        fields, artist = artworks[source_id]
        prompt = PROMPT.format(title=fields['title'], artist=artist, year=fields['year'], medium=fields['medium'])
        start = time.time()
        try:
            response = client.responses.create(
                model=model,
                input=[{'role': 'user', 'content': [
                    {'type': 'input_text', 'text': prompt},
                    {'type': 'input_image', 'image_url': image_data_url(fields['source_image_url'])},
                ]}],
            )
        except Exception as err:   # 이미지 입력을 못 받는 모델이면 여기서 오류가 난다
            print(f'[실패] {source_id} {type(err).__name__}: {str(err)[:200]}')
            continue
        seconds = time.time() - start
        usage = response.usage
        reasoning = getattr(usage.output_tokens_details, 'reasoning_tokens', 0) or 0
        result = parse_json(response.output_text)
        totals['input'] += usage.input_tokens
        totals['output'] += usage.output_tokens
        totals['reasoning'] += reasoning
        totals['seconds'] += seconds
        totals['ok'] += result is not None
        print(f'\n[작품] {source_id} {fields["title"][:50]} / {artist} / {fields["technique"]}')
        print(f'  토큰 입력 {usage.input_tokens}, 출력 {usage.output_tokens} (추론 {reasoning}), {seconds:.1f}초')
        print(f'  {json.dumps(result, ensure_ascii=False) if result else "[JSON 실패] " + response.output_text[:200]}')
    n = len(SAMPLES)
    print(f'\n[평균] JSON 성공 {totals["ok"]}/{n}, 입력 {totals["input"] // n}, 출력 {totals["output"] // n} '
          f'(추론 {totals["reasoning"] // n}) 토큰, {totals["seconds"] / n:.1f}초')


# ------------------------------------------------------------
# 2. Wikidata 링크 수
# ------------------------------------------------------------

def check_wikidata(artworks):
    has_object, has_artist, checked = 0, 0, 0
    for source_id in artworks:
        time.sleep(0.5)   # Met 403 방지
        response = requests.get(MET_OBJECT + source_id, headers=HEADERS, timeout=20)
        if response.status_code != 200:
            continue
        obj = response.json()
        checked += 1
        has_object += bool(obj.get('objectWikidata_URL'))
        has_artist += bool(obj.get('artistWikidata_URL'))
    print(f'[Wikidata] 확인 {checked}점 중 작품 링크 {has_object}점, 작가 링크 {has_artist}점')


if __name__ == '__main__':
    artworks = load_artworks()
    print(f'[데이터] 작품 {len(artworks)}점')
    if '--wikidata' in sys.argv:
        check_wikidata(artworks)
    else:
        check_vision(artworks)


# 결론 (12/11, 450점 데이터셋):
# - 문제 진단은 450점에도 맞다: 상위 태그 Men 164, Women 109, Portraits 78 -> 무엇이 그려졌는지만 있고 분위기는 없다. 태그 없는 작품 12점
# - GMS gpt-5-nano 가 이미지 입력을 받는다: 6점 모두 JSON 성공, 평균 입력 480·출력 1,323(추론 1,184) 토큰, 5.2초
#   -> 450점 전체는 공개 단가 기준 약 0.25달러, 순서대로 돌리면 약 40분
# - sensitive 판단은 맞았다 (고야 강도 장면·십자가 지기·십자가형 true, 풍경 false)
# - valence 가 '색이 어둡다'와 '마음이 무겁다'를 섞는다: 수묵 포도(고요함) 2, 르 그레이 바다 사진 2
#   -> 흑백·단색 위주 작품이 약 107점이라 평온 조건(valence >= 4)에서 대부분 빠질 수 있다. 프롬프트에서 색과 정서를 나눠야 한다
# - Wikidata 링크: 450점 중 작품 414점, 작가 371점 -> 해설 근거(사조·장르·그려진 대상) 후보로 충분
