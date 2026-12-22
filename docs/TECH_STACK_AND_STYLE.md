# 기술 스택과 코드 스타일

## 1. 기술 스택

| 영역 | 기술 |
|---|---|
| 언어·런타임 | Python 3.11, Node.js LTS (두 사람이 같은 버전을 쓴다) |
| 백엔드 | Django 5.2, Django REST Framework (함수형 뷰 `@api_view`), django-cors-headers |
| 인증 | dj-rest-auth + django-allauth (회원가입), DRF 토큰 인증 (`rest_framework.authtoken`) |
| 프론트엔드 | Vue 3, Vite, `<script setup>` (Composition API), 필요하면 Bootstrap 5.3 |
| 라우터·상태 | Vue Router, Pinia (setup store), pinia-plugin-persistedstate |
| HTTP | axios |
| 3D | TresJS |
| DB | SQLite |
| LLM | SSAFY GMS (OpenAI 호환), `openai` 파이썬 SDK |
| 텍스트 임베딩 | GMS `text-embedding-3-small`, numpy 코사인 유사도 |
| 작품 데이터 | The Met Collection API (requests로 호출, API 키 불필요) |
| 크롤링 | requests, BeautifulSoup |
| 실험 | 파이썬 스크립트 (`experiments/*.py`) |
| 테스트 | Django 테스트 `Client`, pytest, pytest-django |
| 환경변수 | python-dotenv, `.env` / `.env.example` |

---

## 2. 폴더 구조

```
gallery-meomum/
├── backend/                  # Django 프로젝트
│   ├── config/               # 프로젝트 설정 (settings.py, urls.py)
│   ├── accounts/             # 사용자 모델(User), 회원 API, 마이페이지 관람 기록
│   ├── artworks/             # 작품·작가·임베딩, 검색, 작품 상세, 닮은 작품
│   │   └── management/commands/   # 수집·임베딩 생성 명령
│   ├── exhibitions/          # 전시·전시 작품·해설·카드, AI 호출 로그
│   ├── reflections/          # 작품별 감상, 공감, 감상 모음
│   ├── visits/               # heartbeat 기록, 관람자 수 조회
│   ├── fixtures/             # 작품·임베딩(.json.gz)·시연용 전시·커뮤니티 샘플 fixture
│   ├── manage.py
│   ├── requirements.txt
│   └── .env.example
├── frontend/                 # Vue 3 + Vite
│   ├── .env.example          # VITE_API_URL 예시 (.env.local은 커밋하지 않음)
│   └── src/
│       ├── look.js           # 룩 기준표: 색·글꼴·빛·재질 (2D·카드·3D 공통)
│       ├── format.js         # 화면에 보이는 글자 만들기 (날짜, 작가 · 연도)
│       ├── api/              # 백엔드 호출
│       ├── components/       # 화면 조각 (3D는 components/gallery/)
│       ├── stores/           # Pinia
│       ├── router/
│       └── views/            # 화면
├── pipeline/                 # DB와 무관한 스크립트 (이미지 내려받기·축소 등)
│   ├── blender/              # 3D 모델을 만드는 블렌더 스크립트 (blender -b -P 로 실행 -> frontend/public/models/*.glb)
│   ├── title/                # 입장 화면 제목 글자를 SVG 경로로 뽑는 스크립트 (-> frontend/src/components/titleShapes.js)
│   └── textures/             # 3D 텍스처를 가공하는 스크립트 (-> frontend/public/textures/)
├── experiments/              # 실험 .py (데이터 탐색, 검색 테스트)
└── docs/
```

- Django 프로젝트 이름은 `config`, 앱 이름은 복수형 명사.
- DB에 쓰는 작업(수집 결과 저장, 임베딩 생성)은 `artworks/management/commands/`, DB와 무관한 작업은 `pipeline/`에 둔다.

---

## 3. 백엔드 (Django + DRF)

### 3-1. 설정

```python
INSTALLED_APPS = [
    'accounts',
    'artworks',
    'exhibitions',
    'reflections',
    'visits',
    'rest_framework',
    'rest_framework.authtoken',
    'dj_rest_auth',
    'dj_rest_auth.registration',
    'allauth',
    'allauth.account',
    'allauth.socialaccount',   # 소셜 로그인은 쓰지 않지만 dj_rest_auth.registration 이 불러온다
    'corsheaders',
    'django.contrib.admin',
    ...
]

AUTH_USER_MODEL = 'accounts.User'   # 첫 migrate 전에 정해야 한다 -> 나중에 바꾸기 어렵다

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',   # CommonMiddleware보다 위
    'django.middleware.common.CommonMiddleware',
    ...
    'allauth.account.middleware.AccountMiddleware',
]

CORS_ALLOWED_ORIGINS = [
    'http://127.0.0.1:5173',
    'http://localhost:5173',
]

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.AllowAny',   # 뷰마다 필요한 권한을 따로 건다
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '10/min',   # 비회원의 전시 생성(LLM 3회)·카드 만들기(LLM 1회) 남용 방지. 같은 IP 기준
        'user': '30/min',   # 회원의 전시 생성·카드 만들기·감상 작성 남용 방지
        'dj_rest_auth': '60/min',   # 로그인·회원가입 (같은 IP 기준)
    },
}

# 회원가입은 아이디·비밀번호·닉네임만 (이메일 받지 않음). dj-rest-auth 7.2 + allauth 65 기준
REST_AUTH = {
    'REGISTER_SERIALIZER': 'accounts.serializers.SignupSerializer',
    'SESSION_LOGIN': False,   # 토큰만 쓴다
}
ACCOUNT_LOGIN_METHODS = {'username'}
ACCOUNT_SIGNUP_FIELDS = ['username*', 'password1*', 'password2*']
ACCOUNT_EMAIL_VERIFICATION = 'none'
```

- `INSTALLED_APPS` 순서: 우리 앱 → 서드파티 → Django 기본 앱.
- `SECRET_KEY`, `GMS_KEY`, DB 비밀번호는 `.env`에서 읽는다.
- SQLite는 `DATABASES`의 `OPTIONS`에 `'transaction_mode': 'IMMEDIATE'`를 둔다 (Django 5.1 이상). 기본값은 읽은 뒤 쓰는 트랜잭션(`get_or_create`, `update_or_create`)이 동시에 들어오면 기다리지 않고 `database is locked`로 실패한다.
- allauth는 버전마다 이메일 관련 설정 이름이 다르다. 버전을 올리면 설치한 버전의 소스에서 이름을 다시 확인한다. allauth 65부터 `django.contrib.sites`와 `SITE_ID`는 필요 없다.
- 닉네임은 dj-rest-auth의 회원가입 시리얼라이저를 상속해 받는다 (`accounts/serializers.py`의 `SignupSerializer`). 이 시리얼라이저는 이메일 칸을 없애고, 회원 저장을 직접 한다. 라이브러리 기본 동작은 가입할 때 세션을 만들어 쿠키를 내려보내기 때문이다.

### 3-2. URL
접두사는 `api/v1/`, 경로 끝에 `/`를 붙인다.

```python
# config/urls.py
urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/accounts/', include('accounts.urls')),
    path('api/v1/', include('exhibitions.urls')),
    path('api/v1/', include('artworks.urls')),
    path('api/v1/', include('reflections.urls')),
    path('api/v1/', include('visits.urls')),
]

# accounts/urls.py
urlpatterns = [
    path('signup/', views.SignupView.as_view()),                                    # POST 회원가입
    path('login/', LoginView.as_view(throttle_classes=[ScopedRateThrottle])),       # dj-rest-auth 뷰
    path('logout/', LogoutView.as_view(permission_classes=[IsAuthenticated])),
    path('user/', views.user_detail),                                               # GET 내 정보 / DELETE 탈퇴
    path('history/', views.history),                                                # GET 마이페이지 (3.8)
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
- dj-rest-auth의 urls는 통째로 `include`하지 않고 쓰는 뷰만 연결한다. 통째로 넣으면 비밀번호 재설정·이메일 인증처럼 이메일이 필요한 주소가 함께 열린다.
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
- LLM을 부르는 뷰(전시 생성, 카드 만들기)에 요청 횟수 제한을 건다. 비회원은 IP, 회원은 회원마다 센다.

```python
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle


@api_view(['POST'])
@throttle_classes([AnonRateThrottle, UserRateThrottle])
def exhibition_create(request):
    ...
    # 로그인 상태면 회원 기록으로 남긴다 -> 비회원은 user 없이 저장
    user = request.user if request.user.is_authenticated else None
```

- 목록(GET)과 쓰기(POST)를 한 뷰에서 받으면 쓰기만 센다 (`reflections/views.py`의 `WriteRateThrottle`). 그냥 걸면 목록 조회까지 세어져, 여러 명이 같은 IP로 읽을 때 막힌다.
- 인증이 필요한 뷰는 `@permission_classes`로 막는다. 목록은 누구나, 작성은 회원만인 뷰는 `IsAuthenticatedOrReadOnly`.
- 본인만 고칠 수 있는 자원(감상 수정·삭제)은 뷰 안에서 작성자를 확인하고 아니면 `403`을 돌려준다.

```python
from rest_framework.decorators import permission_classes
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticatedOrReadOnly])
def artwork_reflections(request, artwork_pk):
    ...


@api_view(['PUT', 'DELETE'])
@permission_classes([IsAuthenticated])
def reflection_detail(request, reflection_pk):
    reflection = get_object_or_404(Reflection, pk=reflection_pk)
    if reflection.user != request.user:
        return Response(status=status.HTTP_403_FORBIDDEN)
    ...
```

### 3-4. 모델과 시리얼라이저

```python
class Exhibition(models.Model):
    # 비회원 전시도 저장하므로 null 허용, 탈퇴하면 기록도 함께 삭제
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True)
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
| `accounts` | `User` (`AbstractUser` 상속 + `nickname`) |
| `artworks` | `Artist` (name, `display_bio`: Met 작가 기본 정보, `bio_text`: 크롤링한 사실 정보, source_url), `Artwork` (+ `medium`·`technique`·`tags`, 분위기 정보 `mood_description`·`valence`·`arousal`·`is_sensitive`·`is_nude`), `ArtworkEmbedding`. 기법 묶음 정의는 `artworks/techniques.py`, 마음별 작품을 고르는 기준은 `artworks/themes.py`, 임베딩 문서는 `artworks/search.py` |
| `exhibitions` | `Exhibition` (`user` null 허용), `ExhibitionItem`, `Card` (`user` null 허용), `AiLog` |
| `reflections` | `Reflection` (user, artwork, exhibition null 허용, content 200자), `ReflectionLike` (unique(user, reflection)) |
| `visits` | `Visit` (회원과 연결하지 않는 익명 관람 신호) |

- 사용자를 가리킬 때는 `User`를 직접 import하지 않고 `settings.AUTH_USER_MODEL`(모델 필드), `get_user_model()`(코드)을 쓴다.

- 컬럼 전체는 [PROJECT_PLAN.md](PROJECT_PLAN.md) 4-2 ERD를 따른다.
- 목록용 `XxxListSerializer`(필드 튜플)와 상세용 `XxxSerializer`(`'__all__'`)를 짝으로 만든다.
- 작품 이미지 주소는 `artworks/serializers.py`의 `public_image_url(artwork)`로 만든다. 퍼블릭 도메인이 아니거나 내려받지 않은 이미지는 빈 문자열이 된다 (NF02).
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
CHAT_MODEL=gpt-6-luna
EMBED_MODEL=text-embedding-3-small
```

### 4-2. LLM 호출
`.env`를 읽고 GMS를 부르는 코드는 `artworks/llm.py` 한 파일에만 둔다.

```python
from openai import OpenAI

def run_llm(prompt):
    """prompt 를 LLM 에 보내고 응답 텍스트를 돌려준다"""
    # GMS 는 OpenAI 와 같은 요청 형식 -> 주소(base_url)만 GMS 로 지정
    client = OpenAI(api_key=os.getenv('GMS_KEY'), base_url=os.getenv('GMS_BASE_URL'))
    response = client.responses.create(model=os.getenv('CHAT_MODEL'), input=prompt)
    return response.output_text
```

전시를 만들 때의 호출은 `run_llm`을 직접 부르지 않고 `exhibitions/ai.py`의 `ask_json`을 쓴다. 시간 제한(10초), 형식 확인, 한 번 더 시도, `AiLog` 기록을 함께 한다. 끝내 실패하면 `AiError`를 낸다.

```python
from .ai import ask_json

result = ask_json(
    AiLog.Feature.TITLE,
    prompt,
    is_valid=lambda r: isinstance(r.get('title'), str),   # 형식이 틀리면 다시 묻는다
    to_log=lambda r: r['title'],                          # 로그에 남길 응답
)
```

- 해설과 전시 제목은 `exhibitions/commentary.py`의 `write_exhibition_texts`가 호출 1번으로 만들고, 카드 한 줄은 `exhibitions/card_line.py`의 `make_card_line`이 만든다. 둘 다 LLM이 끝내 실패하면 작품 기본 정보·고정 문장으로 채워 돌려준다 (`AiError`를 밖으로 내지 않는다).
- 프롬프트에 넣는 작품 정보는 `commentary.py`의 `artwork_facts(artwork)` 한 곳에서 만든다. AI가 만든 분위기 설명(`mood_description`)은 넣지 않는다.
- JSON 응답은 코드블록(```` ```json ````)을 벗기고 `json.loads` 한 뒤 형식을 검사한다. 실패하면 `None`.
- 프롬프트는 f-string 안에서 입력을 `<태그>`로 감싼다. 해설 프롬프트에는 작품 기본 정보와 작가 정보(`display_bio`, `bio_text`)만 넣는다.
- 호출마다 `AiLog`에 기능, 모델, 토큰, 응답 시간, 성공 여부를 남긴다. 마음 해석(`interpret`)과 재선택(`select`)은 입력 원문이 들어 있으므로 프롬프트를 저장하지 않는다. 원문이 들어가는 기능을 새로 만들면 `ai.py`의 `PRIVATE_FEATURES`에 넣는다.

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

- 벡터는 `artwork_embeddings` 테이블에 저장하고, 첫 검색 때 한 번 읽어 메모리에 둔다 (`artworks/search.py`의 `load_index`). 임베딩이나 작품을 바꾸면 서버를 다시 켠다. 벡터는 `fixtures/embeddings.json.gz`로 공유한다 (다시 만들면 값이 조금 달라진다).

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
  const API_URL = import.meta.env.VITE_API_URL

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

- 백엔드 주소는 Vite `.env`에서 읽는다 (명세서 NF1302): `const API_URL = import.meta.env.VITE_API_URL`.
  - `frontend/.env.local`에 `VITE_API_URL=http://127.0.0.1:8000`을 넣고, 같은 내용의 `frontend/.env.example`만 커밋한다.
  - `API_URL`은 이 스토어 한 곳에만 두고, 다른 스토어·컴포넌트는 `store.API_URL`을 쓴다.
  - Vite `.env`의 `VITE_` 값은 브라우저에 그대로 노출된다. 비밀값(API 키)은 프론트에 두지 않는다.
- 파일 첫 줄에 `// stores/파일명.js` 주석.
- 스토어 이름은 `useXxxStore`, 정의는 `defineStore('xxx', () => { ... })`.
- 목록처럼 화면마다 따로 갖는 값은 스토어에 담지 않고, 스토어 함수가 Promise로 돌려준 것을 화면이 `ref`에 둔다 (`stores/reflections.js`, `stores/artworks.js`).
- `persist: true`는 새로고침 뒤에도 남아야 하는 값(로그인 토큰, 현재 전시 id 등)에만 쓴다. 마음 입력 원문은 persist하지 않는다.
- axios는 `axios({ method, url, data })` + `.then().catch()` 형태.
- 로그인 토큰은 `stores/accounts.js`에 두고, 인증이 필요한 요청에는 헤더를 붙인다.

```js
// stores/accounts.js

export const useAccountStore = defineStore('accounts', () => {
  const token = ref(null)
  const isLogin = computed(() => token.value !== null)

  const logIn = function (payload) {
    axios({
      method: 'POST',
      url: `${API_URL}/api/v1/accounts/login/`,
      data: payload
    })
      .then(res => {
        token.value = res.data.key
      })
      .catch(err => console.log(err))
  }

  return { token, isLogin, logIn }
}, { persist: true })

// 인증이 필요한 요청
axios({
  method: 'POST',
  url: `${API_URL}/api/v1/artworks/${artworkId}/reflections/`,
  data: { content },
  headers: { Authorization: `Token ${accountStore.token}` }
})
```

- 인증 헤더는 `accountStore.authHeaders`를 쓴다 (비회원이면 빈 객체). 로그인해도 되고 안 해도 되는 요청(전시·카드 만들기)에도 그대로 붙인다.
- 다른 스토어를 쓰는 스토어는 `useXxxStore()`를 함수 안에서 부른다. 두 스토어가 서로를 만들 때(setup) 부르면 한쪽이 덜 만들어진 채로 넘어온다.
- `401` 응답은 `main.js`의 axios 응답 처리기가 받아 저장한 토큰을 지운다. 화면마다 따로 처리하지 않는다.
- 로그인이 필요한 화면(`MyPageView`)은 라우트에 `meta: { requiresAuth: true }`를 달고, 라우터 `beforeEach`에서 `isLogin`을 확인해 로그인 화면으로 보낸다.
- 비밀번호가 들어간 요청은 실패해도 에러를 `console.log`로 찍지 않는다.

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
- 색·글꼴·빛·재질 값은 코드에 직접 적지 않고 `src/look.js`에서 가져온다. CSS는 `var(--color-text)`처럼 변수로, JS(canvas·3D)는 `import { PALETTE } from '@/look'`로 쓴다. 새 색이 필요하면 `look.js`에 이름을 붙여 추가한다.

### 6-5. 3D (TresJS)
- 3D 컴포넌트는 `components/gallery/`에 모은다 (`GalleryRoom.vue`, `ArtworkFrame.vue` 등). 스타일은 다른 컴포넌트와 같다.
- 조명 세기·재질 값도 `src/look.js`의 `LIGHTING`, `MATERIALS`, `FRAMES`에서 가져온다.
- 텍스처 2048px 이하, 조명 2~3개, 그림자 최소화.
- 전시실의 빛과 그림자는 블렌더로 미리 구워 `lightMap`으로 입힌다 (`pipeline/blender/gallery_light.py`). 방 치수, 레일 위치, 벤치, 벽 몰딩을 바꾸면 빛도 다시 굽는다.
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

### 실험 스크립트 (`experiments/`)
- 노트북 대신 `.py`로 쓴다. `# 1. 제목` 같은 구역 주석으로 단계를 나누고, 결과는 `print('[단계] ...')`로 보여 준다.
- 결론은 파일 첫머리 docstring이나 마지막 주석에 `# 결론:`으로 적는다.
- 파일 이름은 번호를 붙인다 (`01_met_explore.py`). 백엔드 가상환경(`venv_backend`)으로 실행한다.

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
- 감정 곡선 정렬 같은 로직은 pytest + pytest-django로 테스트를 만든다.
- 테스트는 `backend/`에서 `pytest`로 한 번에 돌린다. `manage.py test`는 함수로 쓴 pytest 테스트를 건너뛴다.

---

## 9. Git

- 저장소: `https://github.com/1-wjc/gallery-meomum`, 기본 브랜치 `main`.
- `main`에는 직접 push하지 않는다. 브랜치에서 작업하고 PR로 합친다.
- 브랜치 이름은 커밋 종류와 같은 접두사를 쓴다: `feature/기능명`(예: `feature/curation`, `feature/gallery-3d`), `fix/내용`, `docs/내용`.
- 작업 중에는 PR을 올리기 전에 `git pull origin main`으로 main 변경을 내 브랜치에 합친다. 충돌은 브랜치 주인이 해결한다.
- PR은 올라온 날 안에 상대가 리뷰하고 승인한다. PR 설명은 따로 양식 없이 쓰고, 내용은 오프라인으로 공유한다.
- PR은 **Squash merge**로 합친다 (main에는 기능당 커밋 1개). 합친 브랜치는 삭제한다.
- GitHub 브랜치 보호: `main`에 "PR 필수, 승인 1명"을 켠다 (Settings → Branches).
- 커밋 시점: 동작을 확인한 단위마다 커밋한다. 작업일마다 1개 이상.
- 브랜치 운영 중 문제(충돌, 잘못된 push, 기록 덮어쓰기 등)가 생기면 원인을 분석해 [TROUBLESHOOTING.md](TROUBLESHOOTING.md)에 남긴다 (명세서 NF1301).
- 프로젝트 종료 때 이 원칙이 지켜졌는지 점검해 README에 적는다. 커밋 기록 스크린샷도 함께 넣는다.
- 제출 저장소는 명세서대로 GitLab `13-pjt`다 (이전 시점은 계획서 10장). 옮긴 뒤에는 PR을 Merge Request로, 브랜치 보호를 Protected branches로 바꿔 같은 규칙을 적용한다.
- 커밋 메시지: `종류: 한국어 요약` (예: `chore: 초기 설정 — 계획서 및 CLAUDE.md`). 종류는 `feat`, `fix`, `docs`, `chore`, `refactor`, `test`.
- 커밋 메시지와 PR에 Claude 표시를 넣지 않는다.
- `.env`, `venv*/`, `node_modules/`, `db.sqlite3`, 원본 이미지는 커밋하지 않는다.

---

## 10. 생성형 AI 사용 원칙

개발 중 생성형 AI(Claude, ChatGPT 등)를 쓸 때의 원칙이다. 서비스 안의 AI 기능(GMS)은 4장을 따른다.

- **AI는 만능이 아니다.** 결과는 반드시 직접 실행해 오동작이 없는지 확인하고, 공식 문서와 함께 본다.
- **작은 단위로 맡긴다.** 큰 기능을 통째로 맡기지 않고 함수·컴포넌트 단위로 나눠 요청한다. 중복 코드가 생기지 않았는지, 이미 있는 코드인지 확인한다.
- **에러를 그대로 붙여 넣지 않는다.** 에러 메시지를 먼저 읽고 원인을 확인한 뒤, 필요한 부분만 물어본다.
- **최종 판단은 사람이 한다.** 코드 리뷰·버그 수정에 도움을 받아도, 이해하지 못한 코드는 넣지 않는다.
- **기록한다.** 어디에 어떻게 썼고 무엇을 직접 고쳤는지 [AI_USAGE.md](AI_USAGE.md)에 남긴다. README의 "생성형 AI를 활용한 부분"(명세서 1.6)은 이 기록으로 쓴다.
