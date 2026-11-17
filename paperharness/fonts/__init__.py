"""Font management and LaTeX formula rendering.

Font sets (:mod:`paperharness.fonts.sets`) name a text font and a math font that
XeLaTeX loads from the system. The TeX renderer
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
from paperharness.fonts.texrender import (
    FORMULA_ID_PREFIX,
    FormulaResult,
    extract_formulas,
    formula_key,
    normalize_latex,
    place_formula,
    render_formula,
    render_formulas,
    tex_available,
)

__all__ = [
    "DEFAULT_FONT",
    "FONT_SETS",
    "FORMULA_ID_PREFIX",
    "FontSet",
    "FormulaResult",
    "extract_formulas",
    "formula_key",
    "get_font_set",
    "list_font_sets",
    "normalize_latex",
    "place_formula",
    "render_formula",
    "render_formulas",
    "tex_available",
]
