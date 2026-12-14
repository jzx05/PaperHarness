"""The sample as the figure task reads its datasets: ``test_meta.json``.

The shape is PaperBanana-Bench's: ``id``, ``split``, ``category``, ``content``
(the method section), ``visual_intent`` (the caption), the image and its size.
A difference in field names here would have to be undone by every consumer.
"""

from __future__ import annotations

from pathlib import Path


def build(manifest: dict, sample: Path) -> list[dict]:
    """One entry per figure in ``manifest``, images relative to ``sample``."""
    entries = []
    papers = {paper["arxiv_id"]: paper for paper in manifest.get("papers") or []}
    for figure in manifest.get("figures") or []:
        paper = papers[figure["id"].split("/")[1]]
        width, height = figure.get("width") or 0, figure.get("height") or 0
        entries.append(
            {
                "id": figure["id"],
                "split": "dev",
                "category": figure.get("topic") or "unknown",
                "source": "paperdata",
                "content": paper.get("method") or "",
                "visual_intent": figure.get("caption") or "",
                "path_to_gt_image": figure["image"],
                "width": round(width),
                "height": round(height),
                "rounded_ratio": _ratio(width, height),
                "arxiv": paper.get("arxiv_url"),
                "venue": paper.get("venue"),
                "license": paper.get("license") or "",
                "figure_number": figure.get("number"),
            }
        )
    return entries


def _ratio(width: float, height: float) -> str:
    if not (width and height):
        return ""
    value = width / height
    for name, candidate in (
        ("21:9", 21 / 9),
        ("16:9", 16 / 9),
        ("3:2", 1.5),
        ("4:3", 4 / 3),
        ("1:1", 1.0),
        ("3:4", 0.75),
        ("2:3", 2 / 3),
        ("9:16", 9 / 16),
    ):
        if abs(value - candidate) / candidate < 0.04:
            return name
    return f"{value:.2f}:1"
