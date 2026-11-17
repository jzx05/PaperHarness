"""The figure's text face, TeX Gyre Termes, as files a figure embeds.

Labels draw in Termes, a Times clone whose math companion typesets the
formulas (the ``tex-gyre-termes`` set), so text and math are one family. A
figure must not depend on the viewer's installed fonts, so each pack carries
copies under ``assets/fonts/`` and its SVG loads them with ``@font-face``
(:func:`font_face_css`); the PDF printed from it embeds them.

The faces ship in the checkout's ``fonts/`` already converted to TrueType:
Chromium prints Termes's own CFF outlines as Type 3 fonts, which the gate
rejects (``fonts/README.md`` says how they were made).
"""

from __future__ import annotations

import shutil
from pathlib import Path

from paperharness.utils.config import CHECKOUT

FONTS_DIR = CHECKOUT / "fonts"
#: The family the SVG names; the ``@font-face`` rules define it from the
#: pack's own files, and the fallbacks cover a viewer that ignores them.
FAMILY = "PH Termes"
FONT_FAMILY = f"{FAMILY}, TeX Gyre Termes, Times New Roman, serif"
#: The faces labels use, by CSS weight.
FACES = {400: "texgyretermes-regular.ttf", 700: "texgyretermes-bold.ttf"}
#: Termes's cap height in em (the "H" of the regular face): measured sizes,
#: read off another face's capitals, are converted with it.
CAP_EM = 0.662
#: Where a pack keeps its copies, relative to the pack.
PACK_DIR = "assets/fonts"


def install_fonts(pack_root: Path) -> None:
    """Copy the faces into the pack, where its ``@font-face`` rules point."""
    target = pack_root / PACK_DIR
    target.mkdir(parents=True, exist_ok=True)
    for name in FACES.values():
        if not (target / name).is_file():
            shutil.copyfile(FONTS_DIR / name, target / name)


def font_face_css() -> str:
    """``@font-face`` rules defining :data:`FAMILY` from the pack's copies."""
    return "".join(
        f"@font-face{{font-family:'{FAMILY}';font-weight:{weight};"
        f"src:url('{PACK_DIR}/{name}') format('truetype')}}"
        for weight, name in FACES.items()
    )
