"""Font management and LaTeX formula rendering.

Font sets (:mod:`paperharness.fonts.sets`) define text + math font pairs
installed in the toolbox Docker image. The TeX renderer
(:mod:`paperharness.fonts.texrender`) compiles formulas with XeLaTeX and
extracts SVG paths via dvisvgm.
"""

from paperharness.fonts.sets import (
    DEFAULT_FONT,
    FONT_SETS,
    FontSet,
    get_font_set,
    list_font_sets,
)
from paperharness.fonts.texrender import FormulaResult, extract_formulas, render_formula

__all__ = [
    "DEFAULT_FONT",
    "FONT_SETS",
    "FontSet",
    "FormulaResult",
    "extract_formulas",
    "get_font_set",
    "list_font_sets",
    "render_formula",
]
