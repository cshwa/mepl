"""덤프의 이중 인코딩 복원 가능 범위를 필드 단위로 점검한다.

2019년 덤프는 latin1(실제로는 cp1252) 컬럼에 UTF-8 바이트가 저장된 상태에서
떠졌다. cp1252 에 정의되지 않은 바이트(0x81/0x8D/0x8F/0x90/0x9D)는 변환 과정에서
누락되므로, 그 바이트를 포함하는 음절이 있는 값은 복원되지 않는다.

값(컬럼) 하나를 단위로 복원을 시도해 실패한 값만 보고한다.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sqlparse import DUMP, _split_values  # noqa: E402

NON_ASCII = re.compile(r"[^\x00-\x7f]")


def try_fix(s: str) -> str | None:
    """복원 성공 시 결과 문자열, 실패 시 None."""
    out = bytearray()
    for ch in s:
        for enc in ("cp1252", "latin-1"):
            try:
                out += ch.encode(enc)
                break
            except UnicodeEncodeError:
                continue
        else:
            return None
    try:
        return out.decode("utf-8")
    except UnicodeDecodeError:
        return None


def main() -> None:
    if not DUMP.exists():
        sys.exit(f"덤프가 없습니다: {DUMP}")

    text = DUMP.read_text(encoding="utf-8")

    total = ok = bad = 0
    failures: list[tuple[str, str]] = []

    for m in re.finditer(r"INSERT INTO `(\w+)` VALUES (.*?);\n", text, re.S):
        table = m.group(1)
        for row in _split_values(m.group(2)):
            for v in row:
                if not isinstance(v, str) or not NON_ASCII.search(v):
                    continue
                total += 1
                if try_fix(v) is None:
                    bad += 1
                    if len(failures) < 15:
                        failures.append((table, v[:60]))
                else:
                    ok += 1

    pct = (bad / total * 100) if total else 0
    print(f"한글 포함 값 {total}개 — 복원 성공 {ok}, 실패 {bad} ({pct:.1f}%)")

    if failures:
        print("\n복원 실패 값 (덤프 생성 시 바이트가 유실된 경우):")
        for table, v in failures:
            print(f"  [{table}] {v}")
    else:
        print("\n모든 값이 복원되었습니다.")


if __name__ == "__main__":
    main()
