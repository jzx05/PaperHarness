"""Test Docker toolbox and font rendering."""

import tempfile
from pathlib import Path

from paperharness.fonts import get_font_set, render_formula
from paperharness.toolbox import ensure_toolbox


def test_toolbox_image():
    """Verify the toolbox image can be built/found and Docker is running."""
    ensure_toolbox()


def test_font_sets():
    """Verify all registered font sets have valid paths."""
    for name in ["stix-two", "latin-modern", "new-computer-modern", "tex-gyre-termes", "libertinus"]:
        font = get_font_set(name)
        assert font.text_font_path().startswith("/opt/texlive")
        assert font.math_font_path().startswith("/opt/texlive")


def test_render_formula():
    """Render a simple formula and verify SVG output."""
    with tempfile.TemporaryDirectory() as tmpdir:
        result = render_formula(
            r"\hat{x}_{t}",
            font_set="stix-two",
            cache_dir=Path(tmpdir),
        )
        assert result.error is None, f"Render failed: {result.error}"
        assert result.svg, "SVG is empty"
        assert "<svg" in result.svg
        assert len(result.bbox) == 4
        assert result.bbox[2] > 0  # width > 0
        assert result.bbox[3] > 0  # height > 0


def test_formula_cache():
    """Verify formula rendering is cached."""
    with tempfile.TemporaryDirectory() as tmpdir:
        cache = Path(tmpdir)
        latex = r"\alpha + \beta"

        # First render
        result1 = render_formula(latex, font_set="stix-two", cache_dir=cache)
        assert result1.error is None

        # Should have cached .svg file
        svg_files = list(cache.glob("*.svg"))
        assert len(svg_files) == 1

        # Second render should use cache
        result2 = render_formula(latex, font_set="stix-two", cache_dir=cache)
        assert result2.error is None
        assert result2.svg == result1.svg
