"""A scripted arXiv with one small paper, for tests that must not touch the network.

The paper is "Tiny Loop for Graphs" (``2605.99999``): a PDF, and a LaTeX source with
a title, two authors, a method section, and three figures (a vector PDF found
without its extension, a PNG with transparency, and an EPS file that cannot be
rendered).
"""

from __future__ import annotations

from pathlib import Path

import httpx

from paperharness.sources.arxiv import ArxivClient
from tests.unit_tests.helpers import make_pdf, make_png, tarball

ATOM = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
  <entry>
    <id>http://arxiv.org/abs/2605.99999v1</id>
    <updated>2026-05-20T10:00:00Z</updated><published>2026-05-12T09:00:00Z</published>
    <title>Tiny Loop for Graphs</title>
    <summary>A planner and a critic in a loop.</summary>
    <author><name>Ann Lee</name></author><author><name>Bo Wu</name></author>
    <category term="cs.LG"/>
  </entry>
</feed>"""

#: Long enough to count as a paper (the extractor wants a minimum amount of text).
BODY = " ".join(f"Sentence {i} about the planner and the critic." for i in range(80))

LATEX = (
    "\\documentclass{article}\n\\title{Tiny Loop for Graphs}\n"
    "\\author{Ann Lee \\\\ Univ A \\And Bo Wu \\\\ Univ B}\n\\begin{document}\\maketitle\n"
    "\\begin{abstract}A planner and a critic in a loop.\\end{abstract}\n"
    f"\\section{{Method}}{BODY} We write $z_t$ for the state, see Fig.~\\ref{{fig:arch}}.\n"
    "\\begin{figure}\\includegraphics{Figures/arch}\\caption{The architecture of $z_t$.}"
    "\\label{fig:arch}\\end{figure}\n"
    "\\begin{figure}\\includegraphics{Figures/curve.png}\\caption{Training curve.}\\end{figure}\n"
    "\\begin{figure}\\includegraphics{Figures/old.eps}\\caption{Legacy.}\\end{figure}\n"
    "\\end{document}\n"
)


def project_files(tmp_path: Path) -> dict[str, bytes]:
    make_pdf(tmp_path / "arch.pdf", ["architecture figure"])
    return {
        "main.tex": LATEX.encode(),
        "Figures/arch.pdf": (tmp_path / "arch.pdf").read_bytes(),
        "Figures/curve.png": make_png(60, 40, (30, 90, 200), alpha=True),
        "Figures/old.eps": b"%!PS-Adobe-3.0 EPSF-3.0",
    }


class Arxiv:
    """A scripted arXiv with one paper, and a record of what was asked for."""

    def __init__(self, tmp_path: Path, *, source: bytes | None = "default") -> None:  # type: ignore[assignment]
        self.pdf = make_pdf(tmp_path / "paper.pdf", ["Tiny Loop\n\n" + BODY])
        self.source = (
            tarball(project_files(tmp_path)) if source == "default" else source
        )
        self.requests: list[str] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request.url.path)
        path = request.url.path
        if path.endswith("/api/query"):
            return httpx.Response(200, text=ATOM)
        if "/pdf/" in path:
            return httpx.Response(200, content=self.pdf.read_bytes())
        if "/e-print/" in path:
            # arXiv answers a PDF-only paper's source URL with the PDF itself.
            return httpx.Response(200, content=self.source or self.pdf.read_bytes())
        return httpx.Response(404)

    def client(self, tmp_path: Path, *, cache: str = "cache") -> ArxivClient:
        """A client over this arXiv. Clients that share ``cache`` share their downloads."""
        return ArxivClient(
            tmp_path / cache, transport=httpx.MockTransport(self), sleep=lambda s: None
        )
