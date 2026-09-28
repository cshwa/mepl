"""data/content/*.json -> site/ 정적 HTML 생성.

원본 홈페이지는 PHP(Smarty) + MySQL 로 돌아가지만 GitHub Pages 는 정적 파일만
서비스한다. 그래서 DB 내용을 미리 JSON 으로 뽑아 두고(build/sqlparse.py),
여기서 모든 페이지를 미리 만들어 둔다.

메뉴 구성과 로고는 원본 홈페이지(mepl.snu.ac.kr)에서 가져왔고, 글꼴·배경·패널은
새로 짰다.
모든 링크는 상대경로로 만든다. 사용자/조직 페이지(https://<id>.github.io/)와
프로젝트 페이지(https://<id>.github.io/<repo>/) 어디에 올려도 그대로 동작한다.
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote, urlparse

from jinja2 import Environment, FileSystemLoader, select_autoescape

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sanitize import sanitize  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "data" / "content"
WEB = ROOT / "data" / "web"
ASSETS = Path(__file__).resolve().parent / "assets"
TEMPLATES = Path(__file__).resolve().parent / "templates"
SITE = ROOT / "site"

SITE_TITLE = "해양환경예측연구실"
SITE_SUBTITLE = "Marine Environmental Prediction Laboratory"
SITE_SUBTITLE_SHORT = "Marine Environmental Prediction Lab."
SITE_ORG = "서울대학교 지구환경과학부"

# 메인 페이지 상자에 들어가는 모델 예보 애니메이션.
# 원본 홈페이지 메인의 .img_wrap / .img_wrap2 에 해당한다.
#
# 실제 영상은 data/web/model/<지역>/<yyyyMM>/ 에 둔다. 매달 새 yyyyMM 폴더만
# 올리면 되고 여기 코드는 건드릴 필요가 없다 — collect_animations() 가 지역마다
# 가장 최근 폴더를 골라 쓴다. 과거 폴더도 site/ 로 그대로 복사되므로 URL 로는
# 계속 열람할 수 있다(어느 페이지에서도 링크하지는 않는다).
#
# 파일명 규칙:  <변수>_V<산출월>_<멤버>_<시작>-<끝>_r<해상도>_<코덱>.<확장자>
#   월평균 → 시작/끝이 6자리(yyyyMM)    예) temp_V202609_ens5_202609-202612_r150_av1444.mp4
#   일별   → 시작/끝이 8자리(yyyyMMdd)  예) temp_V202609_ens5_20260901-20261230_r150_av1444.mp4
MODEL_DIR = "model"

MODEL_REGIONS = [
    {"key": "kor", "title": "우리나라 주변해 예측",
     "note": "북서태평양 1/20° ROMS 모델 예보 결과의 우리나라 주변해 확대 그림입니다."},
    {"key": "nwp", "title": "북서태평양 예측",
     "note": "북서태평양 1/20° ROMS 모델 예보 결과입니다."},
]

# 카드에 놓는 순서
MODEL_VARS = [("temp", "수온", "Temperature"),
              ("salt", "염분", "Salinity"),
              ("curr", "해류", "Currents")]

# 페이지에 내보낼 코덱. 목록 순서대로 <source> 가 생성된다.
#
# h264 하나만 쓴다. AV1(4:4:4)은 용량이 38~68% 로 작고 색차도 낫지만, 사파리
# (26.5 확인)에서 쓸 수가 없다.
#
#   - type="video/mp4; codecs=..." 를 붙이면 사파리가 따옴표 유무와 상관없이
#     재생 불가로 판정해, AV1 과 h264 두 <source> 가 모두 탈락하고 아무것도
#     재생되지 않는다.
#   - type 을 떼면 사파리는 첫 <source>(AV1)를 받아 보고 디코딩에 실패한 뒤
#     다음 <source> 로 넘어가지 않고 그대로 포기한다. 표준 폴백이 동작하지
#     않는다.
#   - h264 를 앞에 두면 사파리는 살지만 크롬도 h264 를 집으므로 AV1 은 어차피
#     쓰이지 않는다.
#
# 결국 선언적 마크업으로는 AV1 을 살릴 수 없다. canPlayType 으로 분기하는
# 스크립트를 넣으면 가능하지만, 그만한 값어치가 없다고 보고 단순한 쪽을 택했다.
# AV1 파일 자체는 저장소에 남아 있으므로 되살리려면 목록에 다시 넣으면 된다.
MODEL_CODECS = ["h264"]   # h264 High(4:2:0)

# 일별 영상의 프레임률. 라이트박스가 재생 위치를 날짜로 환산할 때 쓴다
# (프레임 수 = duration x fps 로 역산). 인코딩 설정과 반드시 일치해야 한다.
MODEL_DAILY_FPS = 3


# ---------------------------------------------------------------------------
# 게시판 정의 — 원본 홈페이지의 메뉴 구성을 그대로 따른다
# ---------------------------------------------------------------------------

@dataclass
class Board:
    key: str                 # URL 조각
    table: str               # data/content 의 파일명
    title: str
    group: str               # 상단 메뉴 그룹 키
    layout: str = "list"     # list | gallery
    blurb: str = ""
    rows: list[dict] = field(default_factory=list)


BOARDS = [
    # 연구활동
    Board("thesis", "study_thesis", "발표논문", "study",
          blurb="연구실에서 발표한 논문입니다."),
    Board("conference", "study_conference", "학회발표 및 교육", "study",
          blurb="국내외 학회 발표와 교육 활동입니다."),
    Board("seminar", "study_seminar", "세미나", "study",
          blurb="연구실 세미나 자료입니다."),
    # 게시판
    Board("notice", "board_notice", "공지사항", "board",
          blurb="연구실 공지와 알림입니다."),
    Board("class", "board_class", "수업", "board",
          blurb="강의 및 강좌 자료입니다."),
    Board("archive", "board_member", "회원게시판", "board",
          blurb="구성원 게시판의 보존 기록입니다."),
    Board("photo", "board_photo", "사진첩", "board", layout="gallery",
          blurb="연구실 활동 사진입니다."),
    # 장비
    Board("equipment", "board_equ", "장비", "equ",
          blurb="연구실 보유 장비입니다."),
]

# 상단 메뉴 그룹 — 원본 홈페이지의 mainmenu01~05 구성을 그대로 따른다
MENU_GROUPS = [
    {"key": "intro",  "title": "연구실소개"},
    {"key": "member", "title": "구성원소개"},
    {"key": "study",  "title": "연구활동"},
    {"key": "board",  "title": "게시판"},
    {"key": "equ",    "title": "장비"},
]

# 게시판이 아닌 고정 페이지
STATIC_PAGES = [
    {"group": "intro",  "href": "intro/mep.html",            "title": "해양물리란?"},
    {"group": "intro",  "href": "intro/lab.html",            "title": "해양환경예측연구실"},
    {"group": "member", "href": "members/professor.html",    "title": "교수님 소개"},
    {"group": "member", "href": "members/people.html",       "title": "연구실원"},
    {"group": "member", "href": "members/alumni.html",       "title": "졸업생"},
]

# 재학·재직 구성원 표시 순서 (졸업생은 별도 페이지)
CURRENT_ORDER = ["박사 후 과정", "박사과정", "석사과정", "인턴", "행정직원"]
ALUMNI_TYPE = "졸업생"


# ---------------------------------------------------------------------------
# 콘텐츠 손질
# ---------------------------------------------------------------------------

_ASSET_REF = re.compile(r"""(src|href)\s*=\s*(["'])/?(uploads|editor_upload)/""", re.I)
_HTML_REF = re.compile(r'(?:href|src)\s*=\s*["\']([^"\']+)["\']', re.I)

# 값이 비어 있음을 뜻하도록 관리자가 넣어 둔 자리표시자들
PLACEHOLDERS = {"", "-", "--", ".", "..", "없음", "&nbsp;"}


def clean_html(html: str | None, depth: int) -> str:
    """본문 HTML 을 정리하고 자산 경로를 상대경로로 바꾼다.

    depth 는 현재 페이지가 site/ 루트로부터 몇 단계 아래인지를 뜻한다.
    """
    out = sanitize(html)
    if not out:
        return ""
    prefix = "../" * depth
    return _ASSET_REF.sub(
        lambda m: f"{m.group(1)}={m.group(2)}{prefix}{m.group(3)}/", out
    )


def excerpt(html: str | None, limit: int = 110) -> str:
    """목록에 쓸 한 줄 요약."""
    if not html:
        return ""
    text = re.sub(r"<[^>]+>", " ", sanitize(html))
    text = (text.replace("&nbsp;", " ").replace("&amp;", "&")
                .replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"'))
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit] + ("…" if len(text) > limit else "")


def fmt_date(value: str | None) -> str:
    if not value:
        return ""
    try:
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S").strftime("%Y.%m.%d")
    except ValueError:
        return value[:10].replace("-", ".")


IMAGE_SUFFIX = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".tif", ".tiff"}


def attachment(row: dict, depth: int) -> dict | None:
    """첨부파일 정보. fileName 은 저장된 이름, tmpFileName 은 원래 이름."""
    name = (row.get("fileName") or "").strip()
    if not name:
        return None
    path = WEB / "uploads" / name
    if not path.exists():
        return None
    label = (row.get("tmpFileName") or "").strip() or name
    return {
        "url": "../" * depth + f"uploads/{name}",
        "label": label,
        "is_image": Path(name).suffix.lower() in IMAGE_SUFFIX,
        "size_kb": round(path.stat().st_size / 1024),
    }


def _clean_field(value: str | None) -> str | None:
    v = (value or "").replace("&nbsp;", " ").strip()
    return None if v in PLACEHOLDERS else v


def normalize_member(row: dict) -> dict:
    """구성원 행 손질.

    자리표시자('-' 등)를 지우고, 대표 제목과 학위논문 제목이 같으면 한 번만 남긴다.
    """
    out = dict(row)
    title = _clean_field(row.get("title"))
    master = _clean_field(row.get("master_title"))
    doctor = _clean_field(row.get("doctor_title"))

    if title and title in {master, doctor}:
        title = None

    out["title"] = title
    out["master_title"] = master
    out["doctor_title"] = doctor
    out["att"] = attachment(row, 1)
    return out


def copy_referenced_assets() -> int:
    """생성된 HTML 이 실제로 가리키는 업로드 파일만 site/ 로 복사한다."""
    wanted: dict[str, set[str]] = {"uploads": set(), "editor_upload": set()}
    for page in SITE.rglob("*.html"):
        for ref in _HTML_REF.findall(page.read_text(encoding="utf-8")):
            path = unquote(urlparse(ref).path)
            for folder in wanted:
                marker = f"{folder}/"
                if marker in path:
                    wanted[folder].add(path.rsplit(marker, 1)[1])

    copied = 0
    for folder, names in wanted.items():
        src_dir = WEB / folder
        if not src_dir.is_dir() or not names:
            continue
        dst_dir = SITE / folder
        dst_dir.mkdir(parents=True, exist_ok=True)
        for name in sorted(names):
            src = src_dir / name
            if src.is_file():
                shutil.copy2(src, dst_dir / name)
                copied += 1
    return copied


MEDIA_RE = re.compile(
    r"^(?P<var>[a-z]+)_V(?P<ver>\d{6})_(?P<mem>[A-Za-z0-9]+)_"
    r"(?P<start>\d{6}|\d{8})-(?P<end>\d{6}|\d{8})"
    r"_r(?P<res>\d+)_(?P<codec>[A-Za-z0-9]+)\.(?P<ext>mp4|webm)$"
)


def _iso(stamp: str) -> str:
    """yyyyMMdd → 'yyyy-MM-dd', yyyyMM → 'yyyy-MM'."""
    if len(stamp) == 8:
        return f"{stamp[:4]}-{stamp[4:6]}-{stamp[6:]}"
    return f"{stamp[:4]}-{stamp[4:]}"


def _scan_month(folder: Path) -> dict[tuple[str, str], dict]:
    """한 yyyyMM 폴더를 훑어 (변수, 종류) 별로 코덱 목록을 모은다."""
    found: dict[tuple[str, str], dict] = {}
    for f in sorted(folder.iterdir()):
        m = MEDIA_RE.match(f.name)
        if not m:
            continue
        kind = "daily" if len(m["start"]) == 8 else "monthly"
        entry = found.setdefault((m["var"], kind),
                                 {"start": m["start"], "end": m["end"], "codecs": {}})
        entry["codecs"][m["codec"]] = f.name
    return found


def _sources(folder_url: str, entry: dict) -> list[dict]:
    """MODEL_CODECS 우선순위대로 <source> 목록을 만든다."""
    return [{"url": f"{folder_url}/{entry['codecs'][codec]}"}
            for codec in MODEL_CODECS if codec in entry["codecs"]]


LFS_POINTER = b"version https://git-lfs."


def lfs_pointers(folder: Path) -> list[Path]:
    """Git LFS 포인터인 채로 남아 있는 파일을 찾는다.

    .gitattributes 가 *.mp4 를 LFS 로 잡고 있어, git-lfs 가 없는 환경에서
    체크아웃하면 실제 영상 대신 130바이트짜리 텍스트가 들어온다. 그대로
    배포하면 페이지도 뜨고 check_links 도 통과하는데 영상만 재생되지 않아
    원인을 찾기 어렵다. 빌드 단계에서 끊는다.
    """
    bad = []
    for f in sorted(folder.rglob("*")):
        if not f.is_file() or f.stat().st_size > 1024:
            continue
        try:
            if f.read_bytes()[:24].startswith(LFS_POINTER):
                bad.append(f)
        except OSError:
            continue
    return bad


def collect_animations() -> list[dict]:
    """data/web/model 을 훑어 지역마다 가장 최근 산출월의 영상 목록을 만든다.

    카드에는 월평균을, 확대 보기(라이트박스)에는 일별 영상을 쓴다. 월평균이
    없는 변수는 카드 자체를 만들지 않고, 일별만 없으면 확대 버튼만 빠진다.
    """
    blocks = []
    for region in MODEL_REGIONS:
        region_dir = WEB / MODEL_DIR / region["key"]
        if not region_dir.is_dir():
            continue
        months = sorted(d.name for d in region_dir.iterdir()
                        if d.is_dir() and re.fullmatch(r"\d{6}", d.name))
        if not months:
            continue
        month = months[-1]
        found = _scan_month(region_dir / month)
        folder_url = f"{MODEL_DIR}/{region['key']}/{month}"

        items, daily_range = [], None
        for var, label, en in MODEL_VARS:
            monthly = found.get((var, "monthly"))
            if not monthly:
                continue
            item = {"label": label, "en": en,
                    "sources": _sources(folder_url, monthly)}
            daily = found.get((var, "daily"))
            if daily:
                item["daily"] = {
                    "sources": _sources(folder_url, daily),
                    "start": _iso(daily["start"]),
                    "end": _iso(daily["end"]),
                    "fps": MODEL_DAILY_FPS,
                }
                daily_range = (_iso(daily["start"]), _iso(daily["end"]))
            items.append(item)

        if not items:
            continue
        blocks.append({
            "title": region["title"],
            "note": region["note"],
            "run": f"{month[:4]}년 {int(month[4:])}월 산출",
            "daily_range": daily_range,
            "items": items,
        })
    return blocks


def load(table: str) -> list[dict]:
    path = CONTENT / f"{table}.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def build_nav() -> list[dict]:
    """원본 메뉴 구성대로 상단 메뉴를 만든다."""
    nav = []
    for g in MENU_GROUPS:
        items = [{"title": p["title"], "href": p["href"]}
                 for p in STATIC_PAGES if p["group"] == g["key"]]
        items += [{"title": b.title, "href": f"board/{b.key}/"}
                  for b in BOARDS if b.group == g["key"] and b.rows]
        if items:
            nav.append({**g, "items": items})
    return nav


# ---------------------------------------------------------------------------
# 생성
# ---------------------------------------------------------------------------

def main() -> None:
    if not CONTENT.is_dir() or not any(CONTENT.glob("*.json")):
        sys.exit("data/content 가 비어 있습니다. 먼저 python3 build/sqlparse.py 를 실행하세요.")

    env = Environment(
        loader=FileSystemLoader(TEMPLATES),
        autoescape=select_autoescape(["html"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters["fmt_date"] = fmt_date
    env.filters["excerpt"] = excerpt

    for b in BOARDS:
        b.rows = load(b.table)
    by_key = {b.key: b for b in BOARDS}

    nav = build_nav()
    group_title_of = {g["key"]: g["title"] for g in MENU_GROUPS}
    base = {
        "site_title": SITE_TITLE,
        "site_subtitle": SITE_SUBTITLE,
        "site_subtitle_short": SITE_SUBTITLE_SHORT,
        "site_org": SITE_ORG,
        "nav": nav,
        "built_at": datetime.now().strftime("%Y-%m-%d"),
        "sitelinks": load("sitelink"),
    }

    if SITE.exists():
        shutil.rmtree(SITE)
    SITE.mkdir(parents=True)

    def render(template: str, out_rel: str, group: str | None = None, **ctx) -> None:
        depth = out_rel.count("/")
        path = SITE / out_rel
        path.parent.mkdir(parents=True, exist_ok=True)
        html = env.get_template(template).render(
            **base, depth=depth, root="../" * depth,
            active=group, group_title=group_title_of.get(group or ""), **ctx
        )
        path.write_text(html, encoding="utf-8")

    pages = 0

    # --- 메인 -------------------------------------------------------------
    intro_lab = (load("intro_lab") or [{}])[0]
    notices = by_key["notice"].rows[:5]
    photos = [r for r in by_key["photo"].rows if attachment(r, 0)][:6]
    render("index.html.j2", "index.html",
           animations=collect_animations(),
           intro=clean_html(intro_lab.get("content"), 0),
           intro_image=attachment(intro_lab, 0),
           notices=[{**r, "att": attachment(r, 0)} for r in notices],
           photos=[{**r, "att": attachment(r, 0)} for r in photos])
    pages += 1

    # --- 소개 -------------------------------------------------------------
    for key, table, title in (("mep", "intro_mep", "해양물리란?"),
                              ("lab", "intro_lab", "해양환경예측연구실")):
        row = (load(table) or [{}])[0]
        render("page.html.j2", f"intro/{key}.html", group="intro",
               title=title,
               body=clean_html(row.get("content"), 1),
               image=attachment(row, 1))
        pages += 1

    # --- 구성원 -----------------------------------------------------------
    prof = (load("professor_info") or [{}])[0]
    render("professor.html.j2", "members/professor.html", group="member",
           title="교수님 소개", prof=prof,
           body=clean_html(prof.get("content"), 1),
           photo=attachment(prof, 1))
    pages += 1

    people = [normalize_member(r) for r in load("member_info")]

    current = []
    for t in CURRENT_ORDER:
        members = [r for r in people if r.get("type") == t]
        if members:
            current.append({"type": t, "members": members})
    others = [r for r in people
              if r.get("type") not in CURRENT_ORDER and r.get("type") != ALUMNI_TYPE]
    if others:
        current.append({"type": "기타", "members": others})
    render("people.html.j2", "members/people.html", group="member",
           title="연구실원", groups=current)
    pages += 1

    alumni = [r for r in people if r.get("type") == ALUMNI_TYPE]
    render("people.html.j2", "members/alumni.html", group="member",
           title="졸업생", groups=[{"type": ALUMNI_TYPE, "members": alumni}] if alumni else [])
    pages += 1

    # --- 게시판 -----------------------------------------------------------
    for b in BOARDS:
        if not b.rows:
            continue
        items = [{**r, "att": attachment(r, 2), "href": f"{r['idx']}.html"}
                 for r in b.rows]
        tpl = "gallery.html.j2" if b.layout == "gallery" else "board_list.html.j2"
        render(tpl, f"board/{b.key}/index.html", group=b.group,
               title=b.title, blurb=b.blurb, items=items)
        pages += 1

        for r in b.rows:
            render("board_post.html.j2", f"board/{b.key}/{r['idx']}.html", group=b.group,
                   title=b.title, board_key=b.key, post=r,
                   body=clean_html(r.get("content"), 2),
                   att=attachment(r, 2))
            pages += 1

    # --- 링크 -------------------------------------------------------------
    render("links.html.j2", "links.html", title="관련 사이트", links=load("sitelink"))
    pages += 1

    # --- 정적 자산 --------------------------------------------------------
    shutil.copytree(ASSETS, SITE / "assets")

    # 업로드 파일은 '실제로 참조된 것만' 복사한다. 제외한 테이블(자유게시판 등)에
    # 딸린 첨부가 URL 로 노출되지 않도록 하기 위함이다.
    copied = copy_referenced_assets()

    # 모델 예보 영상. 최신 산출월만 페이지에서 링크하지만, 과거 폴더도 그대로
    # 복사해 URL 로는 계속 열람할 수 있게 한다(연구활동 탭에서 쓸 예정).
    model_src = WEB / MODEL_DIR
    if model_src.is_dir():
        pointers = lfs_pointers(model_src)
        if pointers:
            rel = [str(f.relative_to(ROOT)) for f in pointers]
            sys.exit(
                f"Git LFS 포인터가 {len(rel)}개 있습니다 — 실제 영상이 아닙니다.\n"
                + "\n".join(f"  {r}" for r in rel[:10])
                + (f"\n  ... 외 {len(rel)-10}개" if len(rel) > 10 else "")
                + "\n\n로컬이라면  git lfs install && git lfs pull\n"
                  "Vercel 이라면 Project Settings → Git → Git LFS 를 켜고 재배포하세요.\n"
                  "자세한 내용은 DEPLOY.md 의 「Git LFS — 배포 전 반드시 확인」 참조."
            )
        shutil.copytree(model_src, SITE / MODEL_DIR)
        n = sum(1 for _ in (SITE / MODEL_DIR).rglob("*") if _.is_file())
        mb = sum(f.stat().st_size for f in (SITE / MODEL_DIR).rglob("*") if f.is_file()) / 1e6
        print(f"모델 영상 {n}개 복사 ({mb:.1f} MB)")

    # GitHub Pages 가 Jekyll 로 다시 처리하지 않도록
    (SITE / ".nojekyll").write_text("", encoding="utf-8")

    total = sum(f.stat().st_size for f in SITE.rglob("*") if f.is_file())
    print(f"페이지 {pages}개, 첨부 {copied}개 생성")
    print(f"사이트 용량 {total/1e6:.1f} MB  ({SITE})")


if __name__ == "__main__":
    main()
