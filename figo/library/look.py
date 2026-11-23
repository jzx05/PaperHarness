"""A figure's palette as numbers, to find library figures colored like the ones
the user likes (``docs/retrieval.md``).

The palette is the share of the colored pixels in each of 12 hue bins, split
into pale fills and vivid accents: 24 numbers summing to 1. Paper (near-white,
grey) and dark ink carry no hue and are left out, so captions and margins do
not count. Of the looks tried (palette, lightness, whitespace, ink, edges,
stroke width), only the palette told the figures the user kept from the rest
by how close they are to the ones the user likes (AUC 0.61 on 140 labels,
2026-11-23).

The figures the user likes are pictures in ``<home>/preferences/liked/``;
they are matched, never sent to an image model.
"""

from __future__ import annotations

import io
from collections.abc import Sequence
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING, Any

from figo.utils.config import home_dir

if TYPE_CHECKING:
    from figo.library.store import Library

#: Longest side the picture is scaled to: hues survive any scale, and a
#: library of hundreds is read in about a minute.
SIDE = 320
HUES, BANDS = 12, 2
#: CIELAB chroma above which a pixel is colored, and above which it is vivid.
COLORED, VIVID = 12.0, 32.0
#: What the user's liked pictures may be.
SUFFIXES = (".png", ".jpg", ".jpeg")

Palette = list[float]


def palette(image: bytes) -> Palette:
    """The palette of a picture (PNG or JPEG bytes)."""
    import numpy as np
    from PIL import Image

    picture = Image.open(io.BytesIO(image)).convert("RGB")
    picture.thumbnail((SIDE, SIDE))
    a, b = _ab(np.asarray(picture, dtype=np.float64) / 255.0)
    chroma = np.hypot(a, b)
    colored = chroma >= COLORED
    hue = (np.degrees(np.arctan2(b[colored], a[colored])) + 360.0) % 360.0
    bins = (hue // (360.0 / HUES)).astype(int) * BANDS + (chroma[colored] >= VIVID)
    counts = np.bincount(bins, minlength=HUES * BANDS).astype(np.float64)
    return [round(float(x), 5) for x in counts / max(1.0, counts.sum())]


def distance(u: Sequence[float], v: Sequence[float]) -> float:
    """How differently two palettes are spread: 0 for the same, 1 for disjoint."""
    return sum(abs(x - y) for x, y in zip(u, v, strict=True)) / 2


def nearest(target: Sequence[float], liked: Sequence[Sequence[float]]) -> float:
    """The distance to the closest of the liked palettes: each liked figure
    draws in figures colored like itself, so liking several styles is fine."""
    return min((distance(target, other) for other in liked), default=1.0)


def liked_folder() -> Path:
    return home_dir() / "preferences" / "liked"


def liked_palettes(folder: Path | None = None) -> list[Palette]:
    """The palettes of the pictures the user likes; empty without any."""
    folder = folder or liked_folder()
    if not folder.is_dir():
        return []
    files = sorted(p for p in folder.iterdir() if p.suffix.lower() in SUFFIXES)
    return [_palette_of(p, p.stat().st_mtime_ns) for p in files]


@cache
def _palette_of(path: Path, mtime_ns: int) -> Palette:
    """One liked picture's palette, read again only when the file changes."""
    return palette(path.read_bytes())


def _ab(rgb: Any) -> tuple[Any, Any]:
    """The a* and b* of sRGB (0..1) in CIELAB under D65; lightness is not needed."""
    import numpy as np

    linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    xyz = (
        linear
        @ np.array(
            [
                [0.4124, 0.3576, 0.1805],
                [0.2126, 0.7152, 0.0722],
                [0.0193, 0.1192, 0.9505],
            ]
        ).T
    )
    xyz /= np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16.0 / 116.0)
    return 500.0 * (f[..., 0] - f[..., 1]), 200.0 * (f[..., 1] - f[..., 2])


def index(library: Library, *, redo: bool = False) -> int:
    """Read the palette of every kept figure that has none; returns how many."""
    pending = [e for e in library.usable() if redo or not e.palette]
    for exemplar in pending:
        exemplar.palette = palette(library.image_path(exemplar.id).read_bytes())
    if pending:
        library.save()
    return len(pending)
