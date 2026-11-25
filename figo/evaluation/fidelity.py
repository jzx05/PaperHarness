"""Reconstruction fidelity: which images to reconstruct, and how alike the
judge finds a reconstruction and its original (``docs/edit.md``).

Items are test figures of the two benches, named ``<bench>/<id>``:
``paperbanana/test_12`` or ``figurebench/2212.09561``. A run reconstructs
the image with ``/figo-edit <image> --svg-only``; the report reads the
fidelity the run measured itself (text recall, positions, crops) and, when
asked, the judge's score. The judge sees the original and the
reconstruction side by side and scores how faithfully the second reproduces
the first, 0 to 100, three times; the mean is the score.

The test figures carry no layout labels, so the sample is spread over
PaperBanana's four topics and drawn at random (seeded) from FigureBench.
"""

from __future__ import annotations

import json
import random
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import httpx

from figo.evaluation.judge import Judge
from figo.utils.config import home_dir
from figo.utils.io import read_json

#: The benches, by the prefix of their items' names.
BENCHES = {
    "paperbanana": Path("devset") / "paperbanana",
    "figurebench": Path("devset") / "figurebench",
}
#: How many times the judge scores one reconstruction; the mean is kept.
REPEATS = 3
TIMEOUT_S = 300.0

SYSTEM = """\
You compare two images of one scientific figure: the original, and a redraw
of it made to be edited. Judge only how faithfully the redraw reproduces the
original, not which is better designed."""

QUESTION = """\
Image 1 is the original; image 2 is the redraw. Score from 0 to 100 how
faithfully image 2 reproduces image 1: the same elements, each in its place
and size; the same text, word for word; the same colors, line styles, arrows,
and font. 100 means a reader could not tell them apart; 50 means the
structure is right but many details differ; 0 means it is another figure.
Answer with one JSON object and nothing else, e.g.
{"score": 82, "differences": ["The legend's swatches are missing.", "Arrows are thinner."]}
List at most five differences, the largest first."""


def image_of(item_id: str) -> Path:
    """The original figure of ``item_id``.

    Raises:
        ValueError: If the bench or the id is unknown.
    """
    bench, _, name = item_id.partition("/")
    if bench not in BENCHES:
        raise ValueError(
            f"{item_id!r}: name items <bench>/<id>, bench one of {sorted(BENCHES)}"
        )
    root = home_dir() / BENCHES[bench]
    meta = {m["id"]: m for m in read_json(root / "test_meta.json")}
    if name not in meta:
        raise ValueError(f"{name!r} is not in {bench}'s test split")
    # PaperBanana's metadata names the figure by its paper (images/<title>.jpg),
    # but the checkout keeps it as gt/<id>.<ext>; FigureBench's names gt/ already.
    given = root / meta[name]["path_to_gt_image"]
    kept = sorted((root / "gt").glob(f"{name}.*"))
    if given.is_file():
        return given
    if kept:
        return kept[0]
    raise ValueError(f"{item_id}: no figure at {given} or {root / 'gt'}/{name}.*")


def sample(per_bench: int, seed: int = 0) -> list[str]:
    """``per_bench`` items of each bench: PaperBanana's spread over its topics,
    FigureBench's at random; the same seed gives the same items."""
    rng = random.Random(seed)
    items = []
    paperbanana = read_json(home_dir() / BENCHES["paperbanana"] / "test_meta.json")
    topics: dict[str, list[str]] = {}
    for m in paperbanana:
        topics.setdefault(m["category"], []).append(m["id"])
    for ids in topics.values():
        rng.shuffle(ids)
    # Round-robin over the topics, so each holds about a quarter.
    queues = [topics[t] for t in sorted(topics)]
    while len(items) < per_bench and any(queues):
        for queue in queues:
            if queue and len(items) < per_bench:
                items.append(f"paperbanana/{queue.pop()}")
    figurebench = [
        m["id"]
        for m in read_json(home_dir() / BENCHES["figurebench"] / "test_meta.json")
    ]
    items += [f"figurebench/{i}" for i in rng.sample(figurebench, per_bench)]
    return items


def judge_fidelity(
    judge: Judge,
    original: bytes,
    redraw: bytes,
    *,
    repeats: int = REPEATS,
    transport: httpx.BaseTransport | None = None,
) -> dict[str, Any]:
    """The judge's scores of ``redraw`` against ``original``: each repeat's
    score and differences, and their mean (``None`` if no repeat answered)."""
    parts = [
        QUESTION,
        "Image 1 (the original):",
        original,
        "Image 2 (the redraw):",
        redraw,
    ]

    def ask(_: int) -> dict[str, Any]:
        try:
            with httpx.Client(timeout=TIMEOUT_S, transport=transport) as client:
                return parse(judge.ask(SYSTEM, parts, client))
        except (httpx.HTTPError, ValueError, KeyError, IndexError) as exc:
            return {"score": None, "error": f"{type(exc).__name__}: {exc}"[:300]}

    with ThreadPoolExecutor(repeats) as pool:
        runs = list(pool.map(ask, range(repeats)))
    scores = [r["score"] for r in runs if r.get("score") is not None]
    return {
        "runs": runs,
        "score": round(sum(scores) / len(scores), 1) if scores else None,
    }


def parse(text: str) -> dict[str, Any]:
    """``{"score", "differences"}`` from the judge's answer: its last JSON object
    with a score between 0 and 100.

    Raises:
        ValueError: If the answer holds none.
    """
    decoder = json.JSONDecoder()
    for start in reversed([i for i, char in enumerate(text) if char == "{"]):
        try:
            value, _ = decoder.raw_decode(text, start)
        except json.JSONDecodeError:
            continue
        score = value.get("score") if isinstance(value, dict) else None
        if isinstance(score, (int, float)) and 0 <= score <= 100:
            differences = [str(d) for d in value.get("differences") or []][:5]
            return {"score": float(score), "differences": differences}
    raise ValueError(f"the judge's answer holds no score: {text[:200]!r}")


def svg_pack_of(edit_pack: Path) -> Path | None:
    """The figure pack of an edit pack's latest reconstruction, if any."""
    versions = sorted((edit_pack / "svg").glob("v*"), key=lambda p: int(p.name[1:]))
    return versions[-1] if versions else None


def is_reconstruction(item_ids: Sequence[str]) -> bool:
    """Whether a batch's items are reconstructions (``<bench>/<id>``), not
    PaperBanana ideas; one batch is all one or all the other.

    Raises:
        ValueError: If it mixes the two.
    """
    kinds = {"/" in i for i in item_ids}
    if len(kinds) > 1:
        raise ValueError("a batch is all reconstructions (<bench>/<id>) or all ideas")
    return kinds == {True}
