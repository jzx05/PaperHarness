"""Example: Rendering LaTeX formulas to SVG paths.

This demonstrates the M1.1 font support feature: rendering math formulas
from spec labels into high-quality SVG paths using XeLaTeX + dvisvgm.
"""

from pathlib import Path
from paperharness.fonts import render_formula, extract_formulas, get_font_set, list_font_sets


def example_basic_rendering():
    """Render a single formula with the default font."""
    print("Example 1: Basic Formula Rendering")
    print("-" * 50)

    # Simple formula
    latex = r"\hat{y}_t"
    result = render_formula(latex, font_set="stix-two")

    if result.error:
        print(f"Error: {result.error}")
    else:
        print(f"Formula: ${latex}$")
        print(f"Bounding box: {result.bbox}")
        print(f"SVG length: {len(result.svg)} bytes")
        print(f"Success!\n")


def example_complex_formula():
    """Render a complex formula with multiple elements."""
    print("Example 2: Complex Formula")
    print("-" * 50)

    # Loss function with subscripts and operators
    latex = r"\mathcal{L}_{\text{total}} = \mathcal{L}_{\text{cls}} + \lambda\mathcal{L}_{\text{reg}}"
    result = render_formula(latex, font_set="stix-two")

    if result.error:
        print(f"Error: {result.error}")
    else:
        print(f"Formula: ${latex}$")
        print(f"Width: {result.bbox[2]:.1f} SVG units")
        print(f"Height: {result.bbox[3]:.1f} SVG units")
        print(f"Success!\n")


def example_multiple_fonts():
    """Compare the same formula rendered with different fonts."""
    print("Example 3: Multiple Fonts")
    print("-" * 50)

    latex = r"\alpha + \beta = \gamma"

    for font in ["stix-two", "latin-modern", "libertinus"]:
        result = render_formula(latex, font_set=font)
        if result.error:
            print(f"{font:20s} - Error: {result.error}")
        else:
            w, h = result.bbox[2], result.bbox[3]
            print(f"{font:20s} - {w:.1f}x{h:.1f} units, {len(result.svg)} bytes")

    print()


def example_extract_from_text():
    """Extract formulas from spec-like labels."""
    print("Example 4: Extract Formulas from Labels")
    print("-" * 50)

    labels = [
        "Output $\\hat{y}_t$",
        "Loss $\\mathcal{L}_{\\text{Bel}} + \\mathcal{R}(m)$",
        "Predicted class",  # No formula
        "Belief $Z^{\\text{Bel}}$ and mass $Z^{\\text{Mass}}$",  # Two formulas
    ]

    for label in labels:
        formulas = extract_formulas(label)
        if formulas:
            print(f"{label}")
            for formula in formulas:
                print(f"  → ${formula}$")
        else:
            print(f"{label} (no formulas)")

    print()


def example_caching():
    """Demonstrate formula caching."""
    print("Example 5: Formula Caching")
    print("-" * 50)

    import tempfile
    import time

    with tempfile.TemporaryDirectory() as tmpdir:
        cache_dir = Path(tmpdir)
        latex = r"\sum_{i=1}^{n} x_i"

        # First render (cache miss)
        start = time.time()
        result1 = render_formula(latex, cache_dir=cache_dir)
        time1 = time.time() - start

        # Second render (cache hit)
        start = time.time()
        result2 = render_formula(latex, cache_dir=cache_dir)
        time2 = time.time() - start

        print(f"First render:  {time1*1000:.1f} ms (cache miss)")
        print(f"Second render: {time2*1000:.1f} ms (cache hit)")
        print(f"Speedup: {time1/time2:.1f}x")

        # Verify cache files
        svg_files = list(cache_dir.glob("*.svg"))
        print(f"Cache files: {len(svg_files)}")

    print()


def example_list_fonts():
    """List all available font sets."""
    print("Example 6: Available Fonts")
    print("-" * 50)

    fonts = list_font_sets()
    for font in fonts:
        print(f"{font.name:25s} {font.style:6s} {font.display_name}")

    print()


def example_error_handling():
    """Handle rendering errors gracefully."""
    print("Example 7: Error Handling")
    print("-" * 50)

    # Invalid LaTeX (unbalanced braces)
    bad_formulas = [
        r"\frac{1}{2",  # Missing closing brace
        r"\unknown{x}",  # Unknown command
    ]

    for latex in bad_formulas:
        result = render_formula(latex)
        if result.error:
            print(f"Formula: ${latex}$")
            print(f"Error: {result.error[:80]}...")
            print()


def main():
    """Run all examples."""
    print("=" * 50)
    print("M1.1 Font Support - Formula Rendering Examples")
    print("=" * 50)
    print()

    example_basic_rendering()
    example_complex_formula()
    example_multiple_fonts()
    example_extract_from_text()
    example_caching()
    example_list_fonts()
    example_error_handling()

    print("=" * 50)
    print("All examples complete!")
    print("=" * 50)


if __name__ == "__main__":
    main()
