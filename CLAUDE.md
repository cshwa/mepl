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

## 완료: `anim-section` 업그레이드 (브랜치 `test-model-figures`)

메인 페이지의 모델 예보 GIF 6개를 영상으로 바꾸고 일별 예보 확대 보기를 붙였다.
**구현 완료. 커밋 대기 중**(`build/`, `README.md`, `DEPLOY.md` 8개 파일 staged).

### 해결한 문제

| 문제 | 해결 |
|---|---|
| 첫 화면 GIF 30 MB | AV1 4:4:4 + h264 폴백 → **0.78 MB** (AV1) / 1.37 MB (h264) |
| 재생 제어 없음 | 확대 보기에 `controls`, reduced-motion 이면 카드 자동재생 차단 |
| 확대 불가 | `<dialog>` 라이트박스 + 날짜 캡션 + ← → 프레임 이동 |

### 구조

```
data/web/model/<지역>/<yyyyMM>/     지역 = kor | nwp. 매달 새 폴더만 올리면 된다
  <변수>_V<산출월>_<멤버>_<시작>-<끝>_r<해상도>_<코덱>.mp4
     시작-끝 6자리(202609-202612)   → 월평균 → 카드에 자동재생
     시작-끝 8자리(20260901-20261230) → 일별 → 라이트박스
```

| 위치 | 역할 |
|---|---|
| `build/build.py` `MODEL_REGIONS` / `MODEL_VARS` / `MODEL_CODECS` / `MODEL_DAILY_FPS` | 설정 |
| `build/build.py` `collect_animations()` | `data/web/model` 을 훑어 지역별 최신 산출월을 고름 |
| `build/build.py` `MEDIA_RE` / `_scan_month()` / `_sources()` | 파일명 파싱 |
| `build/build.py` `lfs_pointers()` | LFS 포인터가 남아 있으면 빌드 중단 |
| `build/templates/index.html.j2` | 카드 `<video>` + 확대 버튼 + `<dialog>` |
| `build/templates/base.html.j2` | `{% block scripts %}` |
| `build/assets/js/anim-lightbox.js` | 라이트박스 동작 |
| `build/assets/css/site.css` | `.anim-zoom`, `.anim-lightbox-*` |
| `build/check_links.py` | `data-sources` 안의 URL 까지 검사 |

### 설계상 알아둘 것

- **날짜 캡션은 프레임 수를 하드코딩하지 않는다.** Vercel 빌드에 `ffprobe` 가 없어
  빌드 시점에 프레임 수를 알 수 없다. 그래서 JS 가 런타임에 역산한다:
  `N = round(duration × fps)`, `step = (end − start) / (N − 1)`.
  프레임 수가 바뀌어도 자동으로 맞고, `MODEL_DAILY_FPS` 만 인코딩과 같으면 된다.
- **코덱 문자열은 실측값이다.** `av01.1.04M.08`, `avc1.640016` 은 파일의 `av1C`/`avcC`
  박스에서 읽었다. 틀리면 브라우저가 소스를 집어든 뒤 디코딩에 실패해도 다음
  `<source>` 로 넘어가지 않는다(검은 화면). 초기에 profile 0(4:2:0)으로 잘못 적었다가
  고쳤다.
- **VP9 는 뺐다.** AV1 을 지원하는 브라우저는 AV1 을, 나머지는 h264 를 가져가므로
  VP9 4:4:4 가 쓰이는 구간이 사실상 없다. 되살릴 때는 `codecs=vp9` 로 쓰지 말고
  `vp09.01.30.08` 처럼 프로파일을 명시해야 한다.
- **`tojson` 은 `"` 를 이스케이프하지 않는다.** `data-sources` 는 반드시 작은따옴표
  속성이어야 한다.
- **`*.mp4` 는 Git LFS 로 관리된다**(`.gitattributes`). 저장소에는 130바이트 포인터가
  들어가고 실제 내용은 LFS 서버에 있다. `git-lfs` 없이 체크아웃하면 포인터가 그대로
  작업 트리에 남는데, 그걸 배포하면 페이지도 뜨고 `check_links` 도 통과하는데 영상만
  재생되지 않는다. `build.py` 의 `lfs_pointers()` 가 빌드 단계에서 끊는다.
  **Vercel 은 LFS 기본값이 꺼짐이라 프로젝트 설정에서 켜고 재배포해야 한다.**
- 과거 산출월 폴더도 `site/` 로 복사된다. 페이지에서 링크하지 않지만 URL 로 열람 가능.
  나중에 연구활동 탭에 과거 예측 목록을 붙일 계획(사용자 확인됨).

### 남은 일

1. **mp4 12개 전부 faststart 가 안 돼 있다** (`moov` 가 `mdat` 뒤). 재생 전에 파일 끝을
   따로 받아와야 해서 첫 재생이 느리다. 로컬 `python -m http.server` 는 Range 를
   지원하지 않아 더 심하다. 재인코딩 없이 고칠 수 있다:
   `ffmpeg -i in.mp4 -c copy -movflags +faststart out.mp4`.
   근본적으로는 MATLAB 인코딩 단계에 `-movflags +faststart` 를 넣는 게 맞다.
2. **`data/web/tmpData/` 의 옛 GIF 29 MB 가 git 에 남아 있다.** 이제 아무도 참조하지
   않는다. 지울지 미정 — 이력에서 빼려면 별도 작업이 필요하다.
3. 연구활동 탭에 과거 산출월 아카이브 페이지 만들기.
4. **Vercel 프로젝트 설정에서 Git LFS 를 켰는지 확인**(Settings → Git → Git LFS).
   켜고 나서 재배포해야 적용된다. 안 켜면 빌드가 `lfs_pointers()` 에서 멈춘다.
5. **브라우저에서 실제 동작을 확인한 적이 없다.** 라이트박스 열기·날짜 캡션·
   ← → 이동 모두 정적 검증만 했다. `codec-test.html`(실험용으로 만들었던 코덱 진단
   페이지)도 아직 결과를 못 봤다 — 지금은 `site/` 에만 있어 다음 빌드에 사라진다.
6. 커밋. 경로 지정해 담을 것. `CLAUDE.md` 는 현재 staged 에 없다.

### 참고: 인코딩 쪽 (별도 저장소 `~/projects/kmofs`)

`src/matlab/fig_post/plot_distribution_gn.m` 이 영상을 만든다. 이 저장소 밖이다.

- 파일명은 루프 *전에* `i_t_list([1,end])` 로 짓는데, 루프 안에서 입력 파일이 없으면
  `continue` 로 조용히 건너뛴다. 그래서 **이름이 내용과 어긋날 수 있다.** 실제로
  마지막 프레임은 12-30 인데 파일명은 01-01 이었던 적이 있다(사용자가 수정함).
- `i_times = 1:2:215` 가 홀수 인덱스만 집어 **마지막 예보일이 빠진다.**
  사용자가 "신경쓰지 말자"고 함.
- `day/` 안에 10바이트짜리 빈 파일 6개가 있다. 무해. 사용자가 "그냥 두자"고 함.

---

## 주의사항

- **`scripts/02_build.sh` 를 함부로 돌리지 말 것.** 앞단의 `sqlparse.py` 가
  `data/content/*.json` 을 덮어쓰는데, `data/db/` 가 없거나 덤프가 비어 있으면
  내용이 날아간다. `build/sqlparse.py:305` 의 `tables.setdefault()` 가 `EXTRA_ROWS`
  2건만으로 테이블을 만들고 `main()`(`:327`)이 그대로 덮어쓰기 때문이다.
  실제로 `member_info.json` 이 34행 → 2행으로 줄어든 적이 있다(이후 복구됨).
  → 콘텐츠를 건드리지 않고 사이트만 다시 만들 때는 **`build.py` 와 `check_links.py`
  두 개만** 돌린다.
- **커밋은 경로를 지정해서** 한다 (`git add -A` / `git commit -a` 금지). 의도치 않은
  `data/content/*.json` 변경이 딸려 들어갈 수 있다.
- `data/db/` 와 `data/raw/` 는 현재 로컬에 없다. 서버도 내려가 있어
  `scripts/01_sync_from_server.sh` 로 다시 받을 수 없다.
- **`conda activate homepage` 하고 작업할 것.** `jinja2`(빌드)와 `git-lfs`(mp4)가
  둘 다 이 환경에만 있다. 없으면 `build.py` 는 `ModuleNotFoundError`, `git status` 는
  `clean filter 'lfs' failed` 로 죽는다(`filter.lfs.required true`).
- `README.md` 와 `DEPLOY.md` 는 아직 GitHub Pages 기준으로 서술돼 있다. 배포는
  2a2081c 에서 Vercel 로 옮겼다. (모델 영상 관련 서술은 2026-09-19 에 갱신했다.)
