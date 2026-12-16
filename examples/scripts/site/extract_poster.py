"""Copy one poster Figo made into the showcase site.

Usage::

    python examples/scripts/site/extract_poster.py --pack <poster pack> \
        --out <site repository>

Writes ``img/poster/poster.jpg`` (the printed page rendered 1800 px wide),
``img/poster/poster.pdf`` (the poster itself, for download), and
``data/poster.json``: the paper's title and authors, the template the user
picked, and how long the run took. A poster the gate did not pass, or one that
printed on more than one page, is refused.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

IMAGE_WIDTH = 1800


def extract_poster(pack: Path, out: Path) -> dict:
    """Copy ``pack``'s printed poster into the site at ``out``."""
    import pymupdf

    meta = json.loads((pack / "pack.json").read_text(encoding="utf-8"))
    fill = meta.get("fill") or {}
    if not fill.get("passed"):
        raise ValueError(f"{pack} did not pass the poster gate")
    pdf = pymupdf.open(pack / "poster.pdf")
    if pdf.page_count != 1:
        raise ValueError(f"poster.pdf has {pdf.page_count} pages, not one")

    target = out / "img" / "poster"
    target.mkdir(parents=True, exist_ok=True)
    page = pdf[0]
    zoom = IMAGE_WIDTH / page.rect.width
    pixmap = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom))
    pixmap.save(target / "poster.jpg", jpg_quality=85)
    shutil.copyfile(pack / "poster.pdf", target / "poster.pdf")

    header = json.loads((pack / "header.json").read_text(encoding="utf-8"))
    template = meta["template"]
    orientation, layout = template["layout"].split("-", 1)
    seconds = sum(s.get("elapsed_s", 0) for s in meta.get("sessions", []))
    data = {
        "title": header["title"],
        # The header holds HTML for the poster's author line (superscripts).
        "authors": re.sub(r"<sup>.*?</sup>|<[^>]+>", "", header["authors"]),
        "orientation": orientation,
        "layout": layout,
        "style": template["style"],
        "theme": template["theme"],
        "rounds": fill["rounds"],
        "minutes": round(seconds / 60),
        "image": "img/poster/poster.jpg",
        "pdf": "img/poster/poster.pdf",
        "size": [pixmap.width, pixmap.height],
    }
    (out / "data").mkdir(parents=True, exist_ok=True)
    (out / "data" / "poster.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description="Copy a poster Figo made.")
    parser.add_argument("--pack", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="the site repository")
    args = parser.parse_args()
    data = extract_poster(args.pack, args.out)
    print(f"{data['title']}: written to {args.out}")


if __name__ == "__main__":
    main()
