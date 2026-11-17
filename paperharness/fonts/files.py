"""The figure's text face, TeX Gyre Termes, as files a figure can embed.

Labels draw in Termes, a Times clone whose math companion typesets the
formulas (the ``tex-gyre-termes`` set), so text and math are one family.
A figure must not depend on the viewer's installed fonts, so each pack
carries copies under ``assets/fonts/`` and its SVG loads them with
``@font-face`` (:func:`font_face_css`); the PDF printed from it embeds them.

Termes ships as OpenType with CFF outlines, which Chromium prints as Type 3
fonts: the gate rejects those, as do conference checkers (IEEE PDF eXpress).
So the faces are converted once to TrueType outlines (fontTools), which
Chromium embeds as ordinary subset TrueType fonts with their text intact.

The checkout ships the converted faces in ``fonts/`` (``<home>/fonts/``,
GUST Font License, which allows redistribution), so a run needs neither TeX
nor the network for them. Without them (another ``PAPERHARNESS_HOME``), the
OpenType files come from the local TeX tree or CTAN, pinned to version 2.004
by their hashes, and are converted and cached there.
"""

from __future__ import annotations

import hashlib
import io
import shutil
import subprocess
from pathlib import Path

import httpx

from paperharness.utils.config import home_dir
from paperharness.utils.io import write_bytes_atomic

#: The family the SVG names; the ``@font-face`` rules define it from the
#: pack's own files, and the fallbacks cover a viewer that ignores them.
FAMILY = "PH Termes"
FONT_FAMILY = f"{FAMILY}, TeX Gyre Termes, Times New Roman, serif"
#: The faces labels use, by CSS weight: the OpenType file and its SHA-256
#: (version 2.004). Packs hold them converted, as ``.ttf``.
FACES = {
    400: ("texgyretermes-regular.otf", "cc3fe7c707b81428d23d54df3eadd9228a2bf6a4d43125d94df56f5f63134659"),
    700: ("texgyretermes-bold.otf", "2fb3e952065fa153c7e4e64e04b98b9d79225739b6025aa3f0f0782d299ff61e"),
}  # fmt: skip
CTAN = "https://mirrors.ctan.org/fonts/tex-gyre/opentype/"
#: Termes's cap height in em (the "H" of the regular face): measured sizes,
#: read off another face's capitals, are converted with it.
CAP_EM = 0.662
#: Where a pack keeps its copies, relative to the pack.
PACK_DIR = "assets/fonts"


def font_files(
    *, cache_dir: Path | None = None, transport: httpx.BaseTransport | None = None
) -> dict[int, Path]:
    """The Termes faces as TrueType files, by weight, made once if need be.

    Raises:
        RuntimeError: If a face cannot be found or downloaded intact.
    """
    cache = cache_dir or home_dir() / "fonts"
    found = {}
    for weight, (name, digest) in FACES.items():
        path = cache / _ttf(name)
        if not path.is_file():
            data = _local_tex(name) or _download(name, transport)
            if _sha256(data) != digest:
                raise RuntimeError(
                    f"{name} does not match the pinned TeX Gyre Termes 2.004"
                )
            write_bytes_atomic(path, _to_truetype(data))
        found[weight] = path
    return found


def install_fonts(pack_root: Path, *, cache_dir: Path | None = None) -> None:
    """Copy the faces into the pack, where its ``@font-face`` rules point.

    Raises:
        RuntimeError: If a face cannot be found or downloaded intact.
    """
    target = pack_root / PACK_DIR
    if all((target / _ttf(name)).is_file() for name, _ in FACES.values()):
        return
    target.mkdir(parents=True, exist_ok=True)
    for path in font_files(cache_dir=cache_dir).values():
        shutil.copyfile(path, target / path.name)


def font_face_css() -> str:
    """``@font-face`` rules defining :data:`FAMILY` from the pack's copies."""
    return "".join(
        f"@font-face{{font-family:'{FAMILY}';font-weight:{weight};"
        f"src:url('{PACK_DIR}/{_ttf(name)}') format('truetype')}}"
        for weight, (name, _) in FACES.items()
    )


def _ttf(name: str) -> str:
    return Path(name).with_suffix(".ttf").name


def _to_truetype(otf: bytes) -> bytes:
    """An OpenType-CFF font with its outlines converted to TrueType quadratics.

    Cubic curves become quadratic ones within 1 font unit (a thousandth of
    an em, invisible at any size). TrueType winds outer contours clockwise,
    CFF counterclockwise, hence ``reverse_direction``.
    """
    from fontTools.pens.cu2quPen import Cu2QuPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    from fontTools.ttLib import TTFont, newTable

    font = TTFont(io.BytesIO(otf))
    glyphs, order = font.getGlyphSet(), font.getGlyphOrder()
    outlines = {}
    for name in order:
        pen = TTGlyphPen(glyphs)
        glyphs[name].draw(Cu2QuPen(pen, max_err=1.0, reverse_direction=True))
        outlines[name] = pen.glyph()
    for table in ("CFF ", "VORG"):
        if table in font:
            del font[table]
    glyf = newTable("glyf")
    glyf.glyphOrder, glyf.glyphs = order, outlines
    font["glyf"], font["loca"] = glyf, newTable("loca")
    # maxp 1.0 carries the TrueType limits; they are recomputed on save,
    # except the hinting ones, which stay zero (the glyphs have no hints).
    maxp = font["maxp"]
    maxp.tableVersion = 0x00010000
    for field in (
        "maxTwilightPoints", "maxStorage", "maxFunctionDefs", "maxInstructionDefs",
        "maxStackElements", "maxSizeOfInstructions", "maxComponentElements",
    ):  # fmt: skip
        setattr(maxp, field, 0)
    maxp.maxZones = 1
    font["head"].glyphDataFormat = 0
    # post 2.0 names the glyphs, which CFF did in its own table.
    post = font["post"]
    post.formatType, post.extraNames, post.mapping = 2.0, [], {}
    post.glyphOrder = order
    font.sfntVersion = "\x00\x01\x00\x00"
    buffer = io.BytesIO()
    font.save(buffer)
    return buffer.getvalue()


def _local_tex(name: str) -> bytes | None:
    """The file from the local TeX tree, if ``kpsewhich`` finds it."""
    try:
        found = subprocess.run(
            ["kpsewhich", name], capture_output=True, text=True, timeout=30, check=False
        ).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return None
    return Path(found).read_bytes() if found and Path(found).is_file() else None


def _download(name: str, transport: httpx.BaseTransport | None) -> bytes:
    try:
        with httpx.Client(
            timeout=60, transport=transport, follow_redirects=True
        ) as client:
            response = client.get(CTAN + name)
            response.raise_for_status()
    except httpx.HTTPError as exc:
        raise RuntimeError(f"cannot download {name} from CTAN: {exc}") from exc
    return response.content


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
