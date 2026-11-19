"""Glyph metrics of Arial (Liberation Sans has the same widths), for reading font sizes.

The blueprint's text is set in an Arial-like face (``docs/design.md`` §10), so
a line's font size follows from how wide its ink is: the ink width in pixels
over the ink width of the same text in em. Each entry is ``(advance, left
bearing, right bearing)`` in thousandths of an em; the ink of a string runs
from the first glyph's left bearing to the last glyph's right bearing. The
numbers were read from LiberationSans-Regular.ttf (2026-11-17) and checked
against a rendered string to within 1/1000 em. Kerning is ignored.
"""

from __future__ import annotations

#: ``(advance, left bearing, right bearing)`` per printable ASCII character
#: (the space is added below).
GLYPHS: dict[str, tuple[int, int, int]] = {
    "!": (278, 90, 91),
    '"': (355, 43, 43),
    "#": (556, 4, 5),
    "$": (556, 11, 16),
    "%": (889, 36, 35),
    "&": (667, 35, 16),
    "'": (191, 51, 50),
    "(": (333, 62, 6),
    ")": (333, 6, 62),
    "*": (389, 16, 16),
    "+": (584, 49, 49),
    ",": (278, 90, 90),
    "-": (333, 44, 44),
    ".": (278, 91, 91),
    "/": (278, 0, 0),
    "0": (556, 39, 39),
    "1": (556, 76, 49),
    "2": (556, 50, 50),
    "3": (556, 38, 44),
    "4": (556, 23, 29),
    "5": (556, 40, 42),
    "6": (556, 51, 44),
    "7": (556, 51, 50),
    "8": (556, 43, 43),
    "9": (556, 47, 47),
    ":": (278, 91, 91),
    ";": (278, 90, 90),
    "<": (584, 49, 49),
    "=": (584, 49, 49),
    ">": (584, 49, 49),
    "?": (556, 41, 37),
    "@": (1015, 79, 86),
    "A": (667, 2, 2),
    "B": (667, 82, 53),
    "C": (722, 51, 38),
    "D": (722, 82, 48),
    "E": (667, 82, 43),
    "F": (611, 82, 40),
    "G": (778, 50, 75),
    "H": (722, 82, 81),
    "I": (278, 92, 92),
    "J": (500, 16, 74),
    "K": (667, 82, 12),
    "L": (556, 82, 33),
    "M": (833, 82, 82),
    "N": (722, 82, 81),
    "O": (778, 47, 48),
    "P": (667, 82, 53),
    "Q": (778, 47, 48),
    "R": (722, 82, 47),
    "S": (667, 46, 46),
    "T": (611, 22, 23),
    "U": (722, 77, 77),
    "V": (667, 5, 5),
    "W": (944, 5, 4),
    "X": (667, 23, 21),
    "Y": (667, 22, 22),
    "Z": (611, 32, 31),
    "[": (278, 71, 8),
    "\\": (278, 0, 0),
    "]": (278, 8, 71),
    "^": (469, 5, 5),
    "_": (556, -15, -11),
    "`": (333, 52, 74),
    "a": (556, 42, 0),
    "b": (556, 65, 42),
    "c": (500, 42, 26),
    "d": (556, 42, 64),
    "e": (556, 42, 44),
    "f": (278, 14, -1),
    "g": (556, 42, 64),
    "h": (556, 69, 65),
    "i": (222, 67, 67),
    "j": (222, -24, 67),
    "k": (500, 67, -1),
    "l": (222, 67, 67),
    "m": (833, 66, 66),
    "n": (556, 66, 65),
    "o": (556, 42, 42),
    "p": (556, 65, 42),
    "q": (556, 42, 64),
    "r": (333, 66, 17),
    "s": (500, 28, 36),
    "t": (278, 15, 7),
    "u": (556, 65, 66),
    "v": (500, 4, 4),
    "w": (722, -1, -2),
    "x": (500, 12, 11),
    "y": (500, 3, 2),
    "z": (500, 24, 36),
    "{": (334, 17, 18),
    "|": (260, 89, 90),
    "}": (334, 17, 18),
    "~": (584, 45, 45),
}
GLYPHS[" "] = (278, 0, 0)  # the space: advance only, no ink
#: Any other character (arrows, Greek, accented letters): a typical glyph.
OTHER = (556, 40, 40)


def ink_width_em(text: str) -> float:
    """Width of the ink of ``text`` set in Arial, in em; 0 for blank text."""
    text = text.strip()
    if not text:
        return 0.0
    advance = sum(GLYPHS.get(c, OTHER)[0] for c in text)
    left = GLYPHS.get(text[0], OTHER)[1]
    right = GLYPHS.get(text[-1], OTHER)[2]
    return (advance - left - right) / 1000
