"""describe_moods.py : 작품 이미지를 LLM 에 보여 분위기 정보(설명·밝기·긴장도·민감·누드 여부)를 만들어 저장한다

제안서(김현재, 12/11 '작품 분위기 정보로 감정 곡선 보강하기') 3-1.
태그는 '무엇이 그려졌는지'만 말해 감정으로 검색하기 어렵다 -> 이미지에서 '어떤 느낌인지'를 뽑아 검색·감정 곡선에 쓴다.
만든 값은 검색과 감정 곡선 규칙에만 쓰고 화면·해설에는 쓰지 않는다 (NF08).
이미 만든 작품은 건너뛰므로 실패한 작품만 다시 돌릴 수 있다. 프롬프트·모델을 바꾸면 --redo 로 전부 다시 만든다.

사용 예시 (backend/ 에서):
    python manage.py describe_moods --limit 6     # 시험
    python manage.py describe_moods               # 남은 작품 전부
    python manage.py describe_moods --redo        # 전부 다시
"""

import base64
import io
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests
from django.core.management.base import BaseCommand
from PIL import Image

from artworks.llm import parse_json, run_llm
from artworks.models import Artwork

# ------------------------------------------------------------
# 설정
# ------------------------------------------------------------

IMAGE_SIZE = 512   # LLM 에 보낼 이미지 긴 변 (분위기 판단에는 충분, 토큰을 줄인다)
WORKERS = 4        # 동시에 보낼 요청 수 -> 450점을 약 10분에
# 대표작 450점은 12/11 에 gpt-5-mini 로 만들었다 (nano 는 밝기를 4에 몰아 줘서 바꿨다). 그 모델은 같은 날 종료됐다
# -> 12/22 에 더한 187점은 gpt-6-luna. 대표작 60점을 다시 매겨 비교하니 밝기 -0.10, 긴장도 -0.47, 민감 6점 중 3점만 민감 (저장하지 않음)
# 누드 여부는 12/17 에 gpt-6-luna 로 따로 판정하고 잘못 판정한 2점을 손으로 고쳤다 -> --redo 로 전부 다시 만들면 그 수정이 사라진다
MOOD_MODEL = 'gpt-6-luna'
HEADERS = {'User-Agent': 'gallery-meomum-student-project/0.1'}

PROMPT = """이 작품 이미지를 보고 JSON으로만 답하시오.
{{"description": "...", "valence": 1~5, "arousal": 1~5, "sensitive": true/false, "nudity": 0~2}}

- description: 색, 빛, 구도, 분위기를 영어 2~3문장으로. 보이는 것과 느낌만 쓰고, 역사·작가 의도 같은 사실은 쓰지 않는다
- valence: 작품이 주는 정서. 색이 밝거나 어두운 것과 따로 판단한다 (흑백·수묵도 정서로 본다)
  1 비탄·공포·고통이 강하다 / 2 슬픔·쓸쓸함·불안이 느껴진다 / 3 담담하다, 뚜렷한 감정이 없다 (격식 있는 초상, 기록 사진)
  4 평화롭고 편안하다 / 5 기쁨·따뜻함·생기가 넘친다
- arousal: 화면의 움직임과 긴장
  1 멈춘 듯 고요하다 (정물, 잔잔한 물) / 2 차분하다 / 3 보통의 움직임이 있다 / 4 움직임·긴장이 강하다 / 5 격렬하다 (전투, 폭풍)
- sensitive: 죽음, 폭력, 상처, 고통이 화면의 중심이면 true
- nudity
  0 벗은 몸이 없다. 또는 아기·아기 천사, 십자가의 예수, 작게 그려진 인물처럼 눈에 띄지 않는다
  1 일부가 드러난다 (수유하는 성모, 상의를 벗은 남성, 천이 흘러내린 신화 속 인물)
  2 성인의 벗은 몸(가슴·엉덩이·성기가 드러남)이 화면의 중심이다

<작품>{title}, {artist}, {year}, {medium}</작품>"""


def image_data_url(artwork):
    """작품 이미지를 512px JPEG data URL 로 돌려준다. 내려받은 파일이 있으면 그것을, 없으면 Met 중간 크기 이미지를 쓴다"""
    if artwork.image:
        img = Image.open(artwork.image.path)
    else:
        # 원본(수 MB) 대신 Met 의 web-large(약 600px) -> '/original/' -> '/web-large/'
        url = artwork.source_image_url.replace('/original/', '/web-large/')
        img = Image.open(io.BytesIO(requests.get(url, headers=HEADERS, timeout=30).content))
    img = img.convert('RGB')
    img.thumbnail((IMAGE_SIZE, IMAGE_SIZE))
    buf = io.BytesIO()
    img.save(buf, 'JPEG', quality=85)
    return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()


def valid(result):
    """LLM 응답 dict 가 형식에 맞는지 확인한다 (점수 1~5 정수, 설명 문자열, 민감 여부 bool, 누드 0~2)"""
    return (
        isinstance(result, dict)
        and isinstance(result.get('description'), str) and result['description'].strip()
        and all(isinstance(result.get(k), int) and 1 <= result[k] <= 5 for k in ('valence', 'arousal'))
        and isinstance(result.get('sensitive'), bool)
        and type(result.get('nudity')) is int and 0 <= result['nudity'] <= 2
    )


def describe(artwork):
    """작품 1점의 분위기 정보를 LLM 에 물어 (작품, 결과 dict 또는 None, 토큰 수, 오류 메시지) 를 돌려준다"""
    prompt = PROMPT.format(
        title=artwork.title,
        artist=artwork.artist.name if artwork.artist else 'Unknown',
        year=artwork.year,
        medium=artwork.medium,
    )
    try:
        text, tokens = run_llm(prompt, image_url=image_data_url(artwork), model=MOOD_MODEL)
    except Exception as err:   # 이미지·네트워크·GMS 오류 모두 이 작품만 실패로 두고 다음으로
        return artwork, None, 0, f'{type(err).__name__}: {str(err)[:120]}'
    result = parse_json(text)
    return artwork, (result if valid(result) else None), tokens, '' if valid(result) else f'형식 오류: {text[:120]}'


class Command(BaseCommand):
    help = '작품 이미지로 분위기 정보(설명·밝기·긴장도·민감·누드 여부)를 만들어 저장합니다.'

    def add_arguments(self, parser):
        parser.add_argument('--limit', type=int, default=0, help='이번에 만들 최대 작품 수 (0 = 전부)')
        parser.add_argument('--redo', action='store_true', help='이미 만든 작품도 모두 다시 만든다 (프롬프트·모델을 바꿨을 때)')

    def handle(self, *args, **options):
        # 1. 아직 분위기 정보가 없는 작품만 (--redo 면 전부)
        artworks = Artwork.objects.select_related('artist').order_by('id')
        artworks = list(artworks if options['redo'] else artworks.filter(mood_description=''))
        if options['limit']:
            artworks = artworks[:options['limit']]
        self.stdout.write(f'[시작] {len(artworks)}점, 모델 {MOOD_MODEL}, 동시 요청 {WORKERS}개')

        # 2. LLM 호출은 여러 개를 동시에, DB 저장은 이 스레드에서만 (SQLite 는 동시 쓰기에 약하다)
        start = time.time()
        done = failed = tokens_total = 0
        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            futures = [pool.submit(describe, artwork) for artwork in artworks]
            for future in as_completed(futures):
                artwork, result, tokens, error = future.result()
                tokens_total += tokens
                if not result:
                    failed += 1
                    self.stdout.write(f'[실패] {artwork.source_id} {error}')
                    continue
                artwork.mood_description = result['description'].strip()
                artwork.valence = result['valence']
                artwork.arousal = result['arousal']
                artwork.is_sensitive = result['sensitive']
                artwork.is_nude = result['nudity'] == 2
                artwork.save(update_fields=['mood_description', 'valence', 'arousal', 'is_sensitive', 'is_nude'])
                done += 1
                if done % 50 == 0:
                    self.stdout.write(f'  {done} / {len(artworks)}')

        # 3. 분포를 보여 준다 -> 감정 곡선 조건(평온 valence >= 4, arousal <= 2 등)에 걸리는 수를 가늠
        described = Artwork.objects.exclude(mood_description='')
        valence = Counter(described.values_list('valence', flat=True))
        arousal = Counter(described.values_list('arousal', flat=True))
        self.stdout.write(f'[밝기 valence] ' + ' / '.join(f'{k}: {valence[k]}' for k in range(1, 6)))
        self.stdout.write(f'[긴장도 arousal] ' + ' / '.join(f'{k}: {arousal[k]}' for k in range(1, 6)))
        self.stdout.write(f'[민감] {described.filter(is_sensitive=True).count()}점, [누드] {described.filter(is_nude=True).count()}점 -> 눈으로 한 번 확인한다')
        self.stdout.write(f'[평온 후보] valence >= 4, arousal <= 2: {described.filter(valence__gte=4, arousal__lte=2).count()}점')
        self.stdout.write(self.style.SUCCESS(
            f'완료 {done}점, 실패 {failed}점 / 토큰 {tokens_total:,}, {time.time() - start:.0f}초'
        ))
