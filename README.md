# 해양환경예측연구실 홈페이지 → GitHub Pages 정적 사이트

서울대학교 지구환경과학부 해양환경예측연구실 홈페이지를 GitHub Pages 무료 플랜에서
서비스할 수 있는 정적 사이트로 옮기기 위한 저장소입니다.

**배포 완료 — https://cshwa.github.io/mepl/** (2026-09-14)

원본 홈페이지는 `mepl.snu.ac.kr` 의 `/var/www/html` 에서 PHP 5.4 + Smarty + MySQL 로
돌아가며, **2026-08-24 부터 Apache 기동 실패로 내려가 있는 상태**입니다. 서버 구조와
장애 현황은 [`MEPL_SERVER_STRUCTURE.md`](MEPL_SERVER_STRUCTURE.md) 에 정리했습니다.

| 문서 | 내용 |
|---|---|
| [`DEPLOY.md`](DEPLOY.md) | 배포 절차, 갱신 방법, 문제 해결 |
| [`PRIVACY_AUDIT.md`](PRIVACY_AUDIT.md) | **공개 범위·개인정보 점검 결과 — 조치 필요 항목 있음** |
| [`MEPL_SERVER_STRUCTURE.md`](MEPL_SERVER_STRUCTURE.md) | mepl 서버 전체 구조 |

> **서버는 읽기만 합니다.** 이 저장소의 어떤 스크립트도 `mepl` 서버에 쓰지 않습니다.
> rsync 는 내려받기만 하고 `--delete` 를 쓰지 않으며, DB 덤프도 서버에 파일을 만들지 않고
> 표준출력으로 흘려받습니다.

---

## 무엇이 만들어지는가

정적 HTML **194개 페이지, 약 128 MB**. 메뉴 구성과 로고는 원본 홈페이지에서 가져왔고,
글꼴·배경·패널은 새로 짰습니다. 라이트/다크 모드를 모두 지원하고 휴대폰 화면까지 대응합니다.

| 메뉴 | 페이지 | 원본 테이블 | 건수 |
|---|---|---|---|
| 연구실소개 | 해양물리란?, 해양환경예측연구실 | `intro_mep`, `intro_lab` | — |
| 구성원소개 | 교수님 소개, 연구실원, 졸업생 | `professor_info`, `member_info` | 1 / 32 |
| 연구활동 | 발표논문, 학회발표 및 교육, 세미나 | `study_thesis`, `study_conference`, `study_seminar` | 12 / 21 / 32 |
| 게시판 | 공지사항, 수업, 회원게시판, 사진첩 | `board_notice`, `board_class`, `board_member`, `board_photo` | 5 / 15 / 1 / 85 |
| 장비 | 장비 | `board_equ` | 8 |
| (꼬리말) | 관련 사이트 | `sitelink` | 4 |

게시판은 글 하나당 정적 페이지 하나로 미리 생성됩니다. 정적 사이트이므로 **글쓰기,
로그인, 관리자 기능은 없습니다.**

### 모델 예보는 메인 페이지 영상 6개로 들어갑니다

**포함** — 메인 페이지 상자 6개(수온·염분·해류 × 우리나라 주변해/북서태평양). 원본
홈페이지 메인의 핵심 구성 요소라 그대로 가져왔습니다.

원본은 애니메이션 GIF 합계 30 MB 였고, 6개 전부 `<main>` 최상단이라 `loading="lazy"` 가
무력했습니다. 재생을 멈출 방법도, 확대해서 등치선·컬러바 값을 읽을 방법도 없었습니다.
지금은 **AV1 4:4:4 + h264 폴백 영상**으로 바꿨습니다.

| | 내용 | 첫 화면 전송량 |
|---|---|---|
| 카드 | 월평균 4개월치 | **0.78 MB** (AV1) / 1.37 MB (h264) |
| 확대 보기 | 일별 예보 (2일 간격, 약 4개월) | 0 — 확대 버튼을 눌러야 받습니다 |

- 카드는 `preload="metadata"` + 자동재생, 확대 보기는 `preload="none"` 이라 누르기
  전에는 내려받지 않습니다.
- 확대 보기는 `<dialog>` 라이트박스입니다. 재생 위치를 **날짜로 환산해 표시**하고,
  ← → 로 한 프레임씩 옮길 수 있습니다.
- `prefers-reduced-motion: reduce` 이면 카드 자동재생을 끕니다. CSS 규칙만으로는
  GIF·영상 재생을 막을 수 없어 JS 로 처리합니다.

영상은 `data/web/model/<지역>/<yyyyMM>/` 에 둡니다. **매달 새 `yyyyMM` 폴더만 올리면
되고 코드는 건드리지 않습니다** — `build/build.py` 의 `collect_animations()` 가 지역마다
가장 최근 폴더를 골라 씁니다. 자세한 절차는 [`DEPLOY.md`](DEPLOY.md) 의 「모델 예보
영상을 갱신할 때」를 보세요.

**제외** — 원본의 `자동화(YS)` / `자동화(NWP)` 메뉴가 보여주던 일자별 예보 그림 아카이브.
전체가 YSECS 178 GB, NWP 74 GB 로 무료 호스팅 한도(1 GB)와 자릿수가 다릅니다. YSECS
파이프라인은 2025-07-09 이후 신규 산출이 없습니다.

과거 산출월 폴더는 페이지에서 링크하지 않지만 `site/` 로 그대로 복사되어 **URL 로는 계속
열람할 수 있습니다.** 나중에 연구활동 탭에 과거 예측 목록을 붙일 계획입니다.

---

## 공개 범위

무료 GitHub Pages 는 **public 저장소에서만** 동작합니다. 커밋하는 순간 공개되므로
개인정보가 들어간 테이블은 애초에 변환 대상에서 뺐습니다.

**제외 — 저장소에 들어가지 않음**

| 대상 | 이유 |
|---|---|
| `member` 테이블 | 로그인 계정: 아이디, 비밀번호, 이메일, 연락처 |
| `board_free` 테이블 | 자유게시판: 비밀글 기능이 있어 공개 부적합 |
| 모든 게시판의 `pw` 컬럼 | 글 비밀번호 |
| `member_info.email` | 구성원 개인 이메일 |
| 위 항목에 딸린 첨부파일 | 참조되지 않는 업로드는 아예 복사하지 않음 |

범위를 바꾸려면 `build/sqlparse.py` 의 `EXCLUDE_TABLES` / `EXCLUDE_COLUMNS` 를 고친 뒤
다시 빌드하면 됩니다. 지도교수 연락처(`professor_info`)는 공개 정보로 보아 남겨 두었습니다.

> **점검 결과 조치가 필요한 항목이 있습니다.** 본문 텍스트는 걸렀지만 **첨부 문서의
> 내용까지는 거르지 않아**, 학술행사 자료집 PDF 2건에 제3자 이메일 약 180개가 들어
> 있습니다. 상세와 조치 방법은 [`PRIVACY_AUDIT.md`](PRIVACY_AUDIT.md) 를 보세요.

**커밋되는 것** — `data/content/*.json`(추려낸 콘텐츠), `data/web/`(참조된 첨부 + 메인 애니메이션 GIF)
**커밋되지 않는 것** — `data/db/`(원본 MySQL 덤프), `data/raw/`(서버 원본), `site/`(빌드 산출물)

---

## 디렉터리 구조

```
mepl/
├── build/
│   ├── sqlparse.py        MySQL 덤프 -> data/content/*.json (공개 범위 필터, 인코딩 처리)
│   ├── sanitize.py        본문 HTML 정리 (Word/한글 편집기 잔재 제거)
│   ├── optimize_media.py  참조된 첨부만 추려 이미지 축소 -> data/web/
│   ├── build.py           JSON + 템플릿 -> site/ (정적 HTML)
│   ├── check_links.py     생성된 사이트의 내부 링크 검증
│   ├── check_encoding.py  구형 덤프의 인코딩 복원율 점검
│   ├── templates/         Jinja2 템플릿
│   └── assets/            사이트 CSS/JS + 원본 로고·CI 이미지
│       └── js/anim-lightbox.js   모델 예보 확대 보기(라이트박스)
├── data/
│   ├── db/                원본 MySQL 덤프          (git 제외)
│   ├── raw/               서버에서 받은 원본       (git 제외)
│   ├── content/           공개 대상 콘텐츠 JSON     (커밋)
│   └── web/               공개 대상 첨부파일        (커밋)
│       ├── uploads/       게시글 첨부
│       └── model/         모델 예보 영상
│           └── <지역>/<yyyyMM>/   kor|nwp, 산출월별 폴더
├── scripts/
│   ├── 01_sync_from_server.sh   서버 -> 로컬 (읽기 전용)
│   └── 02_build.sh              전체 빌드 파이프라인
├── site/                  빌드 산출물             (git 제외)
├── .github/workflows/pages.yml  GitHub Pages 자동 배포
├── DEPLOY.md              배포 절차·갱신 방법·문제 해결
├── PRIVACY_AUDIT.md       공개 범위·개인정보 점검 결과
└── MEPL_SERVER_STRUCTURE.md     mepl 서버 전체 구조 문서
```

---

## 사용법

필요한 것: Python 3.10+, `jinja2`, `Pillow`. 서버에서 자료를 다시 받으려면 `ssh mepl` 접속이 되어야 합니다.

```bash
# 1) 서버에서 원본 받기 (읽기 전용)
bash scripts/01_sync_from_server.sh all

# 2) 전체 빌드 (파싱 -> 최적화 -> 생성 -> 검증)
bash scripts/02_build.sh

# 3) 로컬 미리보기
python3 -m http.server -d site 8000    # http://localhost:8000
```

`python3 -m http.server` 는 종료할 때까지 터미널을 붙잡고 있습니다. 사이트는 **브라우저를
따로 열어** 확인하고, 터미널을 되찾으려면 `Ctrl+C` 를 누르세요.

개별 실행도 됩니다.

```bash
python3 build/sqlparse.py        # 덤프 -> JSON
python3 build/optimize_media.py  # 첨부 추리기 + 축소
python3 build/build.py           # 정적 HTML 생성
python3 build/check_links.py     # 링크 검증
```

> **`data/db/` 와 `data/raw/` 가 없을 때는 `scripts/02_build.sh` 를 쓰지 마세요.**
> 앞단의 `sqlparse.py` 가 빈 덤프로 `data/content/*.json` 을 덮어써 내용이 날아갑니다.
> 콘텐츠를 건드리지 않고 사이트만 다시 만들 때는 `build.py` 와 `check_links.py` 두 개만
> 돌리면 됩니다.

배포는 `main` 에 push 하면 GitHub Actions 가 `build/build.py` 를 돌려 자동으로 올립니다.
자세한 절차는 [`DEPLOY.md`](DEPLOY.md) 를 보세요.

---

## 알아 둘 점

**1. 콘텐츠는 현재 운영 중인 DB 기준입니다.**
`data/db/mepl_current.sql` 은 서버의 운영 DB 를 `mysqldump --default-character-set=binary
--single-transaction` 으로 받은 것입니다. 서버에는 파일을 만들지 않고 SSH 표준출력으로
흘려받았습니다. `build/sqlparse.py` 는 `data/db/` 안에서 **가장 최근 .sql 파일을 자동으로
고릅니다.** 갱신하려면 새로 받아 놓고 다시 빌드하면 됩니다.

```bash
bash scripts/01_sync_from_server.sh db
bash scripts/02_build.sh
```

**2. 인코딩은 덤프 종류에 따라 자동 처리됩니다.**
서버에 함께 보관돼 있던 2019년 백업(`mepl_mysql_20190917.sql`)은 latin1 컬럼에 UTF-8
바이트가 들어간 상태로 떠져서 한글이 이중 인코딩돼 있었고, 그중 3건은 바이트가 유실돼
자동 복원이 불가능했습니다(`김창?`, `조?` 등). 현재 쓰는 binary 덤프에는 이 문제가
없습니다. `sqlparse.py` 는 파일에 한글이 직접 들어 있는지로 두 경우를 구분해, 구형
덤프일 때만 복원 루틴(`demojibake`)을 돌립니다. 복원율은 `python3 build/check_encoding.py`
로 확인할 수 있습니다.

**3. 본문 HTML 을 정리해서 씁니다.**
상당수 게시글이 MS Word 나 한글(HWP)에서 붙여넣은 것이라, 지도교수 소개 한 건에만
한글 편집기가 심은 JSON 메타데이터가 94 KB 들어 있었습니다. `build/sanitize.py` 가
주석·`<style>` 블록·Office 전용 태그·깨진 속성·인라인 폰트 지정을 걷어내고 본문만
남깁니다(지도교수 소개 기준 209 KB → 36 KB). 서식은 사이트 CSS 가 담당하고, 노출된
URL 은 링크로 바꿉니다.

**4. DB 를 고치지 않고 사이트 내용만 바로잡습니다.**
서버 DB 는 읽기만 하므로, 운영 DB 가 최신이 아닌 부분은 `build/sqlparse.py` 의 두
설정으로 사이트에서만 바로잡습니다. DB 를 다시 받아도 유지됩니다.

| 설정 | 용도 | 적용한 내용 |
|---|---|---|
| `FIELD_OVERRIDES` | 기존 행의 값 교체 | 지도교수 사진 교체 / 2022-12-21 박사 졸업자 4명(양희원·조은별·정지훈·이승태)을 `박사과정` → `졸업생` 으로 정정하고 학위논문 제목 보충 |
| `EXTRA_ROWS` | DB 에 없는 항목 추가 | 정광욱(2022-06-14 박사 졸업) 구성원 등록 |

정정 근거는 모두 학위논문 게시판(`study_thesis`)의 졸업 발표 기록이며, 추측한 값은
없습니다. 근본적으로는 서버의 `member_info` 를 갱신하는 것이 맞습니다.

**5. 디자인**
원본의 색 계열(짙은 남색 + 시안)은 이어받되 글꼴·여백·패널은 새로 짰습니다. 본문 글꼴은
Pretendard 를 jsDelivr CDN 에서 불러오고, 실패하면 시스템 한글 글꼴로 떨어집니다. 로고와
꼬리말 CI 는 원본 이미지를 그대로 씁니다. 색·여백·모서리 값은 `build/assets/css/site.css`
맨 위의 토큰에 모여 있어 그쪽만 고치면 전체 톤이 바뀝니다.

**6. 무료 플랜 한도**
사이트 1 GB, 저장소 1 GB 권장, 대역폭 100 GB/월, 시간당 빌드 10회. 현재 사이트 약
131 MB(그중 애니메이션 GIF 30 MB)로 여유가 있습니다. 예보 그림 아카이브를 더 넣는다면
이 한도가 바로 문제가 됩니다.

**7. 원본의 동적 기능은 재현하지 않았습니다.**
게시판 글쓰기/수정/삭제, 회원 가입과 로그인, 관리자 페이지, `phpMyAdmin`, 자유게시판은
모두 빠집니다. 글 작성이 계속 필요하다면 GitHub Issues 나 외부 폼 서비스를 붙이는 방식을
따로 검토해야 합니다.

**8. 저장소를 private 으로 바꿀 수 없습니다.**
무료 플랜에서 Pages 는 public 저장소만 서비스하므로, private 으로 바꾸면 사이트가
내려갑니다. 유료 플랜(Pro)으로 올려도 **배포된 페이지는 계속 전체 공개**이므로,
개인정보 보호 목적이라면 private 전환은 해결책이 아닙니다. 공개하지 않을 것은 애초에
게시 대상에서 빼는 편이 확실합니다. 자세한 비교는
[`PRIVACY_AUDIT.md`](PRIVACY_AUDIT.md) 5장에 있습니다.
