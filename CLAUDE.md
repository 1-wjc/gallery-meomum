# 갤러리 머묾 — Claude Code 작업 지침

SSAFY 1학기 최종 프로젝트. AI가 사용자의 마음 한 줄로 작품 5점을 골라 3D 웹 전시실을 꾸리고,
작품마다 감상·공감을 나누며 회원은 날짜별 관람 기록을 마이페이지에 모으는 서비스.
배경, 범위, 데이터, 큐레이션 로직, DB·API, 일정, 위험 요소는 모두 아래 계획서에 있다.
SSAFY 13회차 명세서의 필수 요구사항이 계획서보다 우선한다 (계획서 2장 '서비스 필수 조건 점검').

@docs/PROJECT_PLAN.md
@docs/TECH_STACK_AND_STYLE.md

설계를 바꾸는 작업을 했다면 `docs/PROJECT_PLAN.md`도 함께 수정한다.
코드는 `docs/TECH_STACK_AND_STYLE.md`의 기술 스택과 스타일을 따른다.

## 작업 규칙

- 응답과 문서, 코드 주석은 **한국어**로 작성한다.
- 데이터 탐색, 임베딩 검색 테스트, 큐레이션 실험 코드는 `experiments/`의 **파이썬 스크립트(.py)** 로 작성해 실행한다 (Jupyter Notebook은 쓰지 않는다). 검증된 로직만 `pipeline/`이나 `backend/`로 옮긴다.
- API 키, DB 비밀번호 등은 `.env`에 두고 커밋하지 않는다. `.env.example`만 커밋한다.
- 계획서의 '제외' 범위(아바타, WASD 이동, WebSocket)는 요청 없이 구현하지 않는다.
- 사용자가 입력한 마음 문장 원문은 DB나 로그에 저장하지 않는다. 분위기 키워드만 저장한다.
- 회원 정보는 아이디·비밀번호(해시)·닉네임만 받는다. 감상은 공개를 전제로 쓰는 글이라 저장하고, 입력창에 공개 안내를 보인다.
- 사용자 모델은 `accounts.User`(`AUTH_USER_MODEL`)다. 코드에서는 `settings.AUTH_USER_MODEL`·`get_user_model()`로 가리킨다.
- `isPublicDomain: true`가 아닌 작품 이미지는 화면에 쓰지 않는다. 이미지는 내려받아 1024~2048px로 축소해 우리 서버에서 제공한다.
- 해설 생성 프롬프트는 작품 기본 정보와 작가 정보(Met 기본 정보, 크롤링한 사실 정보) 안에서만 쓰도록 제한한다.
- 문제 해결 과정은 `docs/TROUBLESHOOTING.md`, 생성형 AI 활용은 `docs/AI_USAGE.md`에 남긴다 (README 작성 근거).
- '산사'의 이름, 캐릭터, 디자인, 코드는 사용하지 않는다.
- UI는 애플의 디자인 철학(절제, 여백, 명료한 타이포그래피)을 따른다. 문구에 '치유', '상담', 종교 의례 표현을 쓰지 않는다.
- 3D는 저사양 기기 기준으로 만든다: 텍스처 2048px 이하, 조명 2~3개, 그림자 최소화.
- 산출 파일(제출 산출물 docx·xlsx, 그림 등)을 고칠 때는 `_v2` 같은 새 이름을 만들지 않고 기존 이름에 덮어쓴다. 이전 버전은 git 기록으로 관리한다.

## 폴더 구조

```
gallery-meomum/
├── frontend/      # Vue 3 + Vite + TresJS
├── backend/       # Django + DRF
├── pipeline/      # 수집·크롤링·임베딩 생성 스크립트
├── experiments/   # 실험용 .py 스크립트 (데이터 탐색, 검색 테스트)
├── docs/          # 계획서, ERD, API 명세, 기록 (docs/external/은 외부 자료, 커밋 안 함)
└── CLAUDE.md
```
