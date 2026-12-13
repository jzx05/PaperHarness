"""Build the review page for the exemplar library.

Reads ``library/paper/index.json`` (PaperBananaBench's reference set and the
figurebench dev set; never the test sets under ``devset/``), and writes
``manifest.js`` and one thumbnail per figure next to this file. Each card
starts from the figure's current ``review`` in the index.

    python library/paper/review/build.py
"""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
LIBRARY = HERE.parent
THUMB_SIDE = 720
QUALITY = 80
# Some reference figures are very large scans; they are ours, not untrusted input.
Image.MAX_IMAGE_PIXELS = None


def image_path(record: dict) -> Path:
    """``<topic>/<source>/<name>.png``, or ``unlabeled/...`` with no topic (see figo/library/store.py)."""
    source, name = record["id"].split("/", 1)
    topic = (record.get("topics") or ["unlabeled"])[0]
    return LIBRARY / topic / source / f"{name}.png"


def thumbnail(record: dict, image: Path) -> str:
    name = record["id"].replace("/", "-") + ".jpg"
    target = HERE / "thumbs" / name
    if not target.is_file():
        target.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(image) as picture:
            picture = picture.convert("RGB")
            picture.thumbnail((THUMB_SIDE, THUMB_SIDE))
            picture.save(target, "JPEG", quality=QUALITY)
    return f"thumbs/{name}"


def main() -> None:
    records = json.loads((LIBRARY / "index.json").read_text(encoding="utf-8"))
    figures, missing = [], []
    for record in records:
        image = image_path(record)
        if not image.is_file():
            missing.append(record["id"])
            continue
        figures.append(
            {
                "id": record["id"],
                "dataset": record["id"].split("/", 1)[0],
                "title": record.get("paper") or record["id"],
                "caption": record.get("caption") or "",
                "category": ", ".join(record.get("topics") or []),
                "structure": record.get("structure") or "",
                "review": record.get("review") or "",
                # The page sits in library/paper/review/, so the figure is one level up.
                "image": "../" + image.relative_to(LIBRARY).as_posix(),
                "thumb": thumbnail(record, image),
            }
        )
    payload = json.dumps(figures, ensure_ascii=False)
    (HERE / "manifest.js").write_text(f"window.FIGURES = {payload};\n", encoding="utf-8")
    by_source: dict[str, int] = {}
    for figure in figures:
        by_source[figure["dataset"]] = by_source.get(figure["dataset"], 0) + 1
    print(f"{len(figures)} figures: {by_source}")
    if missing:
        print(f"{len(missing)} records have no image file, e.g. {missing[:3]}")
    print(f"page: {HERE / 'index.html'}")


if __name__ == "__main__":
    main()
