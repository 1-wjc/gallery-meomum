# 문제 해결 기록

> "기억이 아닌 기록을". 개발과 Git 운영 중 만난 문제를 그때그때 남긴다.
> README의 "배운 점·어려웠던 점"과 명세서 NF1301(브랜치 운영 문제 원인 분석)의 근거로 쓴다.

## 쓰는 법

- 문제가 생기면 바로 아래 형식으로 한 항목을 추가한다. 해결 전이어도 증상부터 적는다.
- 분류: `Git` / `Backend` / `Frontend` / `3D` / `Data` / `AI` / `기타`

```
### YYYY-MM-DD 제목 (분류, 작성자)
- 증상:
- 원인:
- 해결:
- 배운 점 / 재발 방지:
```

---

### 2026-12-10 이미 push한 main 기록을 다시 써서 강제 push (Git, 최원준)
- 증상: 파일 이름을 바꾼 뒤 계획서가 옛 파일 이름(`_v4.docx`, `erd_v2.png`)을 가리켜 GitHub에서 그림이 깨졌다.
- 원인: 파일 이름을 바꾸면서 문서 안의 참조를 함께 고치지 않았다. 이를 "처음부터 그 이름이었던 것처럼" 고치려고 이미 push한 커밋을 rebase로 고쳐 `git push --force-with-lease`를 했다.
- 해결: 원격 main 기록이 바뀌었으므로 팀원은 로컬 작업이 없을 때 `git fetch origin` → `git reset --hard origin/main`으로 맞춘다.
- 배운 점 / 재발 방지: 공유 브랜치(main)의 기록은 다시 쓰지 않고 새 커밋으로 고친다. 파일 이름을 바꿀 때는 `grep`으로 참조를 함께 찾는다. main 보호(PR 필수)를 켜서 직접 push를 막는다.

### 2026-12-11 pull이 `.gitignore` 때문에 멈춤 (Git, 최원준)
- 증상: `git pull`이 "Your local changes to the following files would be overwritten by merge: .gitignore"로 중단됐다.
- 원인: 로컬에서 커밋하지 않은 `.gitignore` 수정(외부 문서 폴더 제외)이 있었는데, 원격 커밋(PR #2)도 `.gitignore`를 고쳤다.
- 해결: `git stash push .gitignore` → `git pull --ff-only` → `git stash pop`. 두 수정이 다른 줄이라 충돌 없이 합쳐졌다.
- 배운 점 / 재발 방지: pull 전에 내 변경을 커밋하거나 stash한다. 공용 설정 파일(`.gitignore`, `settings.py`)은 브랜치에서 고치고 PR로 합친다.

### 2026-12-11 Met `primaryImageSmall`이 1024px 기준에 못 미침 (Data, 김현재)
- 증상: 3D 액자 텍스처용 이미지가 1024~2048px 기준보다 작았다.
- 원인: Met API의 `primaryImageSmall`은 약 600px다 (436535번: Small 599×477, 원본 4000×3184).
- 해결: 원본 `primaryImage`를 내려받아 1024~2048px로 축소하도록 계획서 데이터 표를 바꿨다.
- 배운 점 / 재발 방지: 외부 API 필드는 이름만 보고 쓰지 않고, 실제 응답 몇 건을 받아 크기·형식을 확인한다.
