# CLAUDE.md — MEPL 홈페이지 저장소 작업 안내

서울대 지구환경과학부 해양환경예측연구실 홈페이지를 정적 사이트로 옮긴 저장소.
원본은 `mepl.snu.ac.kr` 의 PHP 5.4 + Smarty + MySQL 이었고, **2026-08-24 부터 서버가
내려가 있다**(Apache 기동 실패). 그래서 서버에서 새 데이터를 받아올 수 없다.

배경 문서: `README.md`, `DEPLOY.md`, `PRIVACY_AUDIT.md`, `MEPL_SERVER_STRUCTURE.md`

---

## 빌드 구조

```
data/db/*.sql   --build/sqlparse.py-->      data/content/*.json   (커밋 대상)
data/raw/       --build/optimize_media.py-> data/web/             (커밋 대상)
data/content/ + data/web/ + build/templates/ + build/assets/
                --build/build.py-->         site/                 (gitignore, 산출물)
                --build/check_links.py-->   링크 검증
```

- 전체 빌드: `bash scripts/02_build.sh` (sqlparse → optimize_media → build → check_links)
- 미리보기: `python3 -m http.server -d site 8000`
- **`site/` 는 산출물이다. 직접 고치지 말 것.** 다음 빌드에 덮어써진다. 소스는 `build/templates/`, `build/assets/`, `build/build.py`.

### 배포 (Vercel)

`vercel.json` 의 `buildCommand` 는 **`build/build.py` 와 `check_links.py` 만** 돌린다.
`sqlparse.py` 와 `optimize_media.py` 는 돌지 않는다.

> **따라서 미디어 변환·최적화 결과물은 로컬에서 만들어 커밋해야 한다.**
> Vercel 빌드 이미지에 ffmpeg 등이 있다고 가정하지 말 것.

`.gitignore` 와 `.vercelignore` 를 함께 관리해야 한다 (Vercel CLI 는 `.gitignore` 를 보지 않음).
`data/db/`(회원 계정·비밀번호 해시 포함)와 `data/raw/` 는 **절대 커밋 금지**.

---

## 현재 작업: `anim-section` 업그레이드

브랜치 `test-model-figures` — 이 작업 전용. **아직 코드 변경 없음. 조사와 설계 결정만 끝난 상태.**

### 대상 코드 4곳

| 위치 | 역할 |
|---|---|
| `build/build.py:43` `ANIMATIONS` | 블록 2개(황해·동중국해 / 북서태평양) × 항목 3개(수온·염분·해류) 정의 |
| `build/build.py:241` `collect_animations()` | 실제 존재하는 파일만 추려 템플릿 컨텍스트 생성 |
| `build/templates/index.html.j2:23` | 마크업 `section.anim-section > h2 + ul.anim-grid > li.anim-card > figure` |
| `build/assets/css/site.css:321-352` | 스타일 (`auto-fit, minmax(220px, 1fr)` 그리드) |

### 지금 상태의 문제 3가지

1. **첫 화면에 GIF 30 MB.** 이 섹션이 `<main>` 최상단이라 6개 전부 뷰포트 안이고,
   `loading="lazy"` 가 사실상 무효다.
2. **재생 제어 없음.** `site.css:567` 의 `prefers-reduced-motion` 규칙은 CSS 애니메이션만
   끄고 GIF 재생은 못 막는다. 모션 민감 사용자에게 탈출구가 없다.
3. **확대 불가.** 등치선·컬러바가 있는 모델 그림을 220px 열에 넣어 값을 읽을 수 없다.

### 현 GIF 실측값

| 파일 | 해상도 | 프레임 | 용량 |
|---|---|---|---|
| `tmpData/gifs/{temperature,salinity,currents}.gif` | 545×610 | ~104 | 7.6 / 7.6 / 9.3 MB |
| `tmpData/NWP/gifs/{temperature,salinity,currents}.gif` | 768×605 | 1 / 33 / 32 | 0.1 / 1.3 / 2.9 MB |

합계 29 MB. 산출 중단 시점은 각각 2025-07, 2025-04 (캡션에 명시됨).
※ NWP `temperature.gif` 는 **프레임이 1장**이다 — 애니메이션이 아님. 원인 확인 필요.

### 앞으로의 데이터 (사용자 확인됨)

- 매달 **15일경** 갱신
- 한 번에 **M월 1일 ~ M+3월 말일**의 일평균 그림 **약 120장** 생산
- 즉 매달 3/4 가량이 *이미 올린 날짜를 새로 계산한 값* → 파일명이 같아도 git 에 새 blob 이 쌓임
- 시퀀스 6개(2영역 × 3변수) → 월 720장

### 결정: mp4/webm 변환 방식 권장 (사용자 승인 대기 중)

사용자가 두 안을 놓고 고민 중이었고, **2번(video 변환)을 권고**했다.

- PNG 120장 직접 재생안은 지금의 "첫 화면 30 MB" 문제를 형태만 바꿔 되풀이한다.
  매끄러운 재생을 위해 결국 시퀀스당 6–12 MB 를 미리 받아야 한다.
- git 누적 추정: PNG 월 36–72 MB(현 해상도) → 1년 0.4–0.9 GB / video 월 5–15 MB → 1년 60–180 MB
- `<video>` 는 재생·일시정지·스크럽·poster·`preload="none"`·reduced-motion 대응이 전부 네이티브
- **단, PNG 용량은 추정치다.** `data/raw` 가 로컬에 없고 서버가 내려가 있어 실제 PNG 를
  재보지 못했다. GIF 프레임당 75 KB 에서 역산한 값 → 샘플 확보 시 재계산할 것.
- h264 4:2:0 이 얇은 등치선·컬러바 글씨를 뭉개는 문제는 **VP9/AV1 4:4:4 + 낮은 CRF** 로 대응.

제안한 산출물 구성 (시퀀스당):

```
tmpData/gifs/temperature.preview.webm   ~600px,  2일 간격 60프레임, ~10s   (카드용)
tmpData/gifs/temperature.preview.jpg    포스터 1장                        (초기 표시)
tmpData/gifs/temperature.full.webm      ~1200px, 120프레임 전체            (확대용)
```

- 카드: `<video preload="none" poster muted loop playsinline>` → 첫 화면 수십 KB
- 확대: 라이트박스에서 `full` 로 교체, 컨트롤 노출, 재생 위치 → 날짜 매핑해 캡션 표시
- reduced-motion: autoplay 끄고 포스터만

---

## 다음에 할 일

1. **사용자 답변 4건 받기** (이게 선행 조건):
   - 확대 보기에서 등치선·컬러바 **수치를 읽어야 하는가?**
     → 아니면 VP9 4:4:4 로 끝. 읽어야 하면 프레임 PNG 온디맨드 전략을 따로 설계.
   - 앞으로의 그림 **해상도**는? (현 545×610 은 확대용으로 작다. 파이프라인에서 크게 뽑을 수 있는지)
   - 과거 월 예보를 **아카이브로 남기는가**, 최신 4개월 창만 보여주는가? (용량 계획이 갈림)
   - 실제 **PNG 샘플 1장** — 위 추정치를 실측으로 교체
2. `ffmpeg` 설치 (이 환경에 **없음**). 인코딩은 로컬에서만 — Vercel 빌드에서 돌지 않는다.
3. 프로토타입 인코딩을 떠서 용량·화질 실제 비교 후 사용자에게 제시
4. `optimize_media.py` 에 변환 단계 추가 → `ANIMATIONS` 스키마 확장 → 템플릿·CSS·라이트박스 JS
5. NWP `temperature.gif` 가 1프레임인 원인 확인

---

## 주의사항

- **`data/content/member_info.json` 에 커밋되지 않은 파괴적 변경이 있다.**
  34행 → 2행으로 줄어 구성원 32명이 빠진 상태. 의도된 편집이 아니라 **빈 덤프
  (`data/db/mepl_current.sql`, 0바이트)로 `sqlparse.py` 를 돌린 결과**다.
  `build/sqlparse.py:305` 의 `tables.setdefault()` 가 `EXTRA_ROWS` 2건만으로 테이블을
  만들고, `main()`(`:327`)이 그대로 덮어쓴다.
  → **사용자가 "관심영역 밖, 신경쓰지 말자"고 했다. 건드리지 말 것.**
  다만 **커밋에 딸려 들어가지 않도록 주의**할 것 (`git commit -a` 금지, 경로 지정 커밋).
- 서버가 내려가 있어 `scripts/01_sync_from_server.sh` 는 현재 쓸 수 없다.
- `README.md` 는 아직 GitHub Pages 기준으로 서술돼 있다. 배포는 2a2081c 에서 Vercel 로 옮겼다.
