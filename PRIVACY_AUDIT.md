# 공개 범위 · 개인정보 점검 보고서

점검일: 2026-09-14
대상: `https://cshwa.github.io/mepl/` 및 저장소 `github.com/cshwa/mepl` (public)

> 이 사이트는 **public 저장소**에 올라가 있고, 배포된 페이지도 **누구나 열람 가능**합니다.
> 저장소를 private 으로 바꿔도 페이지는 계속 공개됩니다([5장](#5-저장소를-private-으로-바꾸면) 참조).

---

## 1. 요약

구조적 차단(회원 계정·자유게시판·비밀번호 컬럼 제외)은 모두 의도대로 작동합니다.
다만 **게시글 첨부파일 내부**에 제3자 개인정보가 다수 남아 있습니다. 변환 과정에서
본문 텍스트는 걸렀지만 첨부 문서의 *내용*은 검사 대상이 아니었기 때문입니다.

| 구분 | 결과 |
|---|---|
| 차단이 작동한 항목 | 7건 전부 정상 ([2장](#2-정상-차단이-작동한-부분)) |
| 첨부파일 속 제3자 이메일 | **약 180개** ([3-1](#3-1-학술행사-자료집의-참가자-연락처--가장-심각)) |
| 개별 개인 연락처 | 6건 ([3-2](#3-2-개별-개인-연락처)) |
| 초상 정보 | 사진첩 85건, 구성원 사진 30여 장 ([3-3](#3-3-초상-정보)) |
| 저작권 쟁점 | 1건 ([3-4](#3-4-별도-쟁점--저작권)) |

---

## 2. 정상 — 차단이 작동한 부분

| 항목 | 점검 방법 | 결과 |
|---|---|---|
| 회원 계정(`member`) — 아이디·비밀번호·이메일·연락처 | 산출물·저장소 전수 검색 | 없음 |
| 자유게시판(`board_free`) | 〃 | 흔적 없음 |
| 모든 게시판의 `pw` 컬럼 | `data/content/*.json` 검사 | 없음 |
| 구성원 이메일(`member_info.email`) | 〃 | 없음 |
| 제외 대상에 딸린 첨부 | 참조되지 않는 파일은 복사 안 함 | 0개 |
| `data/db/`, `data/raw/` | `git log --all --name-only` | **이력 전체에 한 번도 없음** |
| 주민등록번호 · 계좌번호 · 휴대전화 | HTML 전수 정규식 검사 | 0건 |

### 오탐이었던 것

DOI 번호가 주민등록번호·전화번호 패턴에 걸렸습니다. 모두 정상 값입니다.

```
10.1023/A:1007873525552   → "1007873525552" 로 오인
10.1017/S0025315406012914 → "0253154060"    로 오인
```

---

## 3. 실제로 공개된 개인정보

### 3-1. 학술행사 자료집의 참가자 연락처 — 가장 심각

| 파일 | 게시 위치 | 내용 |
|---|---|---|
| `2nd_XMOD_Handbook.pdf` | 세미나 | **이메일 101개** |
| `IWMO_2017_abstract.pdf` | 세미나 | **이메일 79개** |

도메인 분포를 보면 대부분 타 기관·타 국가 연구자와 학생의 개인 주소입니다.

```
2nd_XMOD_Handbook.pdf : 163.com(14) qq.com(8) zju.edu.cn(7) hhu.edu.cn(6)
                        scsio.ac.cn(5) gmail(4) xmu.edu.cn(4) snu.ac.kr(3) …
IWMO_2017_abstract.pdf: gmail(12) scsio.ac.cn(5) yonsei(4) dfo-mpo.gc.ca(3)
                        snu.ac.kr(3) fio.org.cn(3) jamstec.go.jp(3) korea.kr(2) …
```

합계 **약 180개**가 검색엔진에 수집될 수 있는 상태입니다. **연구실이 공개 동의를
받은 정보가 아니며**, 스팸·피싱에 그대로 쓰일 수 있는 형태입니다.

### 3-2. 개별 개인 연락처

| 값 | 위치 | 성격 |
|---|---|---|
| `dohnkim@gmail.com` | `2.SLCDHKim121113.pptx` | 세미나 발표자 개인 Gmail |
| `boo2427@naver.com` | `2021년 해양수치모델링 연구자 모임 안내.pdf` | 개인 네이버 메일 |
| `bkkhim@pusan.ac.kr` | `2016 춘계학술대회 일정표.xlsx` | 타 기관 소속 |
| `061-659-7146` | `2017 춘계학술대회 일정표.xlsx` | 유선 연락처 |
| `kimyy308@snu.ac.kr` | 공지 2건 본문 | 관리자 문의처로 노출 |
| `cjjang@kordi.re.kr` | `Park2011CSR.pdf` | 논문 교신저자 |

지도교수 연락처(`choyk@snu.ac.kr`, `02-880-6722`, `02-883-0364`)는 공개된 교수
연락처이므로 문제 없다고 보아 그대로 두었습니다.

### 3-3. 초상 정보

- **사진첩 85건** — 연구실 행사·회식·졸업식 단체사진. 재학생·졸업생뿐 아니라
  외부 참석자 얼굴이 포함됩니다.
- **구성원 프로필 사진 30여 장**

원래 동의 범위가 "연구실 홈페이지 게시"였다면, GitHub Pages 재게시가 그 범위
안인지 확인이 필요합니다.

### 3-4. 별도 쟁점 — 저작권

`Park2011CSR.pdf` 는 학술지 게재 논문의 출판사 판본으로 보입니다. 출판사 PDF 를
공개 재배포하는 것은 저작권 문제가 될 수 있습니다. 다른 PDF 들도 같은 관점에서
한 번 볼 필요가 있습니다.

---

## 4. 조치 방법

### 4-1. 첨부파일 제외

`build/sqlparse.py` 에 제외 목록을 두고 다시 빌드하면 **저장소와 사이트 양쪽에서**
사라집니다. 글 자체는 남고 첨부만 빠집니다.

```python
# build/sqlparse.py
EXCLUDE_ATTACHMENTS = {
    "2nd_XMOD_Handbook.pdf",
    "IWMO_2017_abstract.pdf",
}
```

`optimize_media.py` 가 참조되지 않는 파일을 아예 복사하지 않으므로, 제외한 첨부는
`data/web/` 에도 들어가지 않습니다.

### 4-2. 이미 푸시된 파일 지우기

한 번 커밋된 파일은 제외 후에도 **커밋 이력에 남습니다.** 완전히 지우려면 이력을
다시 쓰고 강제 푸시해야 합니다.

```bash
# git-filter-repo 설치 (한 번만)
brew install git-filter-repo

# 해당 파일을 이력 전체에서 제거
git filter-repo --invert-paths \
  --path data/web/uploads/2nd_XMOD_Handbook.pdf \
  --path data/web/uploads/IWMO_2017_abstract.pdf

# 원격 재등록 후 강제 푸시 (filter-repo 가 remote 를 지운다)
git remote add origin git@github.com:cshwa/mepl.git
git push --force origin main
```

> 강제 푸시는 되돌리기 어렵습니다. 실행 전에 저장소 전체를 복사해 두세요.
> GitHub 캐시와 이미 색인된 검색 결과가 사라지는 데에는 시간이 걸립니다.

### 4-3. 범위를 더 넓힐 때

| 목적 | 방법 |
|---|---|
| 게시판 하나를 통째로 빼기 | `EXCLUDE_TABLES` 에 테이블명 추가 |
| 특정 컬럼 빼기 | `EXCLUDE_COLUMNS` 에 추가 |
| 사진첩 전체 빼기 | `EXCLUDE_TABLES` 에 `board_photo` 추가 |
| 구성원 사진만 빼기 | `member_info` 의 `fileName` 을 `EXCLUDE_COLUMNS` 에 추가 |

바꾼 뒤에는 `bash scripts/02_build.sh` 로 다시 빌드하고 커밋·푸시하면 됩니다.

---

## 5. 저장소를 private 으로 바꾸면

**무료 플랜에서는 사이트가 내려갑니다.** GitHub Pages 는 Free 플랜에서 public
저장소만 서비스합니다.

| 플랜 | private 저장소에서 Pages | 배포된 사이트 접근 |
|---|---|---|
| **Free** (현재) | 불가 — 사이트 중단 | — |
| **Pro** | 가능 | **여전히 전체 공개** |
| **Enterprise Cloud** | 가능 | 조직 구성원만 (접근 제어) |

**중요**: private 저장소로 바꿔도 `cshwa.github.io/mepl` 은 누구나 열 수 있습니다.
private 은 *소스와 원본 파일*만 가릴 뿐이며, 배포된 페이지와 그 안의 이미지·첨부는
그대로 공개됩니다. 따라서 **개인정보 보호 목적이라면 private 전환은 해결책이
아닙니다.** 공개하지 않을 것은 애초에 게시 대상에서 빼는 것이 확실합니다.

연구실 구성원만 보게 하려면 GitHub Pages 로는 불가능하고, 인증을 지원하는
호스팅(Cloudflare Access, Netlify 등)이나 학내 서버가 필요합니다.

---

## 6. 점검을 다시 하려면

```bash
# 배포 산출물 전체를 정규식으로 훑기
python3 - <<'PY'
import re, collections
from pathlib import Path
pats = {
 '이메일':       re.compile(r'[\w.+-]+@[\w-]+\.[\w.]{2,}'),
 '휴대전화':     re.compile(r'01[016789][-.\s]?\d{3,4}[-.\s]?\d{4}'),
 '유선전화':     re.compile(r'0(?:2|3[1-3]|4[1-4]|5[1-5]|6[1-4])[-.\s]?\d{3,4}[-.\s]?\d{4}'),
 '주민등록번호': re.compile(r'\b\d{6}[-\s]?[1-4]\d{6}\b'),
}
hits = collections.defaultdict(set)
for f in Path('site').rglob('*.html'):
    t = f.read_text(encoding='utf-8', errors='replace')
    for name, p in pats.items():
        hits[name] |= set(p.findall(t))
for k, v in hits.items():
    print(k, len(v), sorted(v)[:10])
PY

# 첨부 문서 내용까지 훑으려면 pdftotext 필요 (brew install poppler)
```

첨부 안쪽(PDF·Office)까지 보려면 `pdftotext` 와 `zipfile` 로 텍스트를 뽑아 같은
정규식을 돌립니다. 이번 점검에 쓴 방식이 그것입니다.

---

## 7. 권고

**즉시 조치를 권함** — `2nd_XMOD_Handbook.pdf`, `IWMO_2017_abstract.pdf`.
제3자 정보이고 규모가 크며(약 180개), 연구실이 공개 권한을 가진 자료가 아닙니다.

**연구실 판단이 필요함** — 사진첩·구성원 사진의 공개 범위, 3-2 의 개별 연락처,
출판사 PDF 재배포 여부.
