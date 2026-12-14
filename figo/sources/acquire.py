"""Turn the paper a user named into something a pack can be made from.

Everything that can fail or take time (the network, unpacking, parsing LaTeX)
happens here, before any pack directory exists: a mistyped arXiv ID or a
project with no paper in it costs nothing and leaves nothing behind.

The result says where the paper's *text* comes from. An arXiv paper with LaTeX
source reads from the source (math stays LaTeX, captions are the author's, a
figure is its own file) and uses the PDF only for page images and for cropping.
One without source, or whose source yields too little text, reads from the PDF,
and the record says so.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from figo.sources.arxiv import (
    ArxivClient,
    ArxivError,
    ArxivRecord,
    SourceError,
    unpack_source,
)
from figo.sources.inputs import PaperInput
from figo.sources.latex_pack import read_latex, render_figures, text_is_usable
from figo.sources.paper import (
    Mask,
    Paper,
    PaperAuthor,
    extract_pdf,
    load_idea,
    pdf_title,
)
from figo.sources.tex_project import LatexSourceError, TexProject
from figo.utils.config import cache_dir
from figo.utils.io import write_json_atomic, write_text_atomic
from figo.utils.logging import get_logger

logger = get_logger("acquire")


@dataclass
class Acquired:
    """A paper input, read and ready to be written into a pack."""

    #: The pack's directory is named after it.
    name: str
    kind: str
    #: The paper's PDF: the user's, or arXiv's. ``None`` for an idea or a LaTeX-only project.
    pdf: Path | None = None
    idea: Path | None = None
    #: The paper as read from LaTeX, when the text comes from there.
    latex: tuple[Paper, TexProject] | None = None
    record: ArxivRecord | None = None
    #: What ``pack.json`` keeps under ``inputs``.
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def text_from_latex(self) -> bool:
        return self.latex is not None


def extract_paper(
    acquired: Acquired,
    *,
    input_dir: Path,
    extracted_dir: Path,
    mask: Mask | None = None,
    pages: bool = True,
) -> Paper:
    """Write the acquired paper into ``input_dir`` and ``extracted_dir``, once.

    ``input_dir`` gets ``paper.pdf`` (with a mask, only the redacted copy) or
    ``idea.md``; ``extracted_dir`` gets ``sections.json``, ``paper.md``,
    ``pages/``, and, from LaTeX, ``figures/``. Every task of a paper reads
    this one extraction (a paper project's ``input/`` and ``extracted/``).

    ``pages=False`` skips the page images: the poster task reads only the text
    and the figures.
    """
    import shutil

    if acquired.idea is not None:
        idea = input_dir / "idea.md"
        shutil.copyfile(acquired.idea, idea)
        paper = load_idea(idea)
    else:
        latex = acquired.latex
        if acquired.pdf is not None:
            # A paper whose text comes from LaTeX needs the PDF for its page images only.
            pdf_paper = extract_pdf(
                acquired.pdf,
                out_pdf=input_dir / "paper.pdf",
                out_dir=extracted_dir,
                mask=mask,
                with_text=latex is None,
                pages=pages,
            )
            paper = latex[0] if latex else pdf_paper
            paper.pages = pdf_paper.pages
            if acquired.record is not None:
                paper.title = acquired.record.title
                if not paper.authors:
                    paper.authors = [PaperAuthor(n) for n in acquired.record.authors]
        else:
            assert latex is not None
            paper = latex[0]
        if latex:
            # A masked run keeps none of the paper's own figures: the masked one is
            # what the run redraws, and a file in the pack is one the agent can read.
            render_figures(
                paper, latex[1], extracted_dir / "figures", render=mask is None
            )
    write_json_atomic(extracted_dir / "sections.json", paper.to_dict())
    write_text_atomic(extracted_dir / "paper.md", paper.to_markdown())
    return paper


def default_arxiv_client() -> ArxivClient:
    """A client that keeps its downloads under the user's data directory."""
    return ArxivClient(cache_dir() / "arxiv")


def acquire(
    paper_input: PaperInput, scratch: Path, *, client: ArxivClient | None = None
) -> Acquired:
    """Read the named paper, downloading and unpacking what it needs into ``scratch``.

    Args:
        paper_input: What :func:`~figo.sources.inputs.classify_input` made of the user's text.
        scratch: An empty directory for unpacked sources; the caller removes it.
        client: The arXiv client; the default one keeps its cache in the data directory.

    Raises:
        ArxivError: If arXiv has no such paper or cannot be reached.
        LatexSourceError: If a LaTeX project has no readable paper in it.
        SourceError: If a source archive is unsafe or unusable.
    """
    kind, path = paper_input.kind, paper_input.path
    if kind == "arxiv":
        return _acquire_arxiv(paper_input, scratch, client or default_arxiv_client())
    assert path is not None
    if kind == "pdf":
        return Acquired(
            name=pdf_title(path) or path.stem,
            kind=kind,
            pdf=path,
            meta={"source": str(path), "sha256": _sha(path.read_bytes())},
        )
    if kind == "idea":
        return Acquired(
            name=paper_input.name,
            kind=kind,
            idea=path,
            meta={"source": str(path), "sha256": _sha(path.read_bytes())},
        )
    return _acquire_latex(path, scratch)


def _acquire_latex(path: Path, scratch: Path) -> Acquired:
    root = path if path.is_dir() else unpack_source(path, scratch / "project")
    paper, project = read_latex(root)
    if not text_is_usable(paper):
        raise LatexSourceError(
            f"{path.name} has too little text to be a paper "
            f"({sum(len(s.text) for s in paper.sections)} characters in {project.main}); "
            "does it include files it does not ship?"
        )
    return Acquired(
        name=paper.title or path.stem,
        kind="latex",
        latex=(paper, project),
        meta={
            "source": str(path),
            # Of the text that was read, not of the folder: a folder has no single hash.
            "sha256": _sha(project.text.encode("utf-8")),
            "main": project.main,
            "text_from": "latex",
        },
    )


def _acquire_arxiv(
    paper_input: PaperInput, scratch: Path, client: ArxivClient
) -> Acquired:
    assert paper_input.arxiv is not None
    record = client.record(paper_input.arxiv)
    pdf = client.fetch_pdf(record.id)
    latex: tuple[Paper, TexProject] | None = None
    notes: list[str] = []
    try:
        root = unpack_source(client.fetch_source(record.id), scratch / "project")
        paper, project = read_latex(
            root, title=record.title, abstract=record.abstract, authors=record.authors
        )
        if text_is_usable(paper):
            latex = paper, project
        else:
            notes.append(
                "the LaTeX source gave too little text, so the PDF's text is used"
            )
    except (ArxivError, SourceError, LatexSourceError) as exc:
        # No source (a PDF-only submission), a source that is not a paper, or an
        # archive that is unsafe: the PDF still has the paper.
        notes.append(f"{exc}; the PDF's text is used")
    for note in notes:
        logger.warning("arXiv:%s: %s", record.id.text, note)
    meta: dict[str, Any] = {
        "source": f"arXiv:{record.id.text}",
        # Of the PDF kept in the pack, like a PDF input.
        "sha256": _sha(pdf.read_bytes()),
        "arxiv": record.to_dict(),
        "text_from": "latex" if latex else "pdf",
        "notes": notes,
    }
    if latex:
        meta["main"] = latex[1].main
    return Acquired(
        name=record.title,
        kind="arxiv",
        pdf=pdf,
        latex=latex,
        record=record,
        meta=meta,
    )


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
