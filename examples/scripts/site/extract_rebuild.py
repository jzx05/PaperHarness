"""Copy one passed reconstruction into the showcase site, as one example of several.

Usage::

    python examples/scripts/site/extract_rebuild.py --pack <figure pack> \
        --out <site repository> --slug alignedgen --title "AlignedGen: ..."

Writes, for the example ``<slug>``:

- ``img/rebuild/<slug>/figure.svg``, with its fonts re-pointed at the site's
  ``fonts/`` and every other file it references copied beside it;
- ``img/rebuild/<slug>/original.jpg``, the image it was rebuilt from;
- ``data/rebuild/<slug>.json``: the source paper's title, every named part of
  the figure from the gate's scene at the delivered revision, and the verdict;

and adds the example to ``data/rebuild/index.json`` (or updates it in place).
A pack the gate did not pass is refused: the site shows only real, passed output.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

from PIL import Image

ORIGINAL_WIDTH = 1600
SLUG = re.compile(r"[a-z0-9][a-z0-9-]*")
# An inline SVG resolves url() and href against the page, not against the SVG file.
FONT_REF = re.compile(r"url\('assets/fonts/([^']+)'\)")
FILE_REF = re.compile(r'((?:xlink:)?href=")(assets/[^"]+)"')


def extract_rebuild(pack: Path, out: Path, slug: str, title: str) -> dict:
    """Copy ``pack``'s passed reconstruction into the site at ``out`` as ``slug``."""
    if not SLUG.fullmatch(slug):
        raise ValueError(f"slug must be lowercase letters, digits and dashes: {slug!r}")
    result = json.loads((pack / "pack.json").read_text(encoding="utf-8"))["result"]
    verdict = result["verdict"]
    if not verdict["passed"]:
        raise ValueError(f"{pack} did not pass the gate: {verdict['counts']}")
    revision = int(result["revision"])
    scene_path = pack / ".figo" / "revisions" / f"r{revision:03d}" / "scene.json"
    scene = json.loads(scene_path.read_text(encoding="utf-8"))

    target = out / "img" / "rebuild" / slug
    if target.exists():
        shutil.rmtree(target)  # an example is replaced whole, never merged
    target.mkdir(parents=True)
    site_base = f"img/rebuild/{slug}"

    svg = (pack / "figure.svg").read_text(encoding="utf-8")
    (out / "fonts").mkdir(parents=True, exist_ok=True)
    for font in FONT_REF.findall(svg):
        shutil.copyfile(pack / "assets" / "fonts" / font, out / "fonts" / font)
    for _, ref in FILE_REF.findall(svg):
        (target / ref).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(pack / ref, target / ref)
    svg = FONT_REF.sub(r"url('fonts/\1')", svg)
    svg = FILE_REF.sub(rf'\1{site_base}/\2"', svg)
    (target / "figure.svg").write_text(svg, encoding="utf-8")

    with Image.open(pack / "blueprint" / "blueprint.png") as image:
        image = image.convert("RGB")
        if image.width > ORIGINAL_WIDTH:
            height = round(image.height * ORIGINAL_WIDTH / image.width)
            image = image.resize((ORIGINAL_WIDTH, height), Image.Resampling.LANCZOS)
        image.save(target / "original.jpg", "JPEG", quality=86)
        original_size = list(image.size)

    data = {
        "slug": slug,
        "title": title,
        "canvas": scene["canvas"],
        "original": {"src": f"{site_base}/original.jpg", "size": original_size},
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
    data_dir = out / "data" / "rebuild"
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / f"{slug}.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    _add_to_index(data_dir / "index.json", slug, title, len(data["parts"]))
    return data


def _add_to_index(path: Path, slug: str, title: str, parts: int) -> None:
    """Keep each example once, in the order it was first added."""
    index = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []
    entry = {"slug": slug, "title": title, "parts": parts}
    for i, existing in enumerate(index):
        if existing["slug"] == slug:
            index[i] = entry
            break
    else:
        index.append(entry)
    path.write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Copy a passed reconstruction.")
    parser.add_argument("--pack", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="the site repository")
    parser.add_argument("--slug", required=True, help="the example's name in the site")
    parser.add_argument("--title", required=True, help="the source paper's title")
    args = parser.parse_args()
    data = extract_rebuild(args.pack, args.out, args.slug, args.title)
    print(f"{args.slug}: {len(data['parts'])} parts written to {args.out}")


if __name__ == "__main__":
    main()
