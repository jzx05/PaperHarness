"""Filling the library: PaperBanana-Bench's reference split, and labeling.

PaperBanana-Bench (``dwzhu/PaperBananaBench`` on Hugging Face) splits its
method diagrams into ``test`` (the benchmark, 292) and ``ref`` (the
reference pool, 298). Only ``ref`` goes into the library: ``test`` is the
regression set, and seeing its figures would make the scores meaningless.
No ``ref`` paper is a ``test`` paper (checked by title, 2026-11-18).

The file is pinned to a commit and checked by its SHA-256. It downloads from
``HF_ENDPOINT`` (Hugging Face's own variable, e.g. a mirror), else
huggingface.co, and is kept under ``<home>/cache/library/``.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
from collections.abc import Callable, Mapping
from pathlib import Path

import httpx

from paperharness.library.search import contact_sheet
from paperharness.library.store import Exemplar, Library
from paperharness.library.taxonomy import STRUCTURES, TOPICS
from paperharness.utils.config import home_dir
from paperharness.utils.io import write_bytes_atomic
from paperharness.utils.logging import get_logger

logger = get_logger("library")

#: The reference split, pinned: dataset, commit, file, and its SHA-256.
PAPERBANANA_REF = (
    "dwzhu/PaperBananaBench",
    "2ac62aa3e9118d0ea8d169d00a8c3b0f05b9cb09",
    "data/diagram/ref-00000-of-00001.parquet",
    "bb571a58c01c58fae8288427719cd89bfb3fd58b4a9ff7f1a6ece89f243fa23c",
)
SOURCE = "paperbanana-ref"
#: Characters of the method section kept with an exemplar.
TEXT_CHARS = 2400
#: Figures labeled per question, so labeling ~300 figures takes ~30 questions.
LABEL_BATCH = 10

#: ``consult(prompt, files) -> answer``, as :data:`paperharness.planner.base.Consult`.
Consult = Callable[[str, Mapping[str, bytes]], str]


def import_paperbanana_ref(
    library: Library, *, transport: httpx.BaseTransport | None = None
) -> int:
    """Add the reference split to ``library``; returns how many figures were added.

    Each exemplar's topic is its PaperBanana category; :func:`label` reads
    its structure off the figure.
    """
    import pyarrow.parquet as pq
    from PIL import Image

    table = pq.read_table(io.BytesIO(_download(PAPERBANANA_REF, transport)))
    added = 0
    for row in table.to_pylist():
        picture = Image.open(io.BytesIO(row["image"]["bytes"])).convert("RGB")
        buffer = io.BytesIO()
        picture.save(buffer, format="PNG")
        exemplar = Exemplar(
            id=f"{SOURCE}/{row['id']}",
            paper=re.sub(r"\.pdf$", "", row["source_pdf"]),
            caption=row["visual_intent"],
            text=row["content"][:TEXT_CHARS],
            topics=[row["category"]],
            origin={
                "dataset": PAPERBANANA_REF[0],
                "revision": PAPERBANANA_REF[1],
                "category": row["category"],
                "section": row["method_section_title"],
            },
        )
        library.add(exemplar, buffer.getvalue())
        added += 1
    library.save()
    return added


def label(library: Library, consult: Consult, *, relabel: bool = False) -> int:
    """Read each exemplar's structure, and its topics where it has none, with
    a model, in batches.

    A batch is a few figures with their captions; the answer is one JSON
    object per figure. Unknown labels are dropped, so a figure keeps its old
    labels rather than gaining invented ones; topics a source gave (a
    PaperBanana category) stay.
    """
    pending = [e for e in library.all() if relabel or not e.structure]
    done = 0
    for start in range(0, len(pending), LABEL_BATCH):
        batch = pending[start : start + LABEL_BATCH]
        # One numbered sheet rather than a file per figure: the model reads one
        # image instead of choosing among ten files (given ten, it answered
        # from the captions alone).
        sheet = _jpeg(contact_sheet(library, batch, columns=2, first=0))
        try:
            answer = consult(_label_prompt(batch), {"figures.jpg": sheet})
        except Exception as exc:  # one failed batch must not cost the others
            logger.warning("labeling %s failed: %s", batch[0].id, exc)
            continue
        for index, labels in _parse_labels(answer).items():
            if index >= len(batch):
                continue
            exemplar = batch[index]
            topics = (
                exemplar.topics
                or [t for t in labels.get("topics", []) if t in TOPICS][:3]
            )
            structure = labels.get("structure")
            if topics and structure in STRUCTURES:
                exemplar.topics, exemplar.structure = topics, structure
                library.update(exemplar)
                done += 1
        library.save()  # after every batch, so an interruption keeps the work
    return done


def _label_prompt(batch: list[Exemplar]) -> str:
    topics = "\n".join(f"- {key}: {name}" for key, name in TOPICS.items())
    structures = "\n".join(f"- {key}: {about}" for key, about in STRUCTURES.items())
    figures = "\n".join(f"{i}: {e.caption[:300]}" for i, e in enumerate(batch))
    return (
        "Label each method figure of an AI paper. First read figures.jpg: the "
        "figures, each under its number. Judge the structure from the picture; the "
        "captions only help.\n\n"
        f"Topics (1 to 3 ids, primary first):\n{topics}\n\n"
        f"Structures (one id, how the figure is composed):\n{structures}\n\n"
        f"Figures and captions:\n{figures}\n\n"
        'Answer with JSON only: {"0": {"topics": [...], "structure": "..."}, ...}'
    )


def _jpeg(png: bytes) -> bytes:
    """A sheet as JPEG: a PNG of ten figures can pass 1 MB, the agent SDK's
    limit for one message."""
    from PIL import Image

    buffer = io.BytesIO()
    Image.open(io.BytesIO(png)).convert("RGB").save(buffer, format="JPEG", quality=85)
    return buffer.getvalue()


def _parse_labels(answer: str) -> dict[int, dict]:
    match = re.search(r"\{.*\}", answer, re.S)
    if not match:
        return {}
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return {}
    return {
        int(k): v for k, v in data.items() if str(k).isdigit() and isinstance(v, dict)
    }


def _download(
    pinned: tuple[str, str, str, str], transport: httpx.BaseTransport | None
) -> bytes:
    """The pinned file, from the cache or the Hub, checked by its hash.

    Raises:
        RuntimeError: If it cannot be downloaded intact.
    """
    dataset, revision, name, digest = pinned
    cache = home_dir() / "cache" / "library" / f"{digest[:16]}-{Path(name).name}"
    if cache.is_file() and _sha256(cache.read_bytes()) == digest:
        return cache.read_bytes()
    endpoint = os.environ.get("HF_ENDPOINT", "https://huggingface.co").rstrip("/")
    url = f"{endpoint}/datasets/{dataset}/resolve/{revision}/{name}"
    try:
        with httpx.Client(
            timeout=600, transport=transport, follow_redirects=True
        ) as client:
            response = client.get(url)
            response.raise_for_status()
    except httpx.HTTPError as exc:
        raise RuntimeError(
            f"cannot download {url}: {exc}; set HF_ENDPOINT to a mirror"
        ) from exc
    if _sha256(response.content) != digest:
        raise RuntimeError(f"{url} does not match the pinned file")
    write_bytes_atomic(cache, response.content)
    return response.content


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
