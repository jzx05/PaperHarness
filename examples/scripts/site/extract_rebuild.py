"""Copy one passed reconstruction into the showcase site.

Usage::

    python examples/scripts/site/extract_rebuild.py \
        --pack <figure pack of a reconstruction> --out <site repository>

Writes ``img/rebuild/figure.svg`` (its fonts re-pointed at the site's
``fonts/``), ``img/rebuild/original.jpg`` (the image it was rebuilt from), the
fonts it uses, and ``data/rebuild.json``: every named part of the figure from
the gate's scene at the delivered revision, and the gate's verdict. A pack the
gate did not pass is refused: the site shows only real, passed output.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

from PIL import Image

ORIGINAL_WIDTH = 1600


def extract_rebuild(pack: Path, out: Path) -> dict:
    """Copy ``pack``'s passed reconstruction into the site at ``out``."""
    result = json.loads((pack / "pack.json").read_text(encoding="utf-8"))["result"]
    verdict = result["verdict"]
    if not verdict["passed"]:
        raise ValueError(f"{pack} did not pass the gate: {verdict['counts']}")
    revision = int(result["revision"])
    scene_path = pack / ".figo" / "revisions" / f"r{revision:03d}" / "scene.json"
    scene = json.loads(scene_path.read_text(encoding="utf-8"))

    target = out / "img" / "rebuild"
    target.mkdir(parents=True, exist_ok=True)
    svg = (pack / "figure.svg").read_text(encoding="utf-8")
    # An inline SVG resolves url() against the page, so the fonts live in the site's fonts/.
    fonts = re.findall(r"url\('assets/fonts/([^']+)'\)", svg)
    svg = re.sub(r"url\('assets/fonts/([^']+)'\)", r"url('fonts/\1')", svg)
    (target / "figure.svg").write_text(svg, encoding="utf-8")
    (out / "fonts").mkdir(parents=True, exist_ok=True)
    for font in fonts:
        shutil.copyfile(pack / "assets" / "fonts" / font, out / "fonts" / font)

    with Image.open(pack / "blueprint" / "blueprint.png") as image:
        image = image.convert("RGB")
        if image.width > ORIGINAL_WIDTH:
            height = round(image.height * ORIGINAL_WIDTH / image.width)
            image = image.resize((ORIGINAL_WIDTH, height), Image.Resampling.LANCZOS)
        image.save(target / "original.jpg", "JPEG", quality=86)

    data = {
        "canvas": scene["canvas"],
        "parts": [
            {
                "id": o["id"],
                "role": o["role"],
                # The scene joins a text's runs (subscripts, superscripts) with " / ".
                "texts": [t.replace(" / ", "") for t in o.get("texts", [])],
                "bbox": o["bbox"],
            }
            for o in scene["objects"]
        ],
        "verdict": {
            "passed": True,
            "revision": revision,
            "errors": verdict["counts"]["error"],
            "warnings": verdict["counts"]["warning"],
            "classes": sorted(verdict["classes"]),
        },
    }
    (out / "data").mkdir(parents=True, exist_ok=True)
    (out / "data" / "rebuild.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description="Copy a passed reconstruction.")
    parser.add_argument("--pack", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="the site repository")
    args = parser.parse_args()
    data = extract_rebuild(args.pack, args.out)
    print(f"{len(data['parts'])} parts written to {args.out}")


if __name__ == "__main__":
    main()
