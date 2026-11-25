"""Static checks of a poster's HTML before it reaches the browser.

A subset of Reel's ``paper2poster/scripts/utils/preflight.py`` (MIT): the
measurement markup is present, card ids are unique, no LaTeX or placeholder
text is left in what the reader sees, and every local image exists. Each
finding names the element or the text and its line.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

# LaTeX that leaked out of the paper's source: commands a reader would see.
# Math typeset by MathJax (\( \), \[ \], $ $) is left alone.
LATEX_RE = re.compile(
    r"\\(?:cite[pt]?|ref|eqref|autoref|cref|label|textbf|textit|emph|url|footnote"
    r"|section|subsection|begin|end)\b|~\\cite"
)
PLACEHOLDER_RE = re.compile(
    r"\b(?:TODO|TBD|FIXME|XXX|lorem ipsum)\b|\[placeholder\]", re.I
)
MATH_RE = re.compile(r"\\\(.*?\\\)|\\\[.*?\\\]|\$[^$]+\$", re.S)
# Text in these elements is not read on the poster.
_HIDDEN = {"script", "style", "template", "noscript"}
_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
         "source", "track", "wbr"}  # fmt: skip


class _Poster(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.roles: list[tuple[str, int]] = []
        self.cards: list[tuple[str, int]] = []
        self.images: list[tuple[str, int]] = []
        self.text: list[tuple[str, int]] = []
        self._stack: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k: v or "" for k, v in attrs}
        line = self.getpos()[0]
        role = a.get("data-measure-role")
        if role:
            self.roles.append((role, line))
            if role == "card":
                self.cards.append((a.get("data-section", ""), line))
        if tag == "img":
            self.images.append((a.get("src", ""), line))
        if tag not in _VOID:
            self._stack.append(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag in self._stack:
            while self._stack.pop() != tag:
                pass

    def handle_data(self, data: str) -> None:
        if data.strip() and not _HIDDEN.intersection(self._stack):
            self.text.append((data, self.getpos()[0]))


def lint_poster(html: Path) -> list[str]:
    """What is wrong with the poster's HTML at ``html``, one finding per problem."""
    parser = _Poster()
    parser.feed(html.read_text(encoding="utf-8"))
    parser.close()
    out = []
    roles = {role for role, _ in parser.roles}
    for role in ("poster", "column", "card"):
        if role not in roles:
            out.append(
                f'no element has data-measure-role="{role}"; nothing can be measured'
            )
    seen: dict[str, int] = {}
    for card, line in parser.cards:
        if not card:
            out.append(f"line {line}: a card has no data-section id")
        elif card in seen:
            out.append(f"line {line}: card id '{card}' repeats line {seen[card]}")
        else:
            seen[card] = line
    for data, line in parser.text:
        plain = MATH_RE.sub(" ", data)
        for match in (*LATEX_RE.finditer(plain), *PLACEHOLDER_RE.finditer(plain)):
            out.append(
                f"line {line}: leftover text '{match.group(0)}' in \"{_clip(data)}\""
            )
    for src, line in parser.images:
        missing = _missing_image(src, html.parent)
        if missing:
            out.append(f"line {line}: image {missing}")
    return out


def _missing_image(src: str, base: Path) -> str | None:
    """Why the image at ``src`` cannot show, or ``None`` if it can (or is remote)."""
    if not src.strip():
        return "has no src"
    parts = urlsplit(src)
    if parts.scheme in {"http", "https", "data"}:
        return None
    path = Path(unquote(parts.path))
    path = path if path.is_absolute() else base / path
    return None if path.is_file() else f"'{src}' does not exist"


def _clip(text: str, size: int = 60) -> str:
    text = " ".join(text.split())
    return text if len(text) <= size else text[: size - 1] + "…"
