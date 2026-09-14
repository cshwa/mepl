# 배포 절차 (GitHub Pages 무료 플랜)

처음 한 번만 하면 되는 설정과, 이후 내용을 갱신하는 방법입니다.

---

## 0. 시작 전 확인

- **저장소는 public 이어야 합니다.** GitHub Pages 는 무료 플랜에서 public 저장소만
  서비스합니다. private 저장소로 Pages 를 쓰려면 Pro/Team 유료 플랜이 필요합니다.
- 따라서 **커밋되는 모든 것이 공개됩니다.** `.gitignore` 가 원본 MySQL 덤프(`data/db/`)와
  서버 원본(`data/raw/`)을 막고 있습니다. 이 두 줄을 지우지 마세요. 덤프에는 회원
  계정의 아이디·비밀번호·이메일이 들어 있습니다.
- 공개 범위를 다시 확인하려면 [`README.md` 의 공개 범위](README.md#공개-범위) 절을 보세요.

---

## 1. 빌드와 확인

```bash
bash scripts/02_build.sh
python3 -m http.server -d site 8000     # http://localhost:8000 에서 확인
```

`check_links.py` 가 "끊어진 참조 없음" 을 출력하는지 확인합니다.

---

## 2. 저장소 만들기

```bash
cd /Users/cshwa/claude_code_project/mepl

git init
git branch -M main
git add .
git status        # data/db, data/raw, site 가 목록에 없어야 정상
git commit -m "MEPL 홈페이지 정적 사이트 초기 구축"
```

`git status` 에 `data/db/` 나 `data/raw/` 가 보이면 `.gitignore` 가 적용되지 않은
것이므로, 커밋하지 말고 먼저 원인을 확인하세요.

GitHub 에 빈 public 저장소를 만든 뒤 (예: `mepl-homepage`):

```bash
git remote add origin https://github.com/<계정>/mepl-homepage.git
git push -u origin main
```

---

## 3. Pages 켜기

저장소 웹페이지에서:

1. **Settings → Pages** 로 이동
2. **Build and deployment → Source** 를 **GitHub Actions** 로 지정

이것으로 끝입니다. `.github/workflows/pages.yml` 이 이미 들어 있어서, push 하면
Actions 가 `python build/build.py` 를 돌려 `site/` 를 Pages 에 올립니다.

**Actions** 탭에서 진행 상황을 볼 수 있고, 완료되면 주소가 나옵니다.

| 저장소 이름 | 주소 |
|---|---|
| `<계정>.github.io` | `https://<계정>.github.io/` |
| 그 외 (예: `mepl-homepage`) | `https://<계정>.github.io/mepl-homepage/` |

사이트의 모든 링크는 상대경로로 만들어져 있어 두 경우 모두 그대로 동작합니다.

---

## 4. 내용 갱신

### 콘텐츠만 고칠 때

`data/content/*.json` 을 직접 고치거나, 새 DB 덤프로 다시 만든 뒤:

```bash
bash scripts/02_build.sh
git add data/content data/web
git commit -m "콘텐츠 갱신"
git push
```

push 하면 Actions 가 자동으로 다시 배포합니다.

### 디자인이나 템플릿을 고칠 때

`build/templates/`, `build/assets/` 를 고치고 위와 같이 빌드·커밋·push 합니다.

### 최신 DB 내용을 반영할 때

`scripts/01_sync_from_server.sh db` 가 운영 DB 를 그대로 받아옵니다. 서버에 파일을
만들지 않고 SSH 표준출력으로 흘려받으며, DB 자격증명은 서버의
`/var/www/html/configs/config.conf` 에서 읽어 씁니다(로컬에 남지 않습니다).

```bash
bash scripts/01_sync_from_server.sh db     # data/db/mepl_current.sql 갱신
bash scripts/02_build.sh                   # 다시 빌드
git add data/content data/web && git commit -m "콘텐츠 갱신" && git push
```

`build/sqlparse.py` 는 `data/db/` 안에서 가장 최근 `.sql` 파일을 자동으로 고르므로
경로를 고칠 필요가 없습니다.

---

## 5. 도메인을 붙이려면 (선택)

`mepl.snu.ac.kr` 같은 기존 도메인을 이 사이트로 향하게 하려면:

1. 저장소 **Settings → Pages → Custom domain** 에 도메인 입력
2. DNS 에 레코드 추가 — 서브도메인이면 `CNAME` 을 `<계정>.github.io` 로
3. **Enforce HTTPS** 체크 (인증서 발급에 몇 분 걸립니다)

도메인 설정을 저장하면 GitHub 가 저장소에 `CNAME` 파일을 만듭니다. 이 파일은 빌드할 때
`site/` 가 새로 만들어지면서 사라지므로, 커스텀 도메인을 쓸 경우
`build/build.py` 의 마지막 `.nojekyll` 생성 부분 옆에 `CNAME` 도 함께 쓰도록
한 줄 추가해야 합니다.

```python
(SITE / "CNAME").write_text("mepl.snu.ac.kr\n", encoding="utf-8")
```

> 학내 도메인은 기관 DNS 관리 권한이 필요합니다. 또한 이 전환은 기존 서버의
> 홈페이지를 대체하는 것이므로, 도메인을 옮기기 전에 연구실 내부 합의가 필요합니다.

---

## 문제가 생기면

| 증상 | 확인할 것 |
|---|---|
| Actions 가 실패 | Actions 탭의 로그. 대개 `check_links.py` 가 끊어진 참조를 잡은 경우 |
| 페이지는 뜨는데 이미지가 안 보임 | `python3 build/check_links.py` 를 로컬에서 실행 |
| 한글이 깨져 보임 | 덤프 인코딩 문제. `python3 build/check_encoding.py` 로 복원율 확인 |
| 404 | Settings → Pages 의 Source 가 **GitHub Actions** 인지 확인 |
| 배포가 반영 안 됨 | 시간당 빌드 10회 한도에 걸렸을 수 있음. 잠시 후 재시도 |
