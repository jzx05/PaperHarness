"""Extract the showcase run's facts and pictures for the README.

Usage::

    python examples/scripts/readme_replay/extract.py \
        --figure <figure pack> --chosen c3 --out docs/assets/showcase

Reads the figure pack's ``pack.json`` and its blueprint candidates, and
writes ``run.json`` and each candidate as a JPEG for the web. Nothing of the
paper's text is copied: the pack's input and extraction stay where they are.

The showcase is CoPDT (NeurIPS 2025), drawn in the E1 experiment's redraw
with ``gemini-3-pro-image``. That run recorded no pick, so ``--chosen`` names
the candidate the user picked for the README; ``run.json`` keeps both the
pick and figo's own recommendation (its screening order), and the README
says which is which. The pack stores no title, authors, or venue (the run
started from a benchmark's method text), so those are constants here.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image

# figo's own screening order (the recommendation the pick question shows).
from figo.figure.blueprint import _ranked as ranked

TITLE = (
    "Adaptable Safe Policy Learning from Multi-task Data with Constraint "
    "Prioritized Decision Transformer"
)
SHORT = "CoPDT"
AUTHORS = "Ruiqi Xue, Ziqian Zhang, Lihe Li, Cong Guan, Lei Yuan, Yang Yu"
VENUE = "NeurIPS 2025"
#: The paper has no arXiv record; its NeurIPS page is the link.
URL = "https://neurips.cc/virtual/2025/loc/san-diego/poster/118870"
#: The stages a /figo-paper run shows, as figo/figure/pipeline.py announces them.
STAGES = ["prepare", "spec", "style", "blueprint", "deliver"]
#: README pictures: wide enough for a retina README column, small enough to load.
WIDTH = 1600
QUALITY = 85


def _minutes(sessions: list[dict], phase: str) -> int:
    seconds = next(s["elapsed_s"] for s in sessions if s["phase"] == phase)
    return round(seconds / 60)


def _jpeg(source: Path, target: Path) -> None:
    """``source`` flattened on white, scaled to ``WIDTH`` px wide."""
    with Image.open(source) as im:
        im = im.convert("RGBA")
        white = Image.new("RGBA", im.size, "white")
        flat = Image.alpha_composite(white, im).convert("RGB")
        height = round(flat.height * WIDTH / flat.width)
        flat.resize((WIDTH, height), Image.Resampling.LANCZOS).save(
            target, "JPEG", quality=QUALITY, optimize=True, progressive=True
        )


def extract(figure: Path, chosen: str, out: Path) -> dict:
    meta = json.loads((figure / "pack.json").read_text(encoding="utf-8"))
    drawn = meta["blueprint"]["candidates"]
    if chosen not in {c["name"] for c in drawn}:
        raise SystemExit(f"{chosen} is not one of the pack's candidates")
    recommended = ranked(drawn)[0]["name"]
    candidates = []
    models = set()
    out.mkdir(parents=True, exist_ok=True)
    for c in drawn:
        image = f"{c['name']}.jpg"
        _jpeg(figure / c["image"], out / image)
        models.add(c["model"])
        screening = c.get("screening") or {}
        candidates.append({
            "name": c["name"], "image": image,
            "labels_found": len(screening.get("found", [])),
            "labels": screening.get("labels"),
            "chosen": c["name"] == chosen, "recommended": c["name"] == recommended,
        })  # fmt: skip
    if len(models) != 1:
        raise SystemExit(f"expected one image model, found {sorted(models)}")
    run = {
        "title": TITLE,
        "short": SHORT,
        "authors": AUTHORS,
        "venue": VENUE,
        "url": URL,
        "model": models.pop(),
        "candidates": sorted(candidates, key=lambda c: c["name"]),
        "spec_minutes": _minutes(meta["sessions"], "spec"),
        "style_minutes": _minutes(meta["sessions"], "style"),
        "stages": STAGES,
    }
    (out / "run.json").write_text(
        json.dumps(run, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return run


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--figure", type=Path, required=True, help="the figure pack")
    parser.add_argument(
        "--chosen", required=True, help="the candidate the README shows as picked"
    )
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run = extract(args.figure, args.chosen, args.out)
    for c in run["candidates"]:
        size = (args.out / c["image"]).stat().st_size
        marks = [m for m in ("chosen", "recommended") if c[m]]
        print(f"{c['image']}: {size // 1000} KB  {', '.join(marks)}")


if __name__ == "__main__":
    main()
