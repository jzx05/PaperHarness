"""Render LaTeX math formulas to SVG paths via XeLaTeX + dvisvgm.

:func:`render_formula` takes a LaTeX math expression (without delimiters),
compiles it with XeLaTeX using the chosen font set, and extracts SVG paths with
dvisvgm ``--no-fonts``. Results are cached by hash of (latex, font_set).
The cache lives in ``pack/assets/tex/`` and is reused across runs.
"""

from __future__ import annotations

import hashlib
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from paperharness.fonts.sets import FontSet, get_font_set
from paperharness.utils.io import write_text_atomic
from paperharness.utils.logging import get_logger

logger = get_logger("texrender")

# Check if TeX Live is available on the system
def _check_tex_available() -> tuple[bool, str]:
    """Check if xelatex and dvisvgm are available."""
    import shutil
    xelatex = shutil.which("xelatex")
    dvisvgm = shutil.which("dvisvgm")
    if not xelatex:
        return False, "xelatex not found. Install TeX Live: apt install texlive-xetex"
    if not dvisvgm:
        return False, "dvisvgm not found. Install TeX Live: apt install texlive-binaries"
    return True, ""

#: Template for a standalone LaTeX document with one inline math formula.
TEX_TEMPLATE = r"""\documentclass{{standalone}}
\usepackage{{fontspec}}
\usepackage{{unicode-math}}
{preamble}
\begin{{document}}
${formula}$
\end{{document}}
"""

#: unicode-math ranges that a text font takes over from the math font: upright
#: Latin and Greek letters and digits, and the italic letters.
_UPRIGHT_LETTERS = r"\mathup/{Latin,latin,Greek,greek,num}"
_ITALIC_LETTERS = r"\mathit/{Latin,latin,Greek,greek}"


def font_preamble(font_set: FontSet) -> str:
    """The ``fontspec`` and ``unicode-math`` lines that set up ``font_set``.

    A set with ``letters_font`` draws the letters and digits of formulas in that
    text font and keeps the math font for symbols, operators, and the
    calligraphic and blackboard alphabets: variables then match the figure's
    own labels instead of a serif math italic.
    """
    faces = {
        "BoldFont": font_set.bold_font,
        "ItalicFont": font_set.italic_font,
        "BoldItalicFont": font_set.bold_italic_font,
    }
    options = ",".join(f"{key}={value}" for key, value in faces.items() if value)
    lines = [
        rf"\setmainfont{f'[{options}]' if options else ''}{{{font_set.text_font}}}",
        rf"\setmathfont{{{font_set.math_font}}}",
    ]
    if font_set.letters_font:
        italic = font_set.letters_italic_font or font_set.letters_font
        lines += [
            rf"\setmathfont[range={{{_UPRIGHT_LETTERS}}}]{{{font_set.letters_font}}}",
            rf"\setmathfont[range={{{_ITALIC_LETTERS}}}]{{{italic}}}",
        ]
    return "\n".join(lines)


@dataclass
class FormulaResult:
    """SVG fragment of one rendered formula."""

    #: SVG source with only paths and defs (no text elements).
    svg: str
    #: Bounding box in SVG units: (x, y, width, height).
    bbox: tuple[float, float, float, float]
    #: Error message if rendering failed, None otherwise.
    error: str | None = None


def render_formula(
    latex: str,
    *,
    font_set: FontSet | str | None = None,
    cache_dir: Path | None = None,
) -> FormulaResult:
    """Render a LaTeX math expression to an SVG fragment.

    Args:
        latex: LaTeX math source (without ``$`` delimiters), e.g. ``\\hat{x}_{t}``.
        font_set: Font set name or instance; defaults to the global default.
        cache_dir: Where to cache rendered formulas; defaults to ``.texcache``
            in the working directory.

    Returns:
        The SVG fragment and its bounding box, or an error.
    """
    # Resolve font set and cache directory
    if isinstance(font_set, str) or font_set is None:
        font_set = get_font_set(font_set)
    cache_dir = (cache_dir or Path.cwd() / ".texcache").resolve()  # Use absolute path
    cache_dir.mkdir(parents=True, exist_ok=True)

    # The cache key covers the preamble, not just the set's name, so changing a
    # set can never serve a formula compiled with its old definition.
    preamble = font_preamble(font_set)
    key = hashlib.sha256(f"{latex}\x00{preamble}".encode()).hexdigest()[:16]
    svg_path = cache_dir / f"{key}.svg"

    # Return cached result if available
    if svg_path.is_file():
        logger.debug("cache hit: %s", key)
        return _parse_svg(svg_path.read_text(encoding="utf-8"))

    # Generate LaTeX source
    logger.debug("rendering: %s", latex[:60])
    tex_source = TEX_TEMPLATE.format(preamble=preamble, formula=latex)

    tex_file = cache_dir / f"{key}.tex"
    write_text_atomic(tex_file, tex_source)

    # Check if TeX is available
    tex_ok, tex_error = _check_tex_available()
    if not tex_ok:
        return FormulaResult(svg="", bbox=(0, 0, 0, 0), error=tex_error)

    try:
        # Step 1: XeLaTeX compiles .tex → .xdv (no PDF)
        try:
            subprocess.run(
                ["xelatex", "-no-pdf", "-interaction=nonstopmode",
                 f"-output-directory={cache_dir}", str(tex_file)],
                cwd=cache_dir,
                capture_output=True,
                timeout=30.0,
                check=True,
            )
        except subprocess.CalledProcessError as exc:
            log = (exc.stdout or b"").decode("utf-8", errors="replace")
            log += (exc.stderr or b"").decode("utf-8", errors="replace")
            return FormulaResult(
                svg="", bbox=(0, 0, 0, 0), error=f"XeLaTeX failed: {_tex_error(log)}"
            )

        # Step 2: dvisvgm converts .xdv → .svg (paths only, no fonts)
        xdv_file = cache_dir / f"{key}.xdv"
        if not xdv_file.is_file():
            return FormulaResult(svg="", bbox=(0, 0, 0, 0), error="XeLaTeX did not produce XDV")

        subprocess.run(
            ["dvisvgm", "--no-fonts", "--exact-bbox",
             f"--output={svg_path}", str(xdv_file)],
            cwd=cache_dir,
            capture_output=True,
            timeout=15.0,
            check=True,
        )

        if not svg_path.is_file():
            return FormulaResult(svg="", bbox=(0, 0, 0, 0), error="dvisvgm did not produce SVG")

        # Clean up intermediate files
        for suffix in (".tex", ".xdv", ".aux", ".log"):
            (cache_dir / f"{key}{suffix}").unlink(missing_ok=True)

        return _parse_svg(svg_path.read_text(encoding="utf-8"))

    except Exception as exc:
        logger.warning("formula render failed: %s", exc)
        return FormulaResult(svg="", bbox=(0, 0, 0, 0), error=str(exc))


def _tex_error(output: str) -> str:
    """The first error of an XeLaTeX run: its ``!`` line and the source line it points at.

    The tail of the output is mostly ``fontspec`` warnings about font features
    a text font lacks; they hide the error, which is what the caller must fix.
    """
    lines = output.splitlines()
    for index, line in enumerate(lines):
        if line.startswith("!"):
            source = next(
                (text for text in lines[index + 1 : index + 6] if text.startswith("l.")),
                "",
            )
            return " ".join(part.strip() for part in (line, source) if part)
    return output[-300:].strip()


def _parse_svg(svg_text: str) -> FormulaResult:
    """Extract the viewBox from SVG and return the fragment."""
    # dvisvgm writes: <svg ... viewBox="x y w h" ...>
    match = re.search(r'viewBox=["\']([^"\']+)["\']', svg_text)
    if not match:
        return FormulaResult(svg=svg_text, bbox=(0, 0, 100, 20))

    parts = match.group(1).split()
    if len(parts) != 4:
        return FormulaResult(svg=svg_text, bbox=(0, 0, 100, 20))

    try:
        bbox = tuple(float(v) for v in parts)
    except ValueError:
        bbox = (0.0, 0.0, 100.0, 20.0)

    return FormulaResult(svg=svg_text, bbox=bbox)  # type: ignore[arg-type]


def extract_formulas(text: str) -> list[str]:
    """Extract all ``$...$`` inline math expressions from a label.

    Args:
        text: A spec label, e.g. ``"Output $\\hat{y}$"`` or ``"$\\mathcal{L}$"``.

    Returns:
        The LaTeX source of each formula, without delimiters.
    """
    # Match $...$ but not escaped \$ and not $$
    return re.findall(r'(?<!\\)\$(?!\$)([^\$]+)\$', text)

