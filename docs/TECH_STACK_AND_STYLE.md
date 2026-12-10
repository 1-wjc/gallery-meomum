# 기술 스택과 코드 스타일

## 1. 기술 스택

| 영역 | 기술 |
|---|---|
| 백엔드 | Django 5.2, Django REST Framework (함수형 뷰 `@api_view`), django-cors-headers |
| 프론트엔드 | Vue 3, Vite, `<script setup>` (Composition API) |
| 라우터·상태 | Vue Router, Pinia (setup store), pinia-plugin-persistedstate |
| HTTP | axios |
| 3D | TresJS |
| DB | SQLite |
| LLM | SSAFY GMS (OpenAI 호환), `openai` 파이썬 SDK |
| 텍스트 임베딩 | GMS `text-embedding-3-small`, numpy 코사인 유사도 |
| 작품 데이터 | The Met Collection API (requests로 호출, API 키 불필요) |
| 크롤링 | requests, BeautifulSoup |
| 실험 | Jupyter Notebook (`.ipynb`) |
| 테스트 | Django 테스트 `Client`, pytest, pytest-django |
| 환경변수 | python-dotenv, `.env` / `.env.example` |

---

## 2. 폴더 구조

```
gallery-meomum/
├── backend/                  # Django 프로젝트
│   ├── config/               # 프로젝트 설정 (settings.py, urls.py)
│   ├── artworks/             # 작품·작가·임베딩, 검색
│   │   └── management/commands/   # 수집·임베딩 생성 명령
│   ├── exhibitions/          # 전시·전시 작품·해설·카드, AI 호출 로그
│   ├── visits/               # heartbeat 기록, 관람자 수 조회
│   ├── manage.py
│   ├── requirements.txt
│   └── .env.example
├── frontend/                 # Vue 3 + Vite
│   └── src/
│       ├── api/              # 백엔드 호출
│       ├── components/       # 화면 조각 (3D는 components/gallery/)
│       ├── stores/           # Pinia
│       ├── router/
│       └── views/            # 화면
├── pipeline/                 # DB와 무관한 스크립트 (이미지 내려받기·축소 등)
├── notebooks/                # 실험 .ipynb
└── docs/
```

- Django 프로젝트 이름은 `config`, 앱 이름은 복수형 명사.
- DB에 쓰는 작업(수집 결과 저장, 임베딩 생성)은 `artworks/management/commands/`, DB와 무관한 작업은 `pipeline/`에 둔다.

---

## 3. 백엔드 (Django + DRF)

### 3-1. 설정

```python
INSTALLED_APPS = [
    'artworks',
    'exhibitions',
    'visits',
    'rest_framework',
    'corsheaders',
    'django.contrib.admin',
    ...
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',   # CommonMiddleware보다 위
    'django.middleware.common.CommonMiddleware',
    ...
]

CORS_ALLOWED_ORIGINS = [
    'http://127.0.0.1:5173',
    'http://localhost:5173',
]

REST_FRAMEWORK = {
    'DEFAULT_THROTTLE_RATES': {
        'anon': '10/min',   # 전시 생성(LLM 7회 호출) 남용 방지
    },
}
```

- `INSTALLED_APPS` 순서: 우리 앱 → 서드파티 → Django 기본 앱.
- `SECRET_KEY`, `GMS_KEY`, DB 비밀번호는 `.env`에서 읽는다.

### 3-2. URL
접두사는 `api/v1/`, 경로 끝에 `/`를 붙인다.

```python
# config/urls.py
urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/', include('exhibitions.urls')),
    path('api/v1/', include('artworks.urls')),
    path('api/v1/', include('visits.urls')),
]

# exhibitions/urls.py
urlpatterns = [
    path('exhibitions/', views.exhibition_create),
    path('exhibitions/<int:exhibition_pk>/', views.exhibition_detail),
    path('exhibitions/<int:exhibition_pk>/card/', views.card_create),
]

# visits/urls.py
urlpatterns = [
    path('visits/heartbeat/', views.heartbeat),
    path('artworks/<int:artwork_pk>/viewers/', views.viewer_count),   # 관람자 수는 visits 앱이 맡는다
]
```

- URL 변수 이름은 `<int:모델_pk>`.
- 관람자 수 조회는 URL이 `artworks/`로 시작해도 `visits` 앱에 둔다. heartbeat와 같은 `Visit` 모델을 쓰기 때문이다.

### 3-3. 뷰
함수형 뷰 + `@api_view`로 통일한다.

```python
from rest_framework.response import Response
from rest_framework.decorators import api_view
from rest_framework import status
from django.shortcuts import get_object_or_404

from .models import Exhibition
from .serializers import ExhibitionSerializer


@api_view(['GET'])
def exhibition_detail(request, exhibition_pk):
    exhibition = get_object_or_404(Exhibition, pk=exhibition_pk)
    if request.method == 'GET':
        serializer = ExhibitionSerializer(exhibition)
        return Response(serializer.data)
```

- 메서드 분기: `if request.method == 'GET':` / `elif request.method == 'POST':`.
- 저장: `if serializer.is_valid(raise_exception=True):` → `serializer.save()` → `Response(serializer.data, status=status.HTTP_201_CREATED)`.
- 조회는 `get_object_or_404`.
- 큐레이션·LLM 호출 같은 긴 로직은 뷰에 쓰지 않고 앱 안의 별도 모듈(`curation.py`, `utils.py`)에 함수로 둔다.
- 전시 생성 뷰에만 요청 횟수 제한을 건다.

```python
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.throttling import AnonRateThrottle


@api_view(['POST'])
@throttle_classes([AnonRateThrottle])
def exhibition_create(request):
    ...
```

### 3-4. 모델과 시리얼라이저

```python
class Exhibition(models.Model):
    title = models.CharField(max_length=100)
    mood_keywords = models.JSONField()   # ['고요', '피로', '침묵'] 키워드 목록. 입력 원문은 저장하지 않는다
    is_demo = models.BooleanField(default=False)   # 시연용 전시
    created_at = models.DateTimeField(auto_now_add=True)


class ExhibitionItem(models.Model):
    exhibition = models.ForeignKey(Exhibition, on_delete=models.CASCADE)
    artwork = models.ForeignKey('artworks.Artwork', on_delete=models.CASCADE)
    ...
```

```python
class ExhibitionListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Exhibition
        fields = ('id', 'title',)


class ExhibitionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Exhibition
        fields = '__all__'
```

| 앱 | 모델 (테이블) |
|---|---|
| `artworks` | `Artist` (name, `display_bio`: Met 작가 기본 정보, `bio_text`: 크롤링한 사실 정보, source_url), `Artwork`, `ArtworkEmbedding` |
| `exhibitions` | `Exhibition`, `ExhibitionItem`, `Card`, `AiLog` |
| `visits` | `Visit` |

- 컬럼 전체는 [PROJECT_PLAN.md](PROJECT_PLAN.md) 4-2 ERD를 따른다.
- 목록용 `XxxListSerializer`(필드 튜플)와 상세용 `XxxSerializer`(`'__all__'`)를 짝으로 만든다.
- 클래스 사이는 빈 줄 2개.
- 초기 데이터와 시연용 전시는 `fixtures/*.json` + `python manage.py loaddata`로 넣는다.

### 3-5. Management command

```python
BATCH_SIZE = 100   # 임베딩 요청 1번에 보내는 작품 수


class Command(BaseCommand):
    help = '작품 설명을 임베딩해 저장합니다.'

    def handle(self, *args, **options):
        # 1. ...
        # 2. ...
        self.stdout.write(f'임베딩 {done} / {total}')
        self.stdout.write(self.style.SUCCESS('저장 완료'))
```

- 상수는 파일 위쪽에 대문자로 두고 한 줄 주석을 단다.
- 처리 단계는 `# 1. ...`, `# 2. ...` 번호 주석으로 나눈다.

---

## 4. AI (GMS)

### 4-1. 환경변수

```
GMS_KEY=
GMS_BASE_URL=https://gms.ssafy.io/gmsapi/api.openai.com/v1
CHAT_MODEL=gpt-5-nano
EMBED_MODEL=text-embedding-3-small
```

### 4-2. LLM 호출
`.env`를 읽고 GMS를 부르는 코드는 `llm.py` 한 파일에만 둔다.

```python
from openai import OpenAI

def run_llm(prompt):
    """prompt 를 LLM 에 보내고 응답 텍스트를 돌려준다"""
    # GMS 는 OpenAI 와 같은 요청 형식 -> 주소(base_url)만 GMS 로 지정
    client = OpenAI(api_key=os.getenv('GMS_KEY'), base_url=os.getenv('GMS_BASE_URL'))
    response = client.responses.create(model=os.getenv('CHAT_MODEL'), input=prompt)
    return response.output_text
```

- JSON 응답은 코드블록(```` ```json ````)을 벗기고 `json.loads` 한 뒤 형식을 검사한다. 실패하면 `None`.
- 프롬프트는 f-string 안에서 입력을 `<태그>`로 감싼다. 해설 프롬프트에는 작품 기본 정보와 작가 정보(`display_bio`, `bio_text`)만 넣는다.
- 호출마다 `AiLog`에 기능, 모델, 토큰, 응답 시간, 성공 여부를 남긴다. 마음 해석(`interpret`)은 입력 원문이 들어 있으므로 프롬프트를 저장하지 않고 응답의 분위기 키워드만 남긴다.

```python
prompt = f"""
아래 정보 안에서만 2~3문장으로 작품 해설을 쓰시오. 정보에 없는 사실은 쓰지 않는다.

<작품>{artwork_info}</작품>
<작가>{artist_bio}</작가>
"""
```

### 4-3. 임베딩과 검색
- `client.embeddings.create(model=..., input=[...], encoding_format='float')`로 100개씩 묶어 요청한다.
- 벡터 DB 없이 numpy로 정규화 후 내적해 코사인 유사도를 구한다.

```python
vectors = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
similarities = query_vector @ vectors.T
top_indexes = np.argsort(similarities)[::-1][:30]
```

- 벡터는 `artwork_embeddings` 테이블에 저장하고, 서버가 켜질 때 한 번 읽어 메모리에 둔다.

---

## 5. 크롤링

```python
import requests
from bs4 import BeautifulSoup

response = requests.get(URL, timeout=10)
soup = BeautifulSoup(response.text, 'html.parser')
for item in soup.select('div.artist'):
    name = item.select_one('h2').get_text(' ', strip=True)
```

- 요소는 CSS 선택자 `select` / `select_one`으로 찾는다.
- `requests.get`에는 항상 `timeout=10`.
- 요청 사이에 `time.sleep`을 둔다. 크롤링 전 robots.txt와 이용약관을 확인한다.

---

## 6. 프론트엔드 (Vue 3)

### 6-1. 기본 구성

```js
// main.js
import piniaPluginPersistedstate from 'pinia-plugin-persistedstate'
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'

const app = createApp(App)
const pinia = createPinia()

pinia.use(piniaPluginPersistedstate)
app.use(pinia)
app.use(router)

app.mount('#app')
```

- import 경로는 `@/` 별칭.
- 라우트 `name`은 `XxxView`. 이동은 이름으로 한다: `router.push({ name: 'GalleryView', params: { id } })`, `<RouterLink :to="{ name: 'EntranceView' }">`.

### 6-2. 스토어

```js
// stores/exhibition.js

import { ref } from 'vue'
import { defineStore } from 'pinia'
import axios from 'axios'

export const useExhibitionStore = defineStore('exhibition', () => {
  const exhibition = ref(null)
  const API_URL = 'http://127.0.0.1:8000'

  const getExhibition = function (exhibitionId) {
    axios({
      method: 'GET',
      url: `${API_URL}/api/v1/exhibitions/${exhibitionId}/`
    })
      .then(res => {
        exhibition.value = res.data
      })
      .catch(err => console.log(err))
  }

  return {
    exhibition,
    API_URL,
    getExhibition,
  }
})
```

- 백엔드 주소 `API_URL`은 이 스토어 한 곳에만 두고, 다른 스토어·컴포넌트는 `store.API_URL`을 쓴다.
- 배포할 때는 이 한 줄만 `const API_URL = import.meta.env.VITE_API_URL`로 바꾸고, `frontend/.env.local`에 `VITE_API_URL=서버주소`를 넣는다 (`.env.local`은 커밋하지 않는다).
- 파일 첫 줄에 `// stores/파일명.js` 주석.
- 스토어 이름은 `useXxxStore`, 정의는 `defineStore('xxx', () => { ... })`.
- `persist: true`는 새로고침 뒤에도 남아야 하는 값(현재 전시 id 등)에만 쓴다. 마음 입력 원문은 persist하지 않는다.
- axios는 `axios({ method, url, data })` + `.then().catch()` 형태.

### 6-3. 컴포넌트

```vue
<template>
  <div>
    ...
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useExhibitionStore } from '@/stores/exhibition'

const route = useRoute()
const store = useExhibitionStore()

onMounted(() => {
  store.getExhibition(route.params.id)
})
</script>

<style scoped>
</style>
```

- 블록 순서: `<template>` → `<script setup>` → `<style scoped>`.
- props는 `defineProps({ artwork: Object })`, 부모로 알릴 때는 `defineEmits`.
- 목록은 `v-for` + `:key="item.id"`, 속성은 한 줄에 하나.
- 폼은 `@submit.prevent="함수"`, 입력은 `v-model.trim`.

### 6-4. JS 스타일
- 세미콜론을 쓰지 않는다. 따옴표는 작은따옴표, 들여쓰기 2칸.
- 함수는 `const 이름 = function () {}`. 콜백은 화살표 함수(`res => {}`).
- `const`가 기본, 다시 할당할 때만 `let`.
- 설명 주석은 한 줄로, 이유는 `// =>`로 이어 적는다.

### 6-5. 3D (TresJS)
- 3D 컴포넌트는 `components/gallery/`에 모은다 (`GalleryRoom.vue`, `ArtworkFrame.vue` 등). 스타일은 다른 컴포넌트와 같다.
- 텍스처 2048px 이하, 조명 2~3개, 그림자 최소화.
- 작품 이미지는 Django `MEDIA_URL`로 우리 서버에서 제공한다.

---

## 7. 파이썬 코드 스타일

- **모듈 첫머리 docstring**: `"""파일명.py : 한 줄 설명` + 사용 예시.
- **구역 나누기**: `# ------------------------------------------------------------` 줄 사이에 구역 제목.
- **함수 docstring**: 한 줄로 "무엇을 받아 무엇을 돌려준다".
- **주석**: 왜 그렇게 하는지 적는다. 결과는 `->`로 보여 준다 (`# '[0, 2, 5]' -> [0, 2, 5]`).
- **문자열**은 작은따옴표, 조합은 f-string.
- **상수**는 파일 위쪽 대문자 (`MAIN_URL`, `BATCH_SIZE`).
- **로그**는 `print('[단계] 메시지')` 형태 (`[접속]`, `[파싱 실패]`). management command 안에서는 `self.stdout.write`.
- **import 순서**: 표준 라이브러리 → 서드파티 → 우리 코드, 묶음 사이 빈 줄.
- **경로**는 `pathlib.Path(__file__).resolve().parent` 기준.

### 노트북
- 마크다운 셀 `# 1. 제목`으로 단계를 나누고, 코드 셀은 짧게 쪼갠다.
- 결론은 마지막 마크다운 셀에 `>` 인용으로 적는다.
- 파일 이름은 번호를 붙인다 (`01_met_collect.ipynb`).

---

## 8. 개발 환경과 실행

### 백엔드
```bash
cd backend
python -m venv venv_backend && source venv_backend/Scripts/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver          # http://127.0.0.1:8000
```
- 패키지를 추가하면 `pip freeze > requirements.txt`.
- 가상환경 이름은 폴더마다 다르게 한다 (`venv_backend`, `venv_pipeline`). `venv*/`는 커밋하지 않는다.

### 프론트엔드
```bash
cd frontend
npm install
npm run dev                         # http://localhost:5173
```

### 포트
| 서버 | 주소 |
|---|---|
| Django | `127.0.0.1:8000` |
| Vite | `localhost:5173` |

### 확인 방법
- API는 Django 테스트 `Client`로 요청을 보내 확인한다.
- 감정 곡선 정렬, 같은 작가 1점 규칙 같은 로직은 pytest + pytest-django로 테스트를 만든다.

---

## 9. Git

- 저장소: `https://github.com/1-wjc/gallery-meomum`, 기본 브랜치 `main`.
- `main`에는 직접 push하지 않는다. 브랜치에서 작업하고 PR로 합친다.
- 브랜치 이름은 커밋 종류와 같은 접두사를 쓴다: `feature/기능명`(예: `feature/curation`, `feature/gallery-3d`), `fix/내용`, `docs/내용`.
- 작업 중에는 PR을 올리기 전에 `git pull origin main`으로 main 변경을 내 브랜치에 합친다. 충돌은 브랜치 주인이 해결한다.
- PR은 올라온 날 안에 상대가 리뷰하고 승인한다. PR 설명은 따로 양식 없이 쓰고, 내용은 오프라인으로 공유한다.
- PR은 **Squash merge**로 합친다 (main에는 기능당 커밋 1개). 합친 브랜치는 삭제한다.
- GitHub 브랜치 보호: `main`에 "PR 필수, 승인 1명"을 켠다 (Settings → Branches).
- 커밋 메시지: `종류: 한국어 요약` (예: `chore: 초기 설정 — 계획서 및 CLAUDE.md`). 종류는 `feat`, `fix`, `docs`, `chore`, `refactor`, `test`.
- 커밋 메시지와 PR에 Claude 표시를 넣지 않는다.
- `.env`, `venv*/`, `node_modules/`, `db.sqlite3`, 원본 이미지는 커밋하지 않는다.
