"""MySQL 덤프 -> JSON 변환.

data/db/ 안에서 가장 최근 .sql 파일을 자동으로 고른다. 덤프 종류가 둘이라
처리 방식이 조금 다르다.

- mysqldump --default-character-set=binary 로 뜬 것 (권장)
  값 앞에 `_binary ` 가 붙고 한글은 정상 UTF-8 이다. 인코딩 손질이 필요 없다.

- 2019년 백업처럼 latin1 테이블을 그냥 뜬 것
  한글이 이중 인코딩(모지바케)되어 있다. demojibake() 가 이를 되돌린다.

어느 쪽인지는 파일에 한글이 직접 들어 있는지로 자동 판별한다.

공개 대상이 아닌 테이블과 컬럼은 아래 설정에서 걸러진다.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_DIR = ROOT / "data" / "db"
OUT = ROOT / "data" / "content"


def latest_dump() -> Path:
    """data/db 에서 가장 최근에 받은 .sql 파일."""
    dumps = sorted(DB_DIR.glob("*.sql"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not dumps:
        sys.exit(f"덤프가 없습니다: {DB_DIR}\n"
                 "bash scripts/01_sync_from_server.sh db 를 실행하세요.")
    return dumps[0]


DUMP = latest_dump()

# ---------------------------------------------------------------------------
# 공개 범위 설정
#
# 무료 GitHub Pages 는 public 저장소에서만 동작하므로, 여기서 제외한 내용은
# 저장소에도 남지 않는다. 범위를 넓히려면 EXCLUDE_TABLES 에서 빼면 된다.
# ---------------------------------------------------------------------------

# 통째로 제외할 테이블
EXCLUDE_TABLES = {
    "member",      # 로그인 계정: 아이디/비밀번호/이메일/연락처
    "board_free",  # 자유게시판: 비밀글 기능이 있어 공개 부적합
}

# 테이블별로 떨어내는 컬럼
EXCLUDE_COLUMNS = {
    "*": {"pw"},                 # 모든 게시판의 글 비밀번호
    "member_info": {"email"},    # 구성원 개인 이메일
}

# DB 값 대신 쓸 값. (테이블, idx) -> {컬럼: 값}
#
# 서버 DB 는 건드리지 않으므로, 사이트에서만 바꿔 쓸 내용을 여기에 적는다.
# 참조하는 파일은 data/raw/web/uploads/ 에 같은 이름으로 놓아 두어야 한다.
FIELD_OVERRIDES: dict[tuple[str, str], dict[str, str]] = {
    # 지도교수 사진 교체 (2026-09 요청)
    ("professor_info", "9"): {
        "fileName": "4ccz619ze76zb81z1c4zd1fz527z243zc6bz6f3z2f.jpg",
        "tmpFileName": "조양기 교수님.jpg",
    },

    # 2022-12-21 박사 졸업자 4명.
    # 운영 DB 의 member_info.type 이 아직 '박사과정'으로 남아 있다. 학위논문
    # 게시판(study_thesis)에 졸업 발표 기록과 논문 제목이 있어 그 값으로 채운다.
    ("member_info", "6"): {       # 양희원
        "type": "졸업생",
        "doctor_title": "A study seasonality of ocean circulation and mechanisms "
                        "affecting its change in the Amundsen Sea, West Antarctica",
    },
    ("member_info", "9"): {       # 조은별
        "type": "졸업생",
        "doctor_title": "Spatiotemporal variability of the horizontal salinity gradient "
                        "and exchange flow over spring-neap tidal cycle in the "
                        "Sumjin River estuary",
    },
    ("member_info", "26"): {      # 정지훈
        "type": "졸업생",
        "doctor_title": "Oceanic response to changes in wind and surface heating off "
                        "the southern coast of the Korean Peninsula",
    },
    ("member_info", "29"): {      # 이승태
        "type": "졸업생",
        "doctor_title": "Numerical experiment of the material spreading through mode "
                        "waters and intermediate water in the North Pacific",
    },
}

# 운영 DB 에 아예 없는 항목을 사이트에만 덧붙인다.
# (테이블 -> 행 목록). idx 는 기존 값과 겹치지 않게 잡는다.
EXTRA_ROWS: dict[str, list[dict]] = {
    "member_info": [
        # 2022-06-14 박사 졸업. 학위논문 게시판(study_thesis)에 졸업 발표 기록과
        # 논문 제목이 있으나 구성원 명단에는 등록되지 않은 상태였다.
        {
            "idx": "34",
            "name": "정광욱",
            "type": "졸업생",
            "title": "",
            "master_title": "",
            "doctor_title": "A study on the earth science data generation by the "
                            "numerical modeling and machine learning on the "
                            "cloud computing",
            "fileName": "",
            "tmpFileName": "",
            "signDate": "2022-06-14 00:00:00",
        },
        # 2026-09-15 합류. IUEM(브레스트) 석사 과정을 마치고 박사 입학 예정인
        # 인턴. 운영 DB 에는 '인턴' 구분 자체가 없어 여기서 덧붙인다.
        {
            "idx": "35",
            "name": "로르 로테 (Laure Lauté)",
            "type": "인턴",
            "title": "박사 입학예정",
            "master_title": "IUEM (European Institute for Marine Studies)",
            "doctor_title": "",
            "fileName": "laure_laute.jpg",
            "tmpFileName": "Laure_photo.jpeg",
            "signDate": "2026-09-15 00:00:00",
        },
    ],
}

# 게시판 성격 테이블(제목/작성자/본문/첨부 공통 구조)
BOARD_TABLES = {
    "board_notice", "board_photo", "board_class", "board_equ",
    "study_thesis", "study_conference", "study_seminar",
}


# ---------------------------------------------------------------------------
# 인코딩 복원
# ---------------------------------------------------------------------------

# 덤프를 뜰 때 cp1252 에 정의되지 않은 바이트(0x81/0x8D/0x8F/0x90/0x9D)가
# 유실되어 자동 복원이 불가능한 값들. 잘린 음절의 후보가 여럿이라 추측하면
# 사람 이름을 틀리게 적게 되므로, 확인된 값을 여기에 직접 적어 넣는다.
#
#   "김창�": "김창식",
#
# 비워 두면 해당 글자는 물음표(U+FFFD)로 표시되고 빌드 로그에 목록이 뜬다.
MANUAL_FIXES: dict[str, str] = {}

# 자동 복원에 실패해 부분 복원된 값 (빌드 후 보고용)
LOSSY: list[str] = []


def demojibake(s: str) -> str:
    """이중 인코딩된 UTF-8 문자열을 원래 문자로 되돌린다.

    되돌릴 수 없는 문자가 섞여 있으면(원래 정상 문자열이면) 입력을 그대로 둔다.
    바이트가 유실된 값은 복원 가능한 부분까지만 살리고 나머지는 U+FFFD 로 남긴다.
    """
    out = bytearray()
    for ch in s:
        for enc in ("cp1252", "latin-1"):
            try:
                out += ch.encode(enc)
                break
            except UnicodeEncodeError:
                continue
        else:
            return s

    try:
        return out.decode("utf-8")
    except UnicodeDecodeError:
        partial = out.decode("utf-8", errors="replace")
        if partial not in LOSSY:
            LOSSY.append(partial)
        return MANUAL_FIXES.get(partial, partial)


# ---------------------------------------------------------------------------
# 덤프 파싱
# ---------------------------------------------------------------------------

_UNESCAPE = {
    "0": "\0", "b": "\b", "n": "\n", "r": "\r", "t": "\t",
    "Z": "\x1a", "\\": "\\", "'": "'", '"': '"', "%": "\\%", "_": "\\_",
}


def _split_values(blob: str) -> list[list[str | None]]:
    """`INSERT ... VALUES ` 뒤쪽 문자열을 행 단위 값 리스트로 쪼갠다.

    문자열 리터럴 안의 괄호/쉼표/이스케이프를 고려한 수동 스캐너.
    """
    rows: list[list[str | None]] = []
    row: list[str | None] = []
    buf: list[str] = []
    in_str = False
    in_row = False
    quoted = False  # 현재 값이 따옴표 문자열이었는지 (NULL 구분용)
    i, n = 0, len(blob)

    while i < n:
        c = blob[i]

        if in_str:
            if c == "\\" and i + 1 < n:
                buf.append(_UNESCAPE.get(blob[i + 1], blob[i + 1]))
                i += 2
                continue
            if c == "'":
                # '' 는 작은따옴표 이스케이프
                if i + 1 < n and blob[i + 1] == "'":
                    buf.append("'")
                    i += 2
                    continue
                in_str = False
                i += 1
                continue
            buf.append(c)
            i += 1
            continue

        if not in_row:
            if c == "(":
                in_row, row, buf, quoted = True, [], [], False
            i += 1
            continue

        # --default-character-set=binary 로 뜬 덤프는 값 앞에 _binary 가 붙는다
        if c == "_" and blob.startswith("_binary ", i):
            i += len("_binary ")
            continue

        if c == "'":
            in_str, quoted = True, True
            i += 1
            continue
        if c == ",":
            val = "".join(buf).strip()
            row.append(None if (not quoted and val.upper() == "NULL") else val)
            buf, quoted = [], False
            i += 1
            continue
        if c == ")":
            val = "".join(buf).strip()
            row.append(None if (not quoted and val.upper() == "NULL") else val)
            rows.append(row)
            in_row = False
            i += 1
            continue

        buf.append(c)
        i += 1

    return rows


HANGUL = re.compile(r"[가-힣]")


def needs_demojibake(text: str) -> bool:
    """덤프가 이중 인코딩 상태인지 판별.

    한글이 직접 들어 있으면 정상 덤프이므로 손대지 않는다.
    """
    return not HANGUL.search(text)


def parse(dump_path: Path = DUMP) -> dict[str, list[dict]]:
    """덤프 전체를 {테이블명: [행 dict, ...]} 로 변환한다."""
    text = dump_path.read_text(encoding="utf-8")
    fix = demojibake if needs_demojibake(text) else (lambda s: s)

    schemas: dict[str, list[str]] = {}
    for m in re.finditer(r"CREATE TABLE `(\w+)` \((.*?)\n\) ", text, re.S):
        cols = re.findall(r"^\s*`(\w+)`\s+[a-z]", m.group(2), re.M)
        schemas[m.group(1)] = cols

    tables: dict[str, list[dict]] = {}
    for m in re.finditer(r"INSERT INTO `(\w+)` VALUES (.*?);\n", text, re.S):
        name = m.group(1)
        if name in EXCLUDE_TABLES or name not in schemas:
            continue

        cols = schemas[name]
        drop = EXCLUDE_COLUMNS.get("*", set()) | EXCLUDE_COLUMNS.get(name, set())

        rows = tables.setdefault(name, [])
        for values in _split_values(m.group(2)):
            if len(values) != len(cols):
                continue  # 스키마와 어긋나는 행은 버린다
            row = {
                col: (fix(v) if isinstance(v, str) else v)
                for col, v in zip(cols, values)
                if col not in drop
            }
            override = FIELD_OVERRIDES.get((name, str(row.get("idx"))))
            if override:
                row.update(override)
            rows.append(row)

    # DB 에 없는 항목 덧붙이기
    for table, extras in EXTRA_ROWS.items():
        if table in EXCLUDE_TABLES:
            continue
        rows = tables.setdefault(table, [])
        existing = {str(r.get("idx")) for r in rows}
        for extra in extras:
            if str(extra.get("idx")) not in existing:
                rows.append(dict(extra))

    return tables


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    print(f"덤프: {DUMP.name}")
    tables = parse()

    for name, rows in sorted(tables.items()):
        # 게시판류는 최신 글이 위로 오도록 정렬
        if name in BOARD_TABLES:
            rows.sort(key=lambda r: (r.get("signDate") or "", int(r.get("idx") or 0)),
                      reverse=True)
        (OUT / f"{name}.json").write_text(
            json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8"
        )
        print(f"{name:18s} {len(rows):5d} 행")

    skipped = ", ".join(sorted(EXCLUDE_TABLES))
    print(f"\n제외한 테이블: {skipped}")
    print(f"출력 위치: {OUT}")

    if LOSSY:
        print(f"\n덤프에서 바이트가 유실되어 부분 복원된 값 {len(LOSSY)}건 "
              f"— sqlparse.py 의 MANUAL_FIXES 에 정확한 값을 적어 주세요:")
        for v in LOSSY:
            print(f'  "{v}": "",')


if __name__ == "__main__":
    main()
