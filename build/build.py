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
ANIMATIONS = [
    {
        "title": "황해·동중국해 예측",
        "dir": "tmpData/gifs",
        "note": "황해·동중국해 영역 ROMS 모델 예보 결과입니다. "
                "마지막 산출은 2025년 7월입니다.",
        "items": [("temperature.gif", "수온", "Temperature"),
                  ("salinity.gif", "염분", "Salinity"),
                  ("currents.gif", "해류", "Currents")],
    },
    {
        "title": "북서태평양 예측",
        "dir": "tmpData/NWP/gifs",
        "note": "북서태평양 1/10° ROMS 모델 예보 결과입니다. "
                "마지막 산출은 2025년 4월입니다.",
        "items": [("temperature.gif", "수온", "Temperature"),
                  ("salinity.gif", "염분", "Salinity"),
                  ("currents.gif", "해류", "Currents")],
    },
]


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


def collect_animations() -> list[dict]:
    """실제로 존재하는 애니메이션 GIF 만 모아 메인 페이지용 목록을 만든다."""
    blocks = []
    for spec in ANIMATIONS:
        items = []
        for filename, label, en in spec["items"]:
            if (WEB / spec["dir"] / filename).is_file():
                items.append({"url": f"{spec['dir']}/{filename}", "label": label, "en": en})
        if items:
            blocks.append({"title": spec["title"], "note": spec["note"], "items": items})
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

    # 메인 페이지 애니메이션 GIF
    anim_src = WEB / "tmpData"
    if anim_src.is_dir():
        shutil.copytree(anim_src, SITE / "tmpData")

    # GitHub Pages 가 Jekyll 로 다시 처리하지 않도록
    (SITE / ".nojekyll").write_text("", encoding="utf-8")

    total = sum(f.stat().st_size for f in SITE.rglob("*") if f.is_file())
    print(f"페이지 {pages}개, 첨부 {copied}개 생성")
    print(f"사이트 용량 {total/1e6:.1f} MB  ({SITE})")


if __name__ == "__main__":
    main()
