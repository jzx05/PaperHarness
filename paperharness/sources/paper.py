"""Load papers (Markdown, plain text, LaTeX, PDF) into sections.

Section access gives every planner the same grounded view of the paper and
keeps long papers out of the initial prompt. PDF text extraction uses the
optional ``pymupdf`` package; figure extraction from PDFs is not implemented
yet (see ``docs/roadmap.md``).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from paperharness.tools.base import ToolResult, tool, tool_error

_MD_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
_TEX_HEADING = re.compile(r"\\(section|subsection|subsubsection)\*?\{([^}]*)\}")


@dataclass
class PaperSection:
    """One section of a paper."""

    id: str
    title: str
    level: int
    text: str


@dataclass
class Paper:
    """A paper split into sections."""

    path: Path
    title: str
    sections: list[PaperSection] = field(default_factory=list)

    def outline(self) -> list[dict[str, Any]]:
        """Section IDs, titles, levels, and sizes."""
        return [
            {"id": s.id, "title": s.title, "level": s.level, "chars": len(s.text)}
            for s in self.sections
        ]

    def find(self, key: str) -> PaperSection | None:
        """Find a section by ID, exact title, or title substring (case-insensitive)."""
        lowered = key.strip().casefold()
        for section in self.sections:
            if section.id == key or section.title.casefold() == lowered:
                return section
        return next((s for s in self.sections if lowered in s.title.casefold()), None)

    def to_markdown(self) -> str:
        """Render the normalized paper as Markdown for native file tools."""
        parts = [f"# {self.title}\n"]
        for section in self.sections:
            heading = "#" * min(section.level + 1, 6)
            parts.append(
                f"{heading} [{section.id}] {section.title}\n\n{section.text.strip()}\n"
            )
        return "\n".join(parts)


def load_paper(path: Path) -> Paper:
    """Load a paper by file extension.

    Args:
        path: ``.md``/``.markdown``, ``.txt``, ``.tex``, or ``.pdf`` file.

    Returns:
        The paper with numbered section IDs (``s1``, ``s2``, ...).
    """
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return _load_pdf(path)
    text = path.read_text(encoding="utf-8", errors="replace")
    if suffix == ".tex":
        return _split(path, text, _tex_headings(text))
    if suffix in (".md", ".markdown"):
        return _split(path, text, _markdown_headings(text))
    return _split(path, text, [])


def _markdown_headings(text: str) -> list[tuple[int, int, int, str]]:
    headings = []
    offset = 0
    in_code = False
    for line in text.splitlines(keepends=True):
        if line.lstrip().startswith("```"):
            in_code = not in_code
        elif not in_code and (match := _MD_HEADING.match(line.rstrip("\n"))):
            headings.append(
                (offset, offset + len(line), len(match.group(1)), match.group(2))
            )
        offset += len(line)
    return headings


def _tex_headings(text: str) -> list[tuple[int, int, int, str]]:
    levels = {"section": 1, "subsection": 2, "subsubsection": 3}
    return [
        (m.start(), m.end(), levels[m.group(1)], m.group(2))
        for m in _TEX_HEADING.finditer(text)
    ]


def _split(path: Path, text: str, headings: list[tuple[int, int, int, str]]) -> Paper:
    title = path.stem
    sections: list[PaperSection] = []
    if (
        headings
        and headings[0][2] == 1
        and text[: headings[0][0]].strip() == ""
        and path.suffix != ".tex"
    ):
        title = headings[0][3]
    if not headings:
        return Paper(
            path=path, title=title, sections=[PaperSection("s1", "Full text", 1, text)]
        )
    if preamble := text[: headings[0][0]].strip():
        sections.append(PaperSection("s0", "Front matter", 1, preamble))
    for index, (_start, body_start, level, heading) in enumerate(headings):
        end = headings[index + 1][0] if index + 1 < len(headings) else len(text)
        sections.append(
            PaperSection(
                f"s{index + 1}", heading.strip(), level, text[body_start:end].strip()
            )
        )
    return Paper(path=path, title=title, sections=sections)


def _load_pdf(path: Path) -> Paper:
    try:
        import fitz  # pymupdf
    except ImportError as exc:
        raise RuntimeError(
            "PDF input needs the 'pdf' extra: pip install 'paperharness[pdf]'"
        ) from exc
    with fitz.open(path) as document:
        pages = [page.get_text("text") for page in document]
        title = (document.metadata or {}).get("title") or path.stem
    sections = [
        PaperSection(f"p{index + 1}", f"Page {index + 1}", 1, text)
        for index, text in enumerate(pages)
    ]
    return Paper(path=path, title=title, sections=sections)


class PaperTools:
    """Read-only access to the task paper."""

    def __init__(self, paper: Paper) -> None:
        self._paper = paper

    @tool(readonly=True)
    def paper_outline(self) -> ToolResult:
        """List the paper's sections with IDs, titles, and sizes."""
        return ToolResult(
            data={"title": self._paper.title, "sections": self._paper.outline()}
        )

    @tool(readonly=True)
    def read_paper(self, section: str, max_chars: int = 20_000) -> ToolResult:
        """Read one paper section by ID (e.g. 's3') or title.

        Args:
            section: Section ID or (partial) title from `paper_outline`.
            max_chars: Maximum characters to return.
        """
        found = self._paper.find(section)
        if found is None:
            return tool_error(
                "not_found",
                f"no section matches {section!r}",
                outline=self._paper.outline(),
            )
        text = found.text[:max_chars]
        return ToolResult(
            data={
                "id": found.id,
                "title": found.title,
                "text": text,
                "truncated": len(found.text) > max_chars,
            }
        )
