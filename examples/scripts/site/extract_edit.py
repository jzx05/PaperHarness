"""Copy one kept edit round into the showcase site.

Usage::

    python examples/scripts/site/extract_edit.py --pack <edit pack> \
        --out <site repository>

Writes ``img/edit/before.jpg`` and ``img/edit/after.jpg`` (the image before the
round and the version it kept, 1600 px wide) and ``data/edit.json``: the
request in the user's own words, the plan's summary and changes (regions in the
original image's pixels), the image model, and how many rounds it took. A pack
with no kept round is refused: the site shows only an edit the gate passed and
the user kept.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image

IMAGE_WIDTH = 1600


def extract_edit(pack: Path, out: Path) -> dict:
    """Copy ``pack``'s last kept round into the site at ``out``."""
    meta = json.loads((pack / "edit.json").read_text(encoding="utf-8"))
    kept = [v for v in meta["versions"] if v.get("passed") and v.get("round")]
    if not kept:
        raise ValueError(f"{pack} has no kept round")
    after = kept[-1]
    before = meta["versions"][meta["versions"].index(after) - 1]
    folder = pack / after["round"]
    plan = json.loads((folder / "plan.json").read_text(encoding="utf-8"))
    attempts = json.loads((folder / "round.json").read_text(encoding="utf-8"))[
        "attempts"
    ]
    rounds = [r["folder"] for r in meta["rounds"]].index(after["round"]) + 1

    target = out / "img" / "edit"
    target.mkdir(parents=True, exist_ok=True)
    size = None
    for name, version in (("before", before), ("after", after)):
        with Image.open(pack / version["image"]) as image:
            size = list(image.size)
            image = image.convert("RGB")
            height = round(image.height * IMAGE_WIDTH / image.width)
            image = image.resize((IMAGE_WIDTH, height), Image.Resampling.LANCZOS)
            image.save(target / f"{name}.jpg", "JPEG", quality=88)

    data = {
        "request": plan["request"],
        "summary": plan["summary"],
        "changes": [
            {"id": c["id"], "target": c["target"], "region": c["region"]}
            for c in plan["changes"]
        ],
        "model": attempts[-1]["model"],
        "rounds": rounds,
        "size": size,
        "before": "img/edit/before.jpg",
        "after": "img/edit/after.jpg",
    }
    (out / "data").mkdir(parents=True, exist_ok=True)
    (out / "data" / "edit.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description="Copy a kept edit round.")
    parser.add_argument("--pack", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="the site repository")
    args = parser.parse_args()
    data = extract_edit(args.pack, args.out)
    print(f"{data['request']}: written to {args.out}")


if __name__ == "__main__":
    main()
