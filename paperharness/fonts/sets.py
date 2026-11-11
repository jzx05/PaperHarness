"""Font sets for method figures: text + math font pairs.

Each :class:`FontSet` names a text font and its matching math font, both
installed in the toolbox image. :func:`get_font_set` returns one by name;
:data:`DEFAULT_FONT` is the fallback. The font choice is stored in the pack
and used by the TeX renderer (:mod:`paperharness.fonts.texrender`) and the
browser (:mod:`paperharness.canvas.render` injects the webfonts).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

#: Default font set: STIX Two (Times look, journal standard)
DEFAULT_FONT = "stix-two"


@dataclass(frozen=True)
class FontSet:
    """One text + math font pair for method figures."""

    #: Identifier used in config.toml and --font
    name: str
    #: Human-readable label shown in the specimen
    display_name: str
    #: Serif or sans-serif
    style: Literal["serif", "sans"]
    #: Text font filename (OTF) in the toolbox image
    text_font: str
    #: Math font filename (OTF) in the toolbox image
    math_font: str
    #: Absolute path to the text font's directory in the toolbox image
    text_font_dir: str
    #: Absolute path to the math font's directory in the toolbox image
    math_font_dir: str
    #: Text font filename for bold weight
    bold_font: str
    #: Text font filename for italic style
    italic_font: str
    #: Text font filename for bold italic
    bold_italic_font: str

    def text_font_path(self) -> str:
        """Full path to the text font file in the toolbox image."""
        return f"{self.text_font_dir}/{self.text_font}"

    def math_font_path(self) -> str:
        """Full path to the math font file in the toolbox image."""
        return f"{self.math_font_dir}/{self.math_font}"


# TeX Live 2025 font directories in the toolbox image
_LM = "/opt/texlive/texmf-dist/fonts/opentype/public/lm"
_LM_MATH = "/opt/texlive/texmf-dist/fonts/opentype/public/lm-math"
_NCM = "/opt/texlive/texmf-dist/fonts/opentype/public/newcomputermodern"
_STIX = "/opt/texlive/texmf-dist/fonts/opentype/public/stix2-otf"
_TG = "/opt/texlive/texmf-dist/fonts/opentype/public/tex-gyre"
_TGM = "/opt/texlive/texmf-dist/fonts/opentype/public/tex-gyre-math"
_LIB = "/opt/texlive/texmf-dist/fonts/opentype/public/libertinus-fonts"

# All available font sets, keyed by name
FONT_SETS: dict[str, FontSet] = {}


def _register(font: FontSet) -> FontSet:
    """Register a font set at module load time."""
    FONT_SETS[font.name] = font
    return font


# ---------------------------------------------------------------------------
# The 5 candidate font sets
# ---------------------------------------------------------------------------

LATIN_MODERN = _register(
    FontSet(
        name="latin-modern",
        display_name="Latin Modern",
        style="serif",
        text_font="lmroman10-regular.otf",
        math_font="latinmodern-math.otf",
        text_font_dir=_LM,
        math_font_dir=_LM_MATH,
        bold_font="lmroman10-bold.otf",
        italic_font="lmroman10-italic.otf",
        bold_italic_font="lmroman10-bolditalic.otf",
    )
)

NEW_COMPUTER_MODERN = _register(
    FontSet(
        name="new-computer-modern",
        display_name="New Computer Modern",
        style="serif",
        text_font="NewCM10-Book.otf",
        math_font="NewCMMath-Book.otf",
        text_font_dir=_NCM,
        math_font_dir=_NCM,
        bold_font="NewCM10-Bold.otf",
        italic_font="NewCM10-Italic.otf",
        bold_italic_font="NewCM10-BoldItalic.otf",
    )
)

STIX_TWO = _register(
    FontSet(
        name="stix-two",
        display_name="STIX Two",
        style="serif",
        text_font="STIXTwoText-Regular.otf",
        math_font="STIXTwoMath-Regular.otf",
        text_font_dir=_STIX,
        math_font_dir=_STIX,
        bold_font="STIXTwoText-Bold.otf",
        italic_font="STIXTwoText-Italic.otf",
        bold_italic_font="STIXTwoText-BoldItalic.otf",
    )
)

TEX_GYRE_TERMES = _register(
    FontSet(
        name="tex-gyre-termes",
        display_name="TeX Gyre Termes",
        style="serif",
        text_font="texgyretermes-regular.otf",
        math_font="texgyretermes-math.otf",
        text_font_dir=_TG,
        math_font_dir=_TGM,
        bold_font="texgyretermes-bold.otf",
        italic_font="texgyretermes-italic.otf",
        bold_italic_font="texgyretermes-bolditalic.otf",
    )
)

LIBERTINUS = _register(
    FontSet(
        name="libertinus",
        display_name="Libertinus",
        style="serif",
        text_font="LibertinusSerif-Regular.otf",
        math_font="LibertinusMath-Regular.otf",
        text_font_dir=_LIB,
        math_font_dir=_LIB,
        bold_font="LibertinusSerif-Bold.otf",
        italic_font="LibertinusSerif-Italic.otf",
        bold_italic_font="LibertinusSerif-BoldItalic.otf",
    )
)


def get_font_set(name: str | None) -> FontSet:
    """Return the font set by name, or the default.

    Args:
        name: Font set identifier, or None for the default.

    Returns:
        The requested font set.

    Raises:
        ValueError: If the name is not a registered font set.
    """
    if name is None:
        name = DEFAULT_FONT
    if name not in FONT_SETS:
        available = ", ".join(sorted(FONT_SETS))
        raise ValueError(f"unknown font set {name!r}; choose from {available}")
    return FONT_SETS[name]


def list_font_sets() -> list[FontSet]:
    """All registered font sets, in definition order."""
    return [
        LATIN_MODERN,
        NEW_COMPUTER_MODERN,
        STIX_TWO,
        TEX_GYRE_TERMES,
        LIBERTINUS,
    ]
