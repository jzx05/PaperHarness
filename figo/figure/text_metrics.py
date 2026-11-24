"""How large and how heavy a line of text is, from its ink (for :mod:`figo.figure.measure`).

The blueprint's text is drawn in an Arial-like face, so a line's font size
follows from its ink: its height over the text's height in em (by its
tallest and lowest letters), or its width over the text's width in Arial
(:func:`figo.figure.arial.ink_width_em`). Pure functions of an ink mask (a
boolean array: which pixels are text) and the line's OCR text.
"""

from __future__ import annotations

from typing import Any

from figo.figure.arial import ink_width_em

#: Height of a line's ink in em, by the tallest and lowest letters it holds,
#: for Arial-like faces (Liberation Sans: cap height 0.716, x-height 0.519,
#: descender 0.21). The font size is the ink height divided by this; the OCR
#: box itself pads the line by an amount that varies with size (1.1-1.4 em).
CAP_EM, X_EM, DESCENDER_EM = 0.716, 0.519, 0.21
#: Letters that reach the cap height or above, and letters with descenders.
TALL = set("ABCDEFGHIJKLMNOPQRSTUVWXYZbdfhijklt0123456789()[]{}/|!?")
LOW = set("gjpqy()[]{},;|")
#: Characters that mark an OCR line as a formula, and the fewest letters a
#: line needs to say what size the label is.
MATH = set("=−·×÷^_∈∑∏√≤≥∂∇∞") | {chr(c) for c in range(0x0370, 0x0400)}
MIN_LETTERS = 3


def line_size(far: Any, text: str, width_factor: float) -> float | None:
    """Font size of one OCR line from its ink mask: the smaller of two estimates.

    The ink's height over the text's height in em, and its width over the
    text's width in em (:func:`figo.figure.arial.ink_width_em`,
    scaled by the blueprint font's ``width_factor``). The OCR box often takes
    in something besides the line (the row above, a frame's edge, an icon, a
    subscript), which only ever adds ink, so it makes an estimate too large
    and never too small: the smaller one is the one less disturbed.
    """
    by_height, by_width = estimates(far, text)
    if by_width:
        by_width /= width_factor
    return min(filter(None, (by_height, by_width)), default=None)


def estimates(far: Any, text: str) -> tuple[float | None, float | None]:
    """The size of ``text`` from its ink's height, and from its width in Arial."""
    import numpy as np

    def extent(axis: int) -> int:
        """Pixels from the first to the last row (axis 1) or column (axis 0) with ink."""
        hits = np.flatnonzero(far.any(axis=axis))
        return int(hits[-1] - hits[0] + 1) if len(hits) >= 2 else 0

    height, width, em = extent(1), extent(0), ink_width_em(text)
    return (
        height / ink_em(text) if height else None,
        width / em if width and em > 0 else None,
    )


def stem(far: Any, size: float) -> float | None:
    """Stroke thickness of a line's letters: the median horizontal ink run.

    Runs longer than half an em are not stems but rules, frame edges, or
    letters' bars, and are left out.
    """
    import numpy as np

    padded = np.pad(far.astype(np.int8), ((0, 0), (1, 1)))
    starts = np.argwhere(np.diff(padded, axis=1) == 1)
    ends = np.argwhere(np.diff(padded, axis=1) == -1)
    runs = (
        ends[:, 1] - starts[:, 1]
    )  # argwhere is row-major, so starts and ends pair up
    runs = runs[runs <= size / 2]
    return float(np.median(runs)) if len(runs) else None


def is_prose(text: str) -> bool:
    """Whether an OCR line reads as words, not a formula or a fragment."""
    letters = sum(c.isascii() and c.isalpha() for c in text)
    return letters >= MIN_LETTERS and not any(c in MATH for c in text)


def ink_em(text: str) -> float:
    """How tall the ink of ``text`` is, in em (see :data:`CAP_EM`)."""
    top = CAP_EM if any(c in TALL for c in text) else X_EM
    return top + (DESCENDER_EM if any(c in LOW for c in text) else 0.0)
