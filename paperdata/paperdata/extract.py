"""A LaTeX project's sections and figures, read from its source.

The source is the authority for what a figure is: the caption the authors
wrote, the file the figure draws from, and the section text it sits in. This
module reads the main file, inlines ``\\input`` and ``\\include``, and returns
the sections and every figure environment with its caption, label and graphic.

It does not compile anything; :mod:`paperdata.render` does that.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

GRAPHIC_SUFFIXES = (".pdf", ".png", ".jpg", ".jpeg", ".eps")

_MAIN = "\\documentclass"
_SECTION = re.compile(r"\\section\*?\s*\{")
_FIGURE = re.compile(r"\\begin\{figure\*?\}(.*?)\\end\{figure\*?\}", re.DOTALL)
_CAPTION = re.compile(r"\\caption\s*\{")
_LABEL = re.compile(r"\\label\s*\{([^}]*)\}")
_INCLUDE = re.compile(r"\\(?:input|include)\s*\{([^}]*)\}")
_GRAPHIC = re.compile(r"\\includegraphics\s*(?:\[([^\]]*)\])?\s*\{([^}]*)\}")
_WIDTH = re.compile(r"([0-9.]+)\s*\\(?:linewidth|textwidth|columnwidth)")
_COMMENT = re.compile(r"(?<!\\)%.*$", re.MULTILINE)


@dataclass
class Section:
    title: str
    text: str


@dataclass
class Figure:
    """One ``figure`` environment."""

    number: int  # its order in the paper, starting at 1
    caption: str
    label: str = ""
    graphics: list[str] = field(default_factory=list)
    file: Path | None = None  # resolved graphic, when there is one
    width_fraction: float = 1.0  # of the text width, from ``width=0.8\linewidth``


def main_tex(project: Path) -> Path:
    """The file with ``\\documentclass``; the largest wins when there are several."""
    candidates = []
    for path in sorted(project.rglob("*.tex")):
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if _MAIN in text:
            candidates.append((len(text), path))
    if not candidates:
        raise ValueError(f"{project.name}: no \\documentclass in any .tex")
    return max(candidates)[1]


def inline(project: Path, path: Path, depth: int = 0) -> str:
    """The file's text with its ``\\input`` files spliced in, comments kept out."""
    text = path.read_text(encoding="utf-8", errors="ignore")
    if depth > 6:
        return text
    base = path.parent

    def splice(match: re.Match[str]) -> str:
        name = match.group(1).strip()
        for candidate in (
            base / name,
            base / f"{name}.tex",
            project / name,
            project / f"{name}.tex",
        ):
            if candidate.is_file():
                return inline(project, candidate, depth + 1)
        return ""

    # A commented-out \input must not pull anything in.
    return _INCLUDE.sub(splice, _COMMENT.sub("", text))


def sections(text: str) -> list[Section]:
    """Every section title and the text under it, in order."""
    starts = [match.start() for match in _SECTION.finditer(text)]
    found = []
    for index, start in enumerate(starts):
        body, _ = _braced(text, _SECTION.match(text, start).end() - 1)
        end = starts[index + 1] if index + 1 < len(starts) else len(text)
        found.append(Section(title=body.strip(), text=_plain(text[start:end])))
    return found


def method_section(found: list[Section]) -> str:
    """The section that introduces the method, as plain text.

    Appendices restate the method at length and would win every "longest
    section" rule, so the search stops at the back matter; within the paper,
    a title that names the method wins over length alone.
    """
    back = re.compile(
        r"reference|appendix|supplement|acknowledg|broader impact|reproducib",
        re.IGNORECASE,
    )
    paper = []
    for section in found:
        if back.search(section.title):
            break
        paper.append(section)
    keys = ("method", "approach", "framework", "proposed", "our model", "model")
    for section in paper:
        title = section.title.lower()
        if any(key in title for key in keys) and len(section.text) > 200:
            return section.text
    # No title says "method": the longest section that is not front or back matter.
    skip = re.compile(
        r"introduction|related work|background|experiment|result|evaluation|conclusion|discussion|limitation|preliminar",
        re.IGNORECASE,
    )
    body = [s for s in paper if not skip.search(s.title)]
    return max(body, key=lambda s: len(s.text)).text if body else ""


def figures(project: Path, text: str) -> list[Figure]:
    """Every figure environment, with its graphic resolved inside the project."""
    found = []
    for number, match in enumerate(_FIGURE.finditer(text), start=1):
        block = match.group(1)
        caption = ""
        if caption_match := _CAPTION.search(block):
            caption, _ = _braced(block, caption_match.end() - 1)
        label = ""
        if label_match := _LABEL.search(block):
            label = label_match.group(1).strip()
        graphics, width = [], 1.0
        for graphic in _GRAPHIC.finditer(block):
            options, name = graphic.group(1) or "", graphic.group(2).strip()
            graphics.append(name)
            if width_match := _WIDTH.search(options):
                width = min(1.0, float(width_match.group(1)))
        found.append(
            Figure(
                number=number,
                caption=_plain(caption).strip(),
                label=label,
                graphics=graphics,
                file=_resolve(project, graphics[0]) if graphics else None,
                width_fraction=width,
            )
        )
    return found


def _resolve(project: Path, name: str) -> Path | None:
    name = name.strip()
    for directory in (project, *sorted(p.parent for p in project.rglob("*.tex"))):
        for suffix in ("", *GRAPHIC_SUFFIXES):
            candidate = directory / f"{name}{suffix}"
            if candidate.is_file() and candidate.resolve().is_relative_to(
                project.resolve()
            ):
                return candidate
    return None


def _braced(text: str, start: int) -> tuple[str, int]:
    """The contents of the brace group starting at ``text[start] == '{'``."""
    depth = 0
    for index in range(start, len(text)):
        if text[index] == "{":
            depth += 1
        elif text[index] == "}":
            depth -= 1
            if depth == 0:
                return text[start + 1 : index], index + 1
    return text[start + 1 :], len(text)


def _plain(text: str) -> str:
    """LaTeX to something readable: no commands, no comments, one line per paragraph."""
    text = _COMMENT.sub("", text)
    text = re.sub(r"\\(?:cite|ref|label|footnote)\s*\{[^}]*\}", "", text)
    text = re.sub(r"\\[a-zA-Z]+\*?\s*(\[[^\]]*\])?", " ", text)
    text = text.replace("\\\\", " ").replace("{", "").replace("}", "").replace("~", " ")
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n\s*\n+", "\n\n", text).strip()
