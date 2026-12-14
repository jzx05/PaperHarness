"""Which arXiv paper each accepted paper is.

The match is exact on the title after normalisation, then checked against the
authors: a title alone can name a preprint and a proceedings version of
different work, and a wrong match would put another paper's LaTeX (and
figures) under this one. A paper either matches, or is dropped; there is no
fuzzy guess and no PDF fallback.

arXiv asks for at most one request every three seconds, so a pacer spaces
them; every match is cached, and a rerun asks only about new papers.
"""

from __future__ import annotations

import json
import re
import time
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path
from xml.etree import ElementTree

import httpx

from . import http
from .io import read_json, write_json
from .roster import USER_AGENT, Entry

API = "https://export.arxiv.org/api/query"
ABS = "https://arxiv.org/abs/{id}"
OPENALEX = "https://api.openalex.org/works"
INTERVAL_S = 4.0
ATOM = {"a": "http://www.w3.org/2005/Atom"}

_CC = re.compile(r"creativecommons\.org/licenses/([a-z-]+)/([0-9.]+)")
_ARXIV_LICENSE = re.compile(r"arxiv\.org/licenses/([a-z-]+)/")
_ARXIV_ID = re.compile(r"arxiv\.org/(?:abs|pdf)/([0-9]{4}\.[0-9]{4,5})(v[0-9]+)?")


@dataclass
class Match:
    """One paper's arXiv version."""

    key: str  # the roster entry's key
    arxiv_id: str  # with the version, e.g. ``2509.19771v7``
    arxiv_title: str
    authors: list[str]
    license: str = ""
    found_by: str = "arxiv"  # ``arxiv`` or ``openalex``


class Pacer:
    """Keeps requests at least ``interval`` seconds apart."""

    def __init__(self, interval: float = INTERVAL_S) -> None:
        self.interval = interval
        self._last = 0.0

    def wait(self) -> None:
        gap = self._last + self.interval - time.monotonic()
        if gap > 0:
            time.sleep(gap)
        self._last = time.monotonic()


def normalize(text: str) -> str:
    """Letters and digits only, lowercased, so punctuation and dashes do not matter."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def _last_names(authors: list[str]) -> set[str]:
    names = set()
    for author in authors:
        words = normalize(author).split()
        if words:
            names.add(words[-1])
    return names


def _search(entry: Entry, client: httpx.Client, pacer: Pacer) -> Match | None:
    """arXiv first; OpenAlex when arXiv is rate-limited or has no such paper.

    OpenAlex mirrors arXiv's metadata and is not rate-limited the same way, so
    a run keeps going through an arXiv block. Whichever answers, the title must
    match exactly and the authors must agree.
    """
    found = _search_arxiv(entry, client, pacer)
    return found or _search_openalex(entry, client, pacer)


def _search_arxiv(entry: Entry, client: httpx.Client, pacer: Pacer) -> Match | None:
    pacer.wait()
    try:
        response = http.get(
            client,
            API,
            params={"search_query": f'ti:"{entry.title}"', "max_results": 5},
            headers={"User-Agent": USER_AGENT},
            rate_limit=False,
        )
        response.raise_for_status()
    except httpx.HTTPError:
        return None
    root = ElementTree.fromstring(response.text)
    ours = _last_names(entry.authors)
    wanted = normalize(entry.title)
    for node in root.findall("a:entry", ATOM):
        title = " ".join((node.findtext("a:title", "", ATOM) or "").split())
        if normalize(title) != wanted:
            continue
        names = [
            (node.findtext("a:author/a:name", "", ATOM) or "").strip()
            for node in node.findall("a:author", ATOM)
        ]
        if not _authors_agree(ours, names):
            continue
        arxiv_id = node.findtext("a:id", "", ATOM).rsplit("/abs/", 1)[-1].strip()
        return Match(
            key=entry.key,
            arxiv_id=arxiv_id,
            arxiv_title=title,
            authors=[name for name in names if name],
            license=_license(arxiv_id, client, pacer),
        )
    return None


def _search_openalex(entry: Entry, client: httpx.Client, pacer: Pacer) -> Match | None:
    pacer.wait()
    try:
        response = http.get(
            client,
            OPENALEX,
            params={"filter": f'title.search:"{entry.title}"', "per-page": 5},
            headers={"User-Agent": USER_AGENT},
        )
        response.raise_for_status()
    except httpx.HTTPError:
        return None
    wanted = normalize(entry.title)
    ours = _last_names(entry.authors)
    for work in response.json().get("results") or []:
        title = " ".join((work.get("title") or "").split())
        if normalize(title) != wanted:
            continue
        names = [
            (item.get("author") or {}).get("display_name") or ""
            for item in work.get("authorships") or []
        ]
        if not _authors_agree(ours, names):
            continue
        # Any arXiv link the record carries: the abstract page or the PDF.
        plain = json.dumps(work)
        found = _ARXIV_ID.search(plain)
        if not found:
            continue
        arxiv_id = found.group(1) + (found.group(2) or "")
        return Match(
            key=entry.key,
            arxiv_id=arxiv_id,
            arxiv_title=title,
            authors=[name for name in names if name],
            license=_license(arxiv_id, client, pacer),
            found_by="openalex",
        )
    return None


def _authors_agree(ours: set[str], theirs_names: list[str]) -> bool:
    """Two shared surnames are the same author list; one can be a coincidence."""
    theirs = _last_names([name for name in theirs_names if name])
    return len(ours) <= 1 or len(ours & theirs) >= 2


def _license(arxiv_id: str, client: httpx.Client, pacer: Pacer) -> str:
    """The paper's licence, e.g. ``CC BY 4.0``; empty when not stated."""
    pacer.wait()
    try:
        page = http.get(
            client, ABS.format(id=arxiv_id), headers={"User-Agent": USER_AGENT}
        )
        page.raise_for_status()
    except httpx.HTTPError:
        return ""
    page_text = page.text
    if found := _CC.search(page_text):
        return f"CC {found.group(1).upper()} {found.group(2)}"
    if found := _ARXIV_LICENSE.search(page_text):
        return f"arXiv {found.group(1)} 1.0"
    return ""


def match(entries: list[Entry], cache: Path) -> list[Match]:
    """Match every entry not tried before; keep the cache in step with the disk."""
    path = cache / "matches.json"
    kept: dict[str, dict] = read_json(path, default={}) or {}
    todo = [entry for entry in entries if entry.key not in kept]
    # A licence read that failed earlier is retried here rather than kept empty.
    missing = [
        entry
        for entry in entries
        if kept.get(entry.key) and not kept[entry.key].get("license")
    ]
    if todo or missing:
        pacer = Pacer()
        with http.client() as client:
            for entry in todo:
                found = _search(entry, client, pacer)
                kept[entry.key] = asdict(found) if found else None
                write_json(path, kept)
            for entry in missing:
                kept[entry.key]["license"] = _license(
                    kept[entry.key]["arxiv_id"], client, pacer
                )
                write_json(path, kept)
    return [Match(**kept[entry.key]) for entry in entries if kept.get(entry.key)]
