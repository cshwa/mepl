# 배포 절차 (GitHub Pages 무료 플랜)

## 현재 상태

| 항목 | 값 |
|---|---|
| 사이트 | **https://cshwa.github.io/mepl/** (2026-09-14 배포, 정상) |
| 저장소 | `github.com/cshwa/mepl` — **public**, 기본 브랜치 `main` |
| 인증 | SSH 키 (`~/.ssh/id_ed25519`) |
| 배포 방식 | GitHub Actions (`.github/workflows/pages.yml`) |

`main` 에 push 하면 자동으로 다시 배포됩니다. 아래 1~3장은 처음 한 번 한 설정의
기록이고, 평소에는 [4장 내용 갱신](#4-내용-갱신)만 보면 됩니다.

> 공개 범위와 개인정보 점검 결과는 [`PRIVACY_AUDIT.md`](PRIVACY_AUDIT.md) 에 있습니다.
> **배포 전에 반드시 확인하세요.**

---

## 0. 시작 전 확인

- **저장소는 public 이어야 합니다.** 무료 플랜에서 Pages 는 public 저장소만
  서비스합니다. private 으로 바꾸면 사이트가 내려갑니다.
- 따라서 **커밋되는 모든 것이 공개됩니다.** `.gitignore` 가 원본 MySQL 덤프
  (`data/db/`)와 서버 원본(`data/raw/`)을 막고 있습니다. **이 두 줄을 지우지 마세요.**
  덤프에는 회원 계정의 아이디·비밀번호·이메일이 들어 있습니다.

---

## 1. 빌드와 확인

```bash
bash scripts/02_build.sh
python3 -m http.server -d site 8000     # http://localhost:8000
```

`check_links.py` 가 "끊어진 참조 없음" 을 출력하는지 확인합니다.

`python3 -m http.server` 는 종료할 때까지 터미널을 붙잡습니다. 사이트는 **브라우저를
따로 열어** 확인하고, 터미널을 되찾으려면 `Ctrl+C` 를 누르세요.

---

## 2. 저장소 준비 (완료됨)

```bash
git init && git branch -M main
git add .
git status        # data/db, data/raw, site 가 목록에 없어야 정상
git commit -m "MEPL 홈페이지 정적 사이트 초기 구축"
git remote add origin git@github.com:cshwa/mepl.git
git push -u origin main
```

### 인증 — SSH 를 쓴 이유

HTTPS 로 밀면 매번 Personal Access Token 을 넣어야 하고, 토큰이 터미널·기록에
남습니다. SSH 키를 GitHub 에 등록하면 그 과정이 없습니다.

```bash
cat ~/.ssh/id_ed25519.pub     # 출력값을 GitHub → Settings → SSH keys 에 등록
ssh -T git@github.com         # "Hi cshwa! You've successfully authenticated" 확인
```

---

## 3. Pages 켜기

저장소 **Settings → Pages → Build and deployment → Source** 를 **GitHub Actions** 로
지정합니다.

### 실제로 겪은 문제

UI 에서 Source 를 바꿔도 Pages 사이트가 생성되지 않아, 워크플로가 계속
`configure-pages` 단계에서 실패했습니다(실행 #1, #2). 빌드 자체는 매번 통과했고
그 다음 단계만 막힌 상태였습니다.

```
✓ 정적 사이트 생성
✓ 링크 검증
✗ Run actions/configure-pages@v5      ← 여기서 중단
· Run actions/upload-pages-artifact@v3   (건너뜀)
```

**해결** — 워크플로가 Pages 사이트를 직접 만들도록 `enablement: true` 를 주었습니다.
설정 화면을 거치지 않아도 배포됩니다. 실행 #3 에서 성공했습니다.

```yaml
- uses: actions/configure-pages@v5
  with:
    enablement: true
```

같은 증상이 나면 이 옵션이 들어 있는지, 그리고 **Settings → Actions → General →
Workflow permissions** 가 `Read and write permissions` 인지 확인하세요.

---

## 4. 내용 갱신

### 콘텐츠·디자인을 고쳤을 때

```bash
bash scripts/02_build.sh
git add -A
git commit -m "무엇을 고쳤는지"
git push
```

push 하면 Actions 가 자동으로 다시 배포합니다. 진행 상황은
[Actions 탭](https://github.com/cshwa/mepl/actions) 에서 볼 수 있습니다.

### 최신 DB 내용을 반영할 때

`scripts/01_sync_from_server.sh db` 가 운영 DB 를 그대로 받아옵니다. 서버에 파일을
만들지 않고 SSH 표준출력으로 흘려받으며, DB 자격증명은 서버의
`/var/www/html/configs/config.conf` 에서 읽어 씁니다(로컬에 남지 않습니다).

```bash
bash scripts/01_sync_from_server.sh db     # data/db/mepl_current.sql 갱신
bash scripts/02_build.sh                   # 다시 빌드
git add -A && git commit -m "콘텐츠 갱신" && git push
```

`build/sqlparse.py` 는 `data/db/` 안에서 가장 최근 `.sql` 파일을 자동으로 고르므로
경로를 고칠 필요가 없습니다.

### 모델 예보 영상을 갱신할 때

매달 반복하는 작업입니다. **`data/web/model/` 에 새 `yyyyMM` 폴더를 만들어 넣는 것이
전부이고, 코드는 고치지 않습니다.** `build/build.py` 의 `collect_animations()` 가 지역마다
가장 최근 폴더를 자동으로 골라 씁니다.

```bash
# 1) 산출월 폴더를 만들고 영상을 넣는다 (지역별 6개씩)
mkdir -p data/web/model/kor/202610 data/web/model/nwp/202610
cp .../Kor/*_r150_{av1444,h264}.mp4      data/web/model/kor/202610/
cp .../Kor/day/*_r150_{av1444,h264}.mp4  data/web/model/kor/202610/
cp .../NWP_fit/*_r150_{av1444,h264}.mp4      data/web/model/nwp/202610/
cp .../NWP_fit/day/*_r150_{av1444,h264}.mp4  data/web/model/nwp/202610/

# 2) 빌드와 검증 (DB 는 건드리지 않으므로 02_build.sh 를 쓰지 않는다)
python3 build/build.py
python3 build/check_links.py

# 3) 확인 후 커밋
python3 -m http.server -d site 8000
git add data/web/model            # 경로를 지정해 담는다 (git add -A / commit -a 금지)
git commit -m "모델 예보 영상 2026년 10월 산출 반영"
git push
```

> `git add -A` 나 `git commit -a` 를 쓰지 마세요. `data/content/member_info.json` 처럼
> 의도치 않은 변경이 딸려 들어갈 수 있습니다. 올릴 경로만 지정해 담으세요.

#### 파일명 규칙

```
<변수>_V<산출월>_<멤버>_<시작>-<끝>_r<해상도>_<코덱>.mp4
```

| 부분 | 값 | 비고 |
|---|---|---|
| 변수 | `temp` / `salt` / `curr` | 수온 / 염분 / 해류 |
| 시작-끝 | **6자리**(`202610-202701`) → 월평균 | 카드에 자동재생으로 들어감 |
| | **8자리**(`20261001-20270130`) → 일별 | 확대 보기(라이트박스)에 들어감 |
| 코덱 | `av1444` / `h264` | 앞의 것이 우선. 둘 다 있어야 함 |

자릿수로 월평균과 일별을 구분하므로 **날짜 자릿수를 틀리면 엉뚱한 자리에 들어갑니다.**
월평균이 없는 변수는 카드 자체가 안 생기고, 일별만 없으면 확대 버튼만 빠집니다.

#### 주의할 점

**날짜 캡션은 파일명에서 계산합니다.** 확대 보기는 재생 위치를 날짜로 환산해 보여주는데,
그 기준이 파일명의 시작·끝 날짜입니다. **파일명이 실제 프레임과 어긋나면 캡션이 통째로
틀립니다.** 실제로 인코딩 스크립트가 존재하지 않는 날짜를 파일명에 넣은 적이 있습니다
(마지막 프레임은 12-30 인데 파일명은 01-01). 새 영상을 올리기 전에 마지막 프레임에
그려진 날짜와 파일명 끝값이 같은지 확인하세요.

```bash
ffprobe -v error -select_streams v:0 -count_frames \
        -show_entries stream=nb_read_frames -of csv=p=0 <파일>
```

**프레임률이 바뀌면 `build/build.py` 의 `MODEL_DAILY_FPS` 도 고쳐야 합니다.** 라이트박스는
`프레임 수 = 재생시간 × fps` 로 역산해 날짜 간격을 구합니다. 프레임 수가 달라지는 건
괜찮지만 fps 가 어긋나면 날짜가 밀립니다. 현재 값은 `3` 입니다.

**코덱 문자열은 실제 비트스트림과 맞아야 합니다.** `MODEL_CODECS` 의 `codecs=` 값
(`av01.1.04M.08`, `avc1.640016`)은 파일의 `av1C`/`avcC` 박스에서 읽은 값입니다. 인코딩
설정(프로파일·레벨)을 바꾸면 이 값도 같이 고쳐야 합니다. **틀리면 브라우저가 그 소스를
집어든 뒤 디코딩에 실패해도 다음 `<source>` 로 넘어가지 않아 검은 화면이 됩니다.**

#### Git LFS — 배포 전 반드시 확인

`.gitattributes` 가 `*.mp4` 를 **Git LFS** 로 잡고 있습니다. 저장소에는 실제 영상 대신
130바이트짜리 포인터 텍스트가 들어가고, 내용은 별도 서버에 보관됩니다.

```
version https://git-lfs.github.com/spec/v1
oid sha256:...
size 296877
```

**Vercel 은 LFS 를 지원하지만 기본값이 꺼짐입니다.** 프로젝트 설정에서 Git LFS 를 켜야
빌드할 때 실제 파일을 받아옵니다. 켠 뒤에는 **반드시 재배포**해야 적용됩니다
(Project Settings → Git → Git LFS).

켜지 않으면 `build/build.py` 가 포인터 텍스트를 영상인 줄 알고 그대로 복사해, 배포된
사이트에서 **영상 6개가 전부 재생되지 않습니다.** `check_links.py` 는 파일이 있는지만
보므로 이 경우를 잡지 못합니다. 페이지도 정상으로 뜨고 링크 검증도 통과하는데 영상만
안 나오는 형태라 원인을 찾기 어렵습니다.

배포된 파일이 포인터인지는 크기로 바로 알 수 있습니다.

```bash
curl -sI https://<배포주소>/model/kor/202609/temp_V202609_ens5_202609-202612_r150_av1444.mp4 \
  | grep -i content-length      # 130 근처면 포인터, 57780 이면 정상
```

로컬에서 LFS 파일을 받아오지 못한 경우도 같은 증상이 납니다. `git lfs pull` 로 채우거나,
`git lfs ls-files -s` 로 실제 크기가 잡히는지 확인하세요.

#### 과거 산출월

이전 달 폴더는 지우지 않습니다. 페이지에서 링크하지는 않지만 `site/` 로 그대로 복사되어
URL 로 열람할 수 있습니다. 배포 용량이 매달 약 23 MB 씩 늘어납니다.

---

### DB 를 고치지 않고 사이트 내용만 바로잡을 때

서버 DB 는 읽기만 하므로, 사이트에서만 바꿀 내용은 `build/sqlparse.py` 의 두 설정에
적습니다. DB 를 다시 받아도 유지됩니다.

| 설정 | 용도 | 적용 사례 |
|---|---|---|
| `FIELD_OVERRIDES` | 기존 행의 값 교체 | 지도교수 사진 교체, 2022-12 박사 졸업자 4명 분류 정정 |
| `EXTRA_ROWS` | DB 에 없는 항목 추가 | 정광욱(2022-06 박사 졸업) 구성원 등록 |

---

## 5. 게시 내용을 내려야 할 때

개인정보나 저작권 문제로 이미 올라간 파일을 지워야 하는 경우입니다.
자세한 배경은 [`PRIVACY_AUDIT.md`](PRIVACY_AUDIT.md) 4장을 보세요.

```bash
# 1) 게시 대상에서 제외 (build/sqlparse.py 의 EXCLUDE_* 수정 후)
bash scripts/02_build.sh
git add -A && git commit -m "첨부 제외" && git push

# 2) 커밋 이력에서도 지우기 — 이력 재작성이 필요하다
brew install git-filter-repo
git filter-repo --invert-paths --path data/web/uploads/<파일명>
git remote add origin git@github.com:cshwa/mepl.git
git push --force origin main
```

> 강제 푸시는 되돌리기 어렵습니다. 실행 전에 저장소 전체를 복사해 두세요.

---

## 6. 도메인을 붙이려면 (선택)

`mepl.snu.ac.kr` 같은 기존 도메인을 이 사이트로 향하게 하려면:

1. **Settings → Pages → Custom domain** 에 도메인 입력
2. DNS 에 레코드 추가 — 서브도메인이면 `CNAME` 을 `cshwa.github.io` 로
3. **Enforce HTTPS** 체크 (인증서 발급에 몇 분 걸립니다)

도메인을 저장하면 GitHub 가 저장소에 `CNAME` 파일을 만듭니다. 이 파일은 빌드할 때
`site/` 가 새로 만들어지면서 사라지므로, `build/build.py` 의 `.nojekyll` 생성 부분
옆에 한 줄을 더해야 합니다.

```python
(SITE / "CNAME").write_text("mepl.snu.ac.kr\n", encoding="utf-8")
```

> 학내 도메인은 기관 DNS 관리 권한이 필요합니다. 또한 이 전환은 기존 서버의
> 홈페이지를 대체하는 것이므로, 도메인을 옮기기 전에 연구실 내부 합의가 필요합니다.

---

## 문제가 생기면

| 증상 | 확인할 것 |
|---|---|
| Actions 실패 — `configure-pages` | `enablement: true` 유무, Workflow permissions |
| Actions 실패 — 링크 검증 | 로컬에서 `python3 build/check_links.py` 실행 |
| 페이지는 뜨는데 이미지가 안 보임 | 〃 |
| 한글이 깨져 보임 | `python3 build/check_encoding.py` 로 복원율 확인 |
| 404 | Settings → Pages 의 Source 가 **GitHub Actions** 인지 |
| 배포가 반영 안 됨 | 시간당 빌드 10회 한도. 잠시 후 재시도 |
| push 시 인증 실패 | `ssh -T git@github.com` 으로 SSH 키 등록 확인 |
| 모델 영상만 재생 안 됨 (페이지·링크는 정상) | **Git LFS 미활성**. Vercel 프로젝트 설정에서 켜고 재배포. 배포된 mp4 의 Content-Length 가 130 근처면 포인터다 |
