"""Load papers (Markdown, plain text, LaTeX, PDF) into sections.

Section access gives every planner the same grounded view of the paper and
keeps long papers out of the initial prompt.

Splitting rules:

* Markdown: ATX headings (``#`` to ``######``) outside backtick code fences;
  the number of ``#`` is the level.
* LaTeX: ``\\section``, ``\\subsection``, and ``\\subsubsection`` (starred
  too) as levels 1 to 3.
* Plain text: one ``Full text`` section.
* PDF: one section per page (``p1``, ``p2``, ...), text only, through the
  optional ``pymupdf`` package; figures are not extracted.

Headed sections are numbered ``s1``, ``s2``, ... in document order; text
before the first heading becomes ``s0`` (``Front matter``).
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from paperharness.tools.base import ToolResult, tool, tool_error

_MD_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
# The title stops at the first "}", so a title with nested braces is cut short.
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
        """Find a section by ID, exact title, or title substring (case-insensitive).

        An exact ID or title match is tried first, in section order; the first
        section whose title contains ``key`` is the fallback.
        """
        lowered = key.strip().casefold()
        for section in self.sections:
            if section.id == key or section.title.casefold() == lowered:
                return section
        return next((s for s in self.sections if lowered in s.title.casefold()), None)

    def to_markdown(self) -> str:
        """Render the paper as Markdown for the agent's file tools.

        The title becomes the only level-1 heading, so every section moves one
        level down, and each heading carries its section ID, e.g.
        ``## [s3] Method``. This is a view: the harness never parses it back
        (see :meth:`to_dict`).
        """
        parts = [f"# {self.title}\n"]
        for section in self.sections:
            heading = "#" * min(section.level + 1, 6)
            parts.append(
                f"{heading} [{section.id}] {section.title}\n\n{section.text.strip()}\n"
            )
        return "\n".join(parts)

    def to_dict(self) -> dict[str, Any]:
        """The extraction as JSON: title and sections, IDs included.

        Stored once when a paper is attached and loaded by later sessions, so
        section IDs never change after the first extraction.
        """
        return {"title": self.title, "sections": [asdict(s) for s in self.sections]}

    @classmethod
    def from_dict(cls, data: Mapping[str, Any], *, path: Path) -> Paper:
        """Read back a paper written by :meth:`to_dict`."""
        return cls(
            path=path,
            title=data["title"],
            sections=[PaperSection(**section) for section in data["sections"]],
        )


def load_paper(path: Path) -> Paper:
    """Load a paper by file extension.

    Args:
        path: ``.md``/``.markdown``, ``.txt``, ``.tex``, or ``.pdf`` file. Other
            extensions load as plain text.

    Returns:
        The paper split into sections (IDs as described in the module
        docstring).

    Raises:
        RuntimeError: For a PDF when ``pymupdf`` is not installed.
    """
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        return _load_pdf(path)
    # Undecodable bytes become U+FFFD instead of failing the run, e.g. for a
    # LaTeX source saved in a legacy code page.
    text = path.read_text(encoding="utf-8", errors="replace")
    if suffix == ".tex":
        return _split(path, text, _tex_headings(text))
    if suffix in (".md", ".markdown"):
        return _split(path, text, _markdown_headings(text), markdown=True)
    return _split(path, text, [])


def _markdown_headings(text: str) -> list[tuple[int, int, int, str]]:
    """Find Markdown headings.

    Returns ``(heading start, body start, level, title)`` tuples; the starts
    are offsets into ``text``. Lines between backtick fences are skipped, so
    ``#`` comments in code blocks are not headings.
    """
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
    """Sectioning commands, in the same tuple shape as :func:`_markdown_headings`."""
    levels = {"section": 1, "subsection": 2, "subsubsection": 3}
    return [
        (m.start(), m.end(), levels[m.group(1)], m.group(2))
        for m in _TEX_HEADING.finditer(text)
    ]


def _split(
    path: Path,
    text: str,
    headings: list[tuple[int, int, int, str]],
    *,
    markdown: bool = False,
) -> Paper:
    """Cut ``text`` at headings; a section runs to the next heading of any level."""
    title = path.stem
    sections: list[PaperSection] = []
    # In Markdown, a level-1 heading at the very top is the title (it also stays
    # a section). LaTeX titles live in \title, never in \section, so other
    # formats keep the file stem.
    if (
        markdown
        and headings
        and headings[0][2] == 1
        and text[: headings[0][0]].strip() == ""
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
    # Imported here: PyMuPDF is optional (the ``pdf`` extra).
    try:
        import pymupdf
    except ImportError as exc:
        raise RuntimeError(
            "PDF input needs the 'pdf' extra: pip install 'paperharness[pdf]'"
        ) from exc
    with pymupdf.open(path) as document:
        pages = [page.get_text("text") for page in document]
        title = (document.metadata or {}).get("title") or path.stem
    sections = [
        PaperSection(f"p{index + 1}", f"Page {index + 1}", 1, text)
        for index, text in enumerate(pages)
    ]
    return Paper(path=path, title=title, sections=sections)


class PaperTools:
    """Read-only access to the task paper.

    The toolkit registers these tools only when the run has a paper.
    """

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
            # Return the outline so the agent can pick a valid ID next.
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
