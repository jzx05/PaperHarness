"""How faithfully a redraw reproduces its original (``docs/edit.md``).

The judge sees the original and the reconstruction side by side and scores
how faithfully the second reproduces the first, 0 to 100, three times; the
mean is the score. Which figures a study runs on is :mod:`figo.evaluation.items`;
the edit pack's latest reconstruction is :mod:`figo.evaluation.reconstruct`.
"""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import httpx

from figo.evaluation.judge import Judge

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
