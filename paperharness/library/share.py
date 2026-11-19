"""Reviewing the library away from the dashboard: a folder a friend opens in a
browser, and the verdicts they send back.

:func:`export_review` writes a self-contained folder: ``review.html`` (the
page, :file:`review.html` beside this module), ``data.js`` (the figures, in
review order), ``thumbs/`` (small JPEGs for the grid), and ``images/`` (the
originals, opened at full size). It needs no server: the page reads
``data.js`` from a ``<script>`` tag, which works from ``file://``. The
reviewer's verdicts stay in their browser until they export them as JSON;
:func:`apply_verdicts` writes that file into the library.
"""

from __future__ import annotations

import io
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from paperharness.library.quality import doubt, flags
from paperharness.library.store import Exemplar, Library
from paperharness.utils.io import (
    read_json,
    write_bytes_atomic,
    write_text_atomic,
)

PAGE = Path(__file__).with_name("review.html")
#: Longest edge of a grid thumbnail, in pixels: enough to judge the drawing,
#: small enough that a page of 48 loads at once.
THUMB_EDGE = 480


def export_review(library: Library, out: Path) -> int:
    """Write the review folder for every figure in ``library``; returns how many."""
    figures = sorted(library.all(), key=lambda e: doubt(e.quality))
    # Decoding and encoding release the GIL, so threads use every core.
    with ThreadPoolExecutor() as pool:
        records = list(pool.map(lambda e: _export(library, e, out), figures))
    payload = json.dumps(records, ensure_ascii=False)
    write_text_atomic(out / "data.js", f"window.FIGURES = {payload};\n")
    write_text_atomic(out / "review.html", PAGE.read_text(encoding="utf-8"))
    return len(records)


def _export(library: Library, exemplar: Exemplar, out: Path) -> dict[str, Any]:
    """Copy one figure, write its thumbnail, and return its record."""
    from PIL import Image

    source = library.image_path(exemplar.id)
    relative = source.relative_to(library.root)
    image, thumb = (
        Path("images") / relative,
        Path("thumbs") / relative.with_suffix(".jpg"),
    )
    data = source.read_bytes()
    write_bytes_atomic(out / image, data)
    with Image.open(io.BytesIO(data)) as picture:
        # Shrink before converting, so the conversion runs on the small image.
        picture.thumbnail((THUMB_EDGE, THUMB_EDGE))
        buffer = io.BytesIO()
        picture.convert("RGB").save(buffer, format="JPEG", quality=85)
    write_bytes_atomic(out / thumb, buffer.getvalue())
    return {
        "id": exemplar.id, "source": exemplar.source, "paper": exemplar.paper,
        "caption": exemplar.caption, "flags": flags(exemplar.quality),
        "thumb": thumb.as_posix(), "image": image.as_posix(),
    }  # fmt: skip


def apply_verdicts(library: Library, path: Path) -> dict[str, int]:
    """Write an exported verdict file into ``library``; returns what was applied."""
    return library.review(read_json(path).get("verdicts", {}))
