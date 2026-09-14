"""업로드 파일 최적화.

data/raw/web/{uploads,editor_upload} (서버 원본) -> data/web/... (저장소에 커밋)

두 가지 일을 한다.

1. 공개 대상 추리기
   data/content/*.json 이 실제로 참조하는 파일만 가져온다. sqlparse.py 에서
   제외한 테이블(회원 계정, 자유게시판)에 딸린 첨부가 저장소에 섞여 들어가
   URL 로 노출되는 일을 막기 위함이다. 무료 GitHub Pages 는 public 저장소에서만
   동작하므로, 커밋되는 순간 공개된다는 점이 중요하다.

2. 용량 줄이기
   원본 업로드가 239 MB 이고 사진 한 장이 9 MB 인 경우도 있다. 사진은 긴 변
   기준으로 줄여 다시 인코딩하고, 문서(pdf/ppt/hwp/zip)와 GIF 는 그대로 둔다.

파일명은 바꾸지 않는다. DB 의 fileName 컬럼이 그대로 이 이름을 가리키기 때문.
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "web"
OUT = ROOT / "data" / "web"
CONTENT = ROOT / "data" / "content"

# 게시판 첨부(uploads)와 에디터 삽입 이미지(editor_upload) 둘 다 처리한다
FOLDERS = ("uploads", "editor_upload")

_HTML_REF = re.compile(r'(?:href|src)\s*=\s*["\']([^"\']+)["\']', re.I)

MAX_EDGE = 1600      # 긴 변 최대 픽셀
JPEG_QUALITY = 82
PNG_TO_JPEG_MIN = 512 * 1024   # 이 크기 넘는 불투명 PNG 는 JPEG 로 다시 인코딩

RESIZABLE = {".jpg", ".jpeg", ".png", ".tif", ".tiff"}


def optimize(src: Path, dst: Path) -> tuple[int, int]:
    """이미지 한 장을 줄여 저장하고 (원본크기, 결과크기) 반환."""
    before = src.stat().st_size
    try:
        with Image.open(src) as im:
            im = ImageOps.exif_transpose(im)          # 회전 정보 반영
            if max(im.size) > MAX_EDGE:
                im.thumbnail((MAX_EDGE, MAX_EDGE), Image.LANCZOS)

            has_alpha = im.mode in ("RGBA", "LA") or (
                im.mode == "P" and "transparency" in im.info
            )
            if has_alpha:
                im.convert("RGBA").save(dst, "PNG", optimize=True)
            else:
                im.convert("RGB").save(
                    dst, "JPEG", quality=JPEG_QUALITY, optimize=True, progressive=True
                )
    except Exception as exc:                            # 손상 파일 등은 원본 유지
        print(f"  ! {src.name}: {exc} — 원본 그대로 복사")
        shutil.copy2(src, dst)

    return before, dst.stat().st_size


def referenced() -> dict[str, set[str]]:
    """공개 대상 콘텐츠가 참조하는 파일명을 폴더별로 모은다."""
    wanted: dict[str, set[str]] = {f: set() for f in FOLDERS}

    for path in sorted(CONTENT.glob("*.json")):
        for row in json.loads(path.read_text(encoding="utf-8")):
            # 첨부 컬럼: 저장된 파일명이 곧 uploads/ 안의 이름
            name = (row.get("fileName") or "").strip()
            if name:
                wanted["uploads"].add(name)

            # 본문 HTML 안에 박힌 이미지 경로
            for value in row.values():
                if not isinstance(value, str) or "<" not in value:
                    continue
                for ref in _HTML_REF.findall(value):
                    ref_path = unquote(urlparse(ref).path)
                    for folder in FOLDERS:
                        marker = f"{folder}/"
                        if marker in ref_path:
                            wanted[folder].add(ref_path.rsplit(marker, 1)[1])

    return wanted


def process(folder: str, names: set[str]) -> tuple[int, int, int, int]:
    src_dir = RAW / folder
    dst_dir = OUT / folder
    if not src_dir.is_dir():
        print(f"{folder}: 원본 없음 — 건너뜀")
        return 0, 0, 0, 0

    # 이전 실행에서 남은 파일이 섞이지 않도록 비우고 시작한다
    if dst_dir.exists():
        shutil.rmtree(dst_dir)
    dst_dir.mkdir(parents=True, exist_ok=True)

    before_sum = after_sum = shrunk = copied = 0
    missing: list[str] = []

    for name in sorted(names):
        src = src_dir / name
        if not src.is_file():
            missing.append(name)
            continue
        dst = dst_dir / src.name

        if src.suffix.lower() in RESIZABLE:
            before, after = optimize(src, dst)
            shrunk += 1
        else:
            shutil.copy2(src, dst)
            before = after = src.stat().st_size
            copied += 1

        before_sum += before
        after_sum += after

    pct = (after_sum / before_sum * 100) if before_sum else 0
    print(f"{folder}: 재인코딩 {shrunk}개, 그대로 복사 {copied}개 — "
          f"{before_sum/1e6:.1f} MB -> {after_sum/1e6:.1f} MB ({pct:.0f}%)")
    if missing:
        print(f"  원본을 찾지 못한 참조 {len(missing)}개: {', '.join(missing[:5])}"
              + (" …" if len(missing) > 5 else ""))
    return before_sum, after_sum, shrunk, copied


def copy_animations() -> int:
    """메인 페이지 애니메이션 GIF 를 그대로 옮긴다.

    원본 홈페이지 메인의 상자 6개(수온·염분·해류 × 황해/북서태평양)에 들어가던
    그림이다. 표시 크기에 이미 맞게 만들어져 있어 다시 인코딩하지 않는다.
    """
    src_dir = RAW / "tmpData"
    dst_dir = OUT / "tmpData"
    if not src_dir.is_dir():
        print("tmpData: 원본 없음 — 건너뜀")
        return 0

    if dst_dir.exists():
        shutil.rmtree(dst_dir)

    total = 0
    for src in sorted(src_dir.rglob("*.gif")):
        rel = src.relative_to(src_dir)
        dst = dst_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        total += dst.stat().st_size

    print(f"tmpData: 애니메이션 GIF 그대로 복사 — {total/1e6:.1f} MB")
    return total


def main() -> None:
    if not RAW.is_dir():
        sys.exit(f"원본이 없습니다: {RAW}\n"
                 "먼저 scripts/01_sync_from_server.sh web 을 실행하세요.")
    if not CONTENT.is_dir() or not any(CONTENT.glob("*.json")):
        sys.exit("data/content 가 비어 있습니다. 먼저 python3 build/sqlparse.py 를 실행하세요.")

    wanted = referenced()
    total_before = total_after = 0
    for folder in FOLDERS:
        before, after, _, _ = process(folder, wanted[folder])
        total_before += before
        total_after += after

    gif = copy_animations()
    total_before += gif
    total_after += gif

    pct = (total_after / total_before * 100) if total_before else 0
    print(f"\n합계 {total_before/1e6:.1f} MB -> {total_after/1e6:.1f} MB ({pct:.0f}%)")
    print(f"출력 위치: {OUT}")


if __name__ == "__main__":
    main()
