"""The libraries as a Hugging Face or ModelScope dataset (``figo library export``).

The public repository carries no third-party figures; this dataset carries
every figure and poster the user picked for the libraries, with its labels
and analysis:

    <out>/
      README.md                               the dataset card: sources, licenses, counts
      paper/records.jsonl                     every kept exemplar
      paper/images/<source>/<name>.png        its figure
      poster/records.jsonl                    every kept poster
      poster/images/<source>/<name>.jpg       its poster

Each record names the license its figure came under (:func:`figure_license`),
so a user of the dataset can tell what it may reuse; the card counts them.
"""

from __future__ import annotations

import json
import shutil
from collections import Counter
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from figo.library.posters import PosterLibrary
from figo.library.store import Library

#: The license each imported dataset is published under.
DATASET_LICENSES = {
    "WestlakeNLP/FigureBench": "CC-BY-4.0",
    "dwzhu/PaperBananaBench": "Apache-2.0",
}
#: The uploads, for the person who owns the dataset (never run here).
UPLOAD = (
    "`hf upload <user>/<dataset> {out} . --repo-type=dataset` (Hugging Face) or "
    "`modelscope upload <owner>/<dataset> {out} --repo-type dataset` (ModelScope)"
)


def figure_license(origin: dict[str, Any]) -> str:
    """The figure's license as an SPDX-like id, or "" when it is unknown."""
    if dataset := DATASET_LICENSES.get(origin.get("dataset", "")):
        return dataset
    # paperdata records the paper's license as arXiv shows it, e.g. "CC BY 4.0".
    return str(origin.get("license", "")).strip().replace(" ", "-")


def export(papers: Library, posters: PosterLibrary, out: Path) -> dict[str, int]:
    """Write the dataset to ``out`` (replacing what is there); returns its counts."""
    if out.exists():
        shutil.rmtree(out)
    counts: Counter[str] = Counter()

    rows = []
    for exemplar in sorted(papers.usable(), key=lambda e: e.id):
        image = f"images/{exemplar.id}.png"
        _copy(papers.image_path(exemplar.id), out / "paper" / image)
        rows.append(
            {
                **exemplar.to_dict(),
                "source": exemplar.source,
                "license": figure_license(exemplar.origin),
                "image": image,
            }
        )
    counts["figures"] = len(rows)
    _jsonl(out / "paper" / "records.jsonl", rows)

    poster_rows = []
    for poster in sorted(posters.usable(), key=lambda p: p.id):
        image = f"images/{poster.id}.jpg"
        _copy(posters.image_path(poster.id), out / "poster" / image)
        poster_rows.append({**poster.to_dict(), "image": image})
    counts["posters"] = len(poster_rows)
    _jsonl(out / "poster" / "records.jsonl", poster_rows)

    licenses = Counter(row["license"] or "unknown" for row in rows)
    (out / "README.md").write_text(_card(counts, licenses), encoding="utf-8")
    return dict(counts)


def _copy(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)


def _jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


def _card(counts: Counter[str], licenses: Counter[str]) -> str:
    table = "\n".join(
        f"| {license_} | {n} |" for license_, n in sorted(licenses.items())
    )
    return f"""---
license: other
license_name: per-record
pretty_name: Figo exemplar and poster libraries
task_categories:
- text-to-image
tags:
- scientific-figures
- method-figure
- posters
configs:
- config_name: paper
  data_files: paper/records.jsonl
- config_name: poster
  data_files: poster/records.jsonl
---

# Figo exemplar and poster libraries

The references [Figo](https://github.com/jzx05/PaperHarness) retrieves and
shows its image model: other papers' method figures labeled by topic and
structure, with a read of how each is drawn, and conference posters labeled
by orientation and layout. Every record was picked by a person.

| Part | Count |
|---|---|
| Method figures | {counts["figures"]} |
| Conference posters | {counts["posters"]} |

## Sources and licenses

Each record names the license its figure came under (`license`; empty when
the paper states none). Reuse a figure only as its license allows.

| License | Method figures |
|---|---|
{table}

- Figures from [FigureBench](https://huggingface.co/datasets/WestlakeNLP/FigureBench)
  (CC-BY-4.0) and [PaperBanana-Bench](https://huggingface.co/datasets/dwzhu/PaperBananaBench)
  (Apache-2.0) carry their dataset's license; the rest (`figo-ref`) were
  picked from CCF-A 2026 papers and carry their paper's license.
- Posters were picked from ICLR and ICML 2026's conference sites, which state
  no license; `origin` links each to its poster and paper.

Figo's own work in this dataset (the labels, analyses, and reviews) is
under CC-BY-4.0.
"""
