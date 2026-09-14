"""site/ 안의 내부 링크와 자산 참조가 실제 파일을 가리키는지 검사한다.

GitHub Pages 는 빌드 실패를 알려주지 않고 그냥 404 를 낸다. 올리기 전에
끊어진 참조를 잡아내기 위한 스크립트.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"

REF = re.compile(r'(?:href|src)\s*=\s*["\']([^"\']+)["\']', re.I)
EXTERNAL = ("http://", "https://", "mailto:", "tel:", "data:", "javascript:", "#")


def main() -> None:
    if not SITE.is_dir():
        sys.exit("site/ 가 없습니다. 먼저 python3 build/build.py 를 실행하세요.")

    pages = sorted(SITE.rglob("*.html"))
    broken: list[tuple[Path, str]] = []
    checked = 0

    for page in pages:
        html = page.read_text(encoding="utf-8")
        for ref in REF.findall(html):
            if ref.startswith(EXTERNAL) or not ref.strip():
                continue
            path = unquote(urlparse(ref).path)
            if not path:
                continue
            target = (page.parent / path).resolve()
            if path.endswith("/"):
                target = target / "index.html"
            checked += 1
            if not target.exists():
                broken.append((page.relative_to(SITE), ref))

    print(f"HTML {len(pages)}개, 내부 참조 {checked}개 검사")
    if broken:
        print(f"\n끊어진 참조 {len(broken)}건:")
        for page, ref in broken[:40]:
            print(f"  [{page}] {ref}")
        sys.exit(1)

    # 쓰이지 않는 업로드 파일 보고 (용량 정리에 참고)
    for folder in ("uploads", "editor_upload"):
        d = SITE / folder
        if not d.is_dir():
            continue
        marker = f"{folder}/"
        used: set[str] = set()
        for page in pages:
            for ref in REF.findall(page.read_text(encoding="utf-8")):
                path = unquote(urlparse(ref).path)
                if marker in path:
                    used.add(path.rsplit(marker, 1)[1])
        unused = [f for f in d.iterdir() if f.is_file() and f.name not in used]
        size = sum(f.stat().st_size for f in unused)
        print(f"{folder}: 참조되지 않는 파일 {len(unused)}개 ({size/1e6:.1f} MB)")

    print("\n끊어진 참조 없음")


if __name__ == "__main__":
    main()
