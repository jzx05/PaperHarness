"""The official paper list of a proceedings volume.

PMLR hosts ICML's proceedings as one volume per year, one HTML page listing
every accepted paper: title, authors, pages, an abstract page and a PDF under
``raw.githubusercontent.com/mlresearch/<volume>``. The page is the authority on
what was accepted; arXiv only supplies the LaTeX source later.

The page is cached, so a rerun of a later stage needs no network.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, field
from pathlib import Path

import httpx

from .io import read_json, write_json

#: ICML 2026 is Volume 306 (the 43rd ICML, Seoul).
ICML2026 = "https://proceedings.mlr.press/v306/"
USER_AGENT = "paperdata/0.1 (personal research tool)"

_BLOCK = re.compile(r'<div class="paper">(.*?)</div>', re.DOTALL)
_TITLE = re.compile(r'<p class="title">(.*?)</p>', re.DOTALL)
_AUTHORS = re.compile(r'<span class="authors">(.*?)</span>', re.DOTALL)
_ABS = re.compile(r'href="(https://proceedings\.mlr\.press/v306/[^"]+\.html)"')
_PDF = re.compile(r'href="([^"]+\.pdf)"')
_PAGES = re.compile(r"PMLR\s+\d+:(\d+-\d+)")


@dataclass
class Entry:
    """One accepted paper, as the official list names it."""

    key: str  # the abstract page's file name, e.g. ``abas26a``
    title: str
    authors: list[str] = field(default_factory=list)
    pages: str = ""
    abs_url: str = ""
    pdf_url: str = ""
    venue: str = "ICML 2026"


def parse(index: str) -> list[Entry]:
    """Every paper the volume's index page lists, in page order."""
    entries = []
    for block in _BLOCK.findall(index):
        title = _TITLE.search(block)
        abs_url = _ABS.search(block)
        if not (title and abs_url):
            continue
        authors = _AUTHORS.search(block)
        pdf_url = _PDF.search(block)
        pages = _PAGES.search(block)
        entries.append(
            Entry(
                key=Path(abs_url.group(1)).stem,
                title=_clean(title.group(1)),
                authors=_split(authors.group(1)) if authors else [],
                pages=pages.group(1) if pages else "",
                abs_url=abs_url.group(1),
                pdf_url=pdf_url.group(1) if pdf_url else "",
            )
        )
    return entries


def fetch(index_url: str, cache: Path) -> list[Entry]:
    """The volume's entries, downloading the index once and keeping it."""
    path = cache / "roster.json"
    if path.is_file():
        return [Entry(**item) for item in read_json(path)]
    with httpx.Client(
        timeout=120,
        follow_redirects=True,
        transport=httpx.HTTPTransport(local_address="0.0.0.0", retries=2),
    ) as client:
        response = client.get(index_url, headers={"User-Agent": USER_AGENT})
        response.raise_for_status()
    entries = parse(response.text)
    if not entries:
        raise ValueError(f"no papers on {index_url}")
    write_json(path, [entry.__dict__ for entry in entries])
    return entries


def _clean(text: str) -> str:
    return " ".join(html.unescape(text).split())


def _split(text: str) -> list[str]:
    text = html.unescape(text).replace("\xa0", " ")
    return [" ".join(part.split()) for part in text.split(",") if part.strip()]
