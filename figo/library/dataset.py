"""The libraries and the dev set as a Hugging Face dataset (``figo library export``).

The public repository carries no third-party figures; this dataset carries
every figure and poster the user picked for the libraries, with its labels
and analysis:

    <out>/
      README.md                               the dataset card: sources, licenses, counts
      paper/records.jsonl                     every kept exemplar
      paper/images/<source>/<name>.png        its figure
      poster/records.jsonl                    every kept poster
      poster/images/<source>/<name>.jpg       its poster
      devset/                                 the dev set, as committed

Each record names the license its figure came under (:func:`figure_license`),
so a user of the dataset can tell what it may reuse; the card counts them.
Paper2Poster's papers and posters are downloaded by
``devset/paper2poster/fetch.py`` and stay out.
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
#: The dev set's benchmarks, and the paths under each that are downloaded
#: rather than committed.
DEVSET = {"figurebench": (), "paperbanana": (), "paper2poster": ("papers", "posters")}
#: The upload, for the person who owns the dataset (never run here).
UPLOAD = "hf upload <user>/<dataset> {out} . --repo-type=dataset"


def figure_license(origin: dict[str, Any]) -> str:
    """The figure's license as an SPDX-like id, or "" when it is unknown."""
    if dataset := DATASET_LICENSES.get(origin.get("dataset", "")):
        return dataset
    # paperdata records the paper's license as arXiv shows it, e.g. "CC BY 4.0".
    return str(origin.get("license", "")).strip().replace(" ", "-")


def export(
    papers: Library, posters: PosterLibrary, devset: Path, out: Path
) -> dict[str, int]:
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

    for name, downloaded in DEVSET.items():
        source = devset / name
        if source.is_dir():
            shutil.copytree(
                source,
                out / "devset" / name,
                ignore=lambda folder, _names, d=downloaded, s=source: [
                    n for n in d if Path(folder) == s
                ],
            )
            counts["devset_files"] += sum(
                1 for p in (out / "devset" / name).rglob("*") if p.is_file()
            )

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
pretty_name: Figo exemplar library and dev set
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

# Figo exemplar library and dev set

The data [Figo](https://github.com/jzx05/PaperHarness) retrieves from and is
evaluated on: other papers' method figures labeled by topic and structure,
with a read of how each is drawn; conference posters labeled by orientation
and layout; and the dev set. Every record was reviewed by a person.

| Part | Count |
|---|---|
| Method figures | {counts["figures"]} |
| Conference posters | {counts["posters"]} |
| Dev set files | {counts["devset_files"]} |

## Sources and licenses

Each record names the license its figure came under (`license`; empty when
the paper states none). Reuse a figure only as its license allows.

| License | Method figures |
|---|---|
{table}

- Figures from [FigureBench](https://huggingface.co/datasets/WestlakeNLP/FigureBench)
  (CC-BY-4.0) and [PaperBanana-Bench](https://huggingface.co/datasets/dwzhu/PaperBananaBench)
  (Apache-2.0) carry their dataset's license; the rest were picked from
  CCF-A 2026 papers and carry their paper's license.
- Posters were picked from ICLR and ICML 2026's conference sites, which state
  no license; `origin` links each to its poster and paper.
- The dev set comes from FigureBench (CC-BY-4.0), PaperBanana-Bench
  (Apache-2.0), and [Paper2Poster](https://huggingface.co/datasets/Paper2Poster/Paper2Poster)
  (MIT); `devset/paper2poster/fetch.py` downloads its papers and posters.

Figo's own work in this dataset (the labels, analyses, and reviews) is
under CC-BY-4.0.
"""
