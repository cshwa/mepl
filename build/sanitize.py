"""게시글 본문 HTML 정리.

원본 홈페이지는 웹 에디터로 글을 썼고, 상당수 본문이 MS Word 나 한글(HWP)에서
그대로 붙여넣은 것이다. 그래서 다음이 섞여 있다.

- 한글 편집기가 심은 JSON 메타데이터 (HTML 주석 안, 지도교수 소개만 94 KB)
- `<style>` 블록 — 페이지 전체 레이아웃을 망가뜨릴 수 있다
- `mso-*` 스타일, `<o:p>` 같은 Office 전용 태그
- `arial","sans-serif""=""` 처럼 깨진 속성
- 글자마다 다른 font-family / font-size 인라인 스타일

본문은 살리고 위 잡동사니만 걷어낸다. 서식 지정은 사이트 CSS 에 맡긴다.
"""

from __future__ import annotations

import re

# 통째로 들어내는 블록
_DROP_BLOCK = re.compile(
    r"<!--.*?-->"                                   # 주석 (HWP JSON 포함)
    r"|<\s*(script|style|xml)\b[^>]*>.*?<\s*/\s*\1\s*>"
    r"|<\s*(iframe|object|embed|applet)\b[^>]*>.*?<\s*/\s*\2\s*>",
    re.I | re.S,
)

# 여는 태그 하나를 통째로 분해하기 위한 패턴
_TAG = re.compile(r"<\s*(/?)\s*([a-zA-Z][\w:.-]*)([^>]*?)(/?)\s*>", re.S)

# 속성 하나
_ATTR = re.compile(r"""([a-zA-Z_:][\w:.-]*)\s*=\s*("[^"]*"|'[^']*'|[^\s"'>]+)""")

# 남길 태그 (그 외는 벗겨내되 안쪽 내용은 보존)
ALLOWED_TAGS = {
    "p", "br", "hr",
    "strong", "b", "em", "i", "u", "sup", "sub", "mark", "small",
    "ul", "ol", "li", "dl", "dt", "dd",
    "h2", "h3", "h4", "h5", "h6",
    "a", "img",
    "table", "thead", "tbody", "tr", "th", "td",
    "blockquote", "pre", "code",
    "div", "span",
}

# 태그별로 남길 속성
ALLOWED_ATTRS = {
    "a": {"href", "title"},
    "img": {"src", "alt", "title", "width", "height"},
    "td": {"colspan", "rowspan"},
    "th": {"colspan", "rowspan"},
}

# 내용 없이 껍데기만 남는 태그
_EMPTY_WRAP = re.compile(
    r"<(span|div|p|u|b|i|em|strong)>\s*</\1>", re.I
)
_EMPTY_P = re.compile(r"<p>\s*(?:&nbsp;|\s)*</p>", re.I)
_MANY_BR = re.compile(r"(?:<br\s*/?>\s*){3,}", re.I)

# 링크가 아닌 채로 노출된 URL
_BARE_URL = re.compile(r"(?<![\"'=>])\bhttps?://[^\s<>\"']+")


def _clean_attrs(tag: str, raw: str) -> str:
    """허용된 속성만 남긴다. 깨진 속성은 자연히 버려진다."""
    allowed = ALLOWED_ATTRS.get(tag)
    if not allowed:
        return ""

    kept = []
    for name, value in _ATTR.findall(raw):
        lname = name.lower()
        if lname not in allowed:
            continue
        v = value.strip("\"'")
        # javascript: 등 실행 가능한 스킴 차단
        if lname in ("href", "src") and re.match(r"\s*(javascript|data|vbscript):", v, re.I):
            continue
        kept.append(f'{lname}="{v}"')
    return (" " + " ".join(kept)) if kept else ""


def _rewrite_tag(m: re.Match) -> str:
    closing, name, attrs, selfclose = m.group(1), m.group(2).lower(), m.group(3), m.group(4)

    if name not in ALLOWED_TAGS:
        return ""                      # 태그만 벗기고 내용은 남긴다

    if closing:
        return f"</{name}>"

    cleaned = _clean_attrs(name, attrs)

    # span/div 는 속성이 없으면 의미가 없으므로 벗겨낸다
    if name in ("span", "div") and not cleaned:
        return ""

    if name in ("br", "hr", "img") or selfclose:
        return f"<{name}{cleaned}>"

    return f"<{name}{cleaned}>"


def _drop_orphan_close(html: str) -> str:
    """벗겨낸 span/div 의 닫는 태그가 남지 않도록 균형을 맞춘다."""
    out = []
    depth = {"span": 0, "div": 0}
    for part in re.split(r"(</?(?:span|div)[^>]*>)", html, flags=re.I):
        m = re.match(r"</?(span|div)", part, re.I)
        if not m:
            out.append(part)
            continue
        name = m.group(1).lower()
        if part.startswith("</"):
            if depth[name] > 0:
                depth[name] -= 1
                out.append(part)
        else:
            depth[name] += 1
            out.append(part)
    # 닫히지 않은 것 보충
    for name, n in depth.items():
        out.append(f"</{name}>" * n)
    return "".join(out)


def _linkify(html: str) -> str:
    """<a> 밖에 노출된 URL 을 링크로 만든다."""
    parts = re.split(r"(<a\b.*?</a>)", html, flags=re.I | re.S)
    for i, part in enumerate(parts):
        if part.lower().startswith("<a"):
            continue
        parts[i] = _BARE_URL.sub(
            lambda m: f'<a href="{m.group(0)}" target="_blank" rel="noopener noreferrer">'
                      f"{m.group(0)}</a>",
            part,
        )
    return "".join(parts)


def sanitize(html: str | None) -> str:
    """본문 HTML 을 정리해 돌려준다."""
    if not html:
        return ""

    out = _DROP_BLOCK.sub("", html)
    out = _TAG.sub(_rewrite_tag, out)
    out = _drop_orphan_close(out)

    # 빈 껍데기 정리 (중첩된 경우가 있어 몇 번 반복)
    for _ in range(4):
        before = out
        out = _EMPTY_WRAP.sub("", out)
        out = _EMPTY_P.sub("", out)
        if out == before:
            break

    out = _MANY_BR.sub("<br><br>", out)
    out = _linkify(out)
    return out.strip()
