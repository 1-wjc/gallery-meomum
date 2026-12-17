"""download_images.py : 작품 원본 이미지를 내려받아 1024~2048px로 축소해 media/artworks/ 에 저장한다 (WBS 2.2)

외부 이미지 URL 을 3D 텍스처로 직접 쓰면 CORS 로 막힐 수 있어, 우리 서버(/media)에서 제공한다.
파일은 출처 폴더 + 원본 번호 (media/artworks/met/436535.jpg) -> 두 사람이 따로 받아도 같은 이름, 다른 출처를 더해도 번호가 겹치지 않는다.
파일이 이미 있는 작품은 건너뛰므로 중단 뒤 다시 실행하면 이어서 받는다.
건너뛸지는 DB 의 image 칸이 아니라 실제 파일로 판단한다 -> fixture 를 loaddata 한 다른 컴퓨터(image 칸은 채워졌지만 파일은 없음)에서도 그대로 받는다.

사용 예시 (backend/ 에서):
    python manage.py download_images --limit 20    # 시험: 20점만
    python manage.py download_images               # 남은 작품 전부
"""

import io
import time

import requests
from django.conf import settings
from django.core.management.base import BaseCommand
from PIL import Image

from artworks.models import Artwork

# ------------------------------------------------------------
# 설정
# ------------------------------------------------------------

MAX_SIDE = 2048      # 긴 변 최대 픽셀 (텍스처 2048px 이하 규칙)
MIN_SIDE = 1024      # 이보다 작으면 경고만 남기고 그대로 저장
JPEG_QUALITY = 85    # 화질과 용량의 균형 -> 2048px 한 장에 약 0.5~1MB
SLEEP = 0.2          # 요청 사이 간격(초)
RETRY_WAITS = [3, 6, 12]   # 403·접속 실패 때 기다릴 시간(초)
HEADERS = {'User-Agent': 'gallery-meomum-student-project/0.1'}
UPLOAD_DIR = 'artworks'   # Artwork.image 의 upload_to 와 같게
# Met 원본은 1억 픽셀이 넘는 것도 있다 -> Pillow 기본 한도(약 1.8억)에서 '압축 폭탄'으로 거부되지 않게 올린다 (출처가 Met 라 믿을 수 있음)
Image.MAX_IMAGE_PIXELS = 500_000_000


def image_path(artwork):
    """작품의 이미지 저장 경로(MEDIA_ROOT 기준)를 돌려준다 -> 'artworks/met/436535.jpg'"""
    # 출처 폴더 + 원본 번호 -> 누가 받아도 같은 경로
    return f'{UPLOAD_DIR}/{artwork.source}/{artwork.source_id}.jpg'


class Command(BaseCommand):
    help = '작품 원본 이미지를 내려받아 1024~2048px로 축소해 저장합니다.'

    def add_arguments(self, parser):
        parser.add_argument('--limit', type=int, default=0, help='이번에 받을 최대 작품 수 (0 = 전부)')

    def fetch(self, url):
        """url 의 바이트를 돌려준다. 403·접속 실패면 기다렸다 다시 시도하고, 끝내 실패하면 None"""
        for wait in RETRY_WAITS + [None]:
            try:
                response = requests.get(url, headers=HEADERS, timeout=60)
                if response.status_code == 200:
                    return response.content
                self.stdout.write(f'[응답 {response.status_code}] {url}')
            except requests.RequestException as err:
                self.stdout.write(f'[접속 실패] {err}')
            if not wait:
                return None
            time.sleep(wait)
        return None

    def handle(self, *args, **options):
        # 1. 이미지 파일이 아직 없는 퍼블릭 도메인 작품만
        artworks = []
        for artwork in Artwork.objects.filter(is_public_domain=True).order_by('id'):
            relative = image_path(artwork)
            if not (settings.MEDIA_ROOT / relative).exists():
                artworks.append(artwork)
            elif artwork.image != relative:
                # 파일은 있는데 DB 에 경로가 없으면 경로만 채운다
                artwork.image = relative
                artwork.save(update_fields=['image'])
        if options['limit']:
            artworks = artworks[:options['limit']]
        total = len(artworks)
        self.stdout.write(f'[시작] {total}점 내려받기 -> {settings.MEDIA_ROOT / UPLOAD_DIR}')

        done = failed = small = 0
        downloaded_mb = saved_mb = 0.0
        for artwork in artworks:
            time.sleep(SLEEP)
            data = self.fetch(artwork.source_image_url)
            if not data:
                failed += 1
                continue

            # 2. 긴 변을 2048px 이하로 줄여 JPEG 로 저장 (작으면 그대로)
            try:
                img = Image.open(io.BytesIO(data))
                img.draft('RGB', (MAX_SIDE, MAX_SIDE))   # JPEG 는 디코딩할 때부터 작게 읽는다 -> 큰 원본도 빠르고 메모리를 적게 쓴다
                img = img.convert('RGB')
            except (OSError, Image.DecompressionBombError) as err:
                self.stdout.write(f'[이미지 오류] {artwork.source_id} {err}')
                failed += 1
                continue
            img.thumbnail((MAX_SIDE, MAX_SIDE))
            if max(img.size) < MIN_SIDE:
                small += 1
                self.stdout.write(f'[작은 이미지] {artwork.source_id} {img.size}')
            relative = image_path(artwork)
            path = settings.MEDIA_ROOT / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            img.save(path, 'JPEG', quality=JPEG_QUALITY)

            # 3. DB 에 경로 기록 -> /media/artworks/met/436535.jpg 로 제공
            artwork.image = relative
            artwork.save(update_fields=['image'])
            done += 1
            downloaded_mb += len(data) / 1024 / 1024
            saved_mb += path.stat().st_size / 1024 / 1024
            if done % 50 == 0:
                self.stdout.write(f'  {done} / {total} (내려받음 {downloaded_mb:.0f}MB, 저장 {saved_mb:.0f}MB)')

        self.stdout.write(f'[작은 이미지] {small}점 (긴 변 {MIN_SIDE}px 미만)')
        self.stdout.write(self.style.SUCCESS(
            f'완료 {done}점, 실패 {failed}점 / 내려받음 {downloaded_mb:.0f}MB, 저장 {saved_mb:.0f}MB'
        ))
