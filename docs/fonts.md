# Font Support (M1.1)

PaperHarness supports rendering LaTeX math formulas in figure labels using professional fonts. Formulas are compiled to SVG paths via XeLaTeX and dvisvgm, ensuring consistent typography across figures.

## Quick Start

### 1. Write Spec with Formulas

Include LaTeX math in spec labels using `$...$` delimiters:

```json
{
  "components": [
    {
      "id": "node-output",
      "label": "Output $\\hat{y}_t$",
      "kind": "output"
    },
    {
      "id": "node-loss",
      "label": "Loss $\\mathcal{L} = \\mathcal{L}_{\\text{cls}} + \\lambda\\mathcal{L}_{\\text{reg}}$",
      "kind": "module"
    }
  ]
}
```

### 2. Choose a Font

Specify the font in `config.toml` or via CLI:

```toml
[font]
set = "stix-two"
```

Or:

```bash
paperharness draw --font stix-two paper.pdf
```

### 3. Render Formulas

In the draw agent session, use the `render_formula` tool:

```python
# The agent calls this automatically when it sees $...$ in labels
result = render_formula(r"\hat{y}_t")
# Returns SVG paths ready to embed
```

## Available Fonts

| Font Set           | Style | Description                          |
|--------------------|-------|--------------------------------------|
| `stix-two`         | serif | STIX Two (Times-like, default)      |
| `latin-modern`     | serif | Latin Modern (Computer Modern look) |
| `new-computer-modern` | serif | New Computer Modern (updated CM)  |
| `tex-gyre-termes`  | serif | TeX Gyre Termes (Times clone)       |
| `libertinus`       | serif | Libertinus (elegant, open-source)   |

All fonts include full Unicode math support with proper spacing and kerning.

## Formula Syntax

Supported LaTeX math constructs:

- **Greek letters**: `\alpha`, `\beta`, `\gamma`, ...
- **Accents**: `\hat{x}`, `\bar{y}`, `\tilde{z}`, ...
- **Subscripts/superscripts**: `x_t`, `y^2`, `z_i^j`
- **Math fonts**: `\mathcal{L}`, `\mathbb{R}`, `\mathbf{W}`
- **Text in math**: `\text{Bel}`, `\text{cls}`
- **Operators**: `+`, `-`, `\times`, `\cdot`, `\sum`, `\int`
- **Delimiters**: `()`, `[]`, `\{\}`, `\langle\rangle`
- **Relations**: `=`, `\approx`, `\leq`, `\in`

Standard LaTeX math mode syntax applies. Avoid packages (`\usepackage`) or custom commands.

## Architecture

### Rendering Pipeline

1. **Extract formulas**: `extract_spec_formulas(spec)` finds all `$...$` in labels
2. **Compile**: XeLaTeX renders each formula with the chosen font to XDV
3. **Convert**: dvisvgm extracts SVG paths (no text elements, pure geometry)
4. **Cache**: Results cached by `hash(latex, font)` in `pack/assets/tex/`
5. **Embed**: Draw agent inserts SVG fragments inline in `figure.svg`

### Docker Toolbox

The rendering runs in a Docker container (`paperharness-toolbox:1.0`) with:

- TeX Live 2025
- XeLaTeX and dvisvgm
- All 5 font families (OTF files)

The toolbox auto-builds on first use (~3 minutes). Docker Desktop must be installed.

### Cache Structure

```
pack/
  assets/
    tex/
      7a4bde33bc7022bf.svg    # Cached formula: $\mathcal{G}$
      513228845ee05a2f.svg    # Cached formula: $Z^{\text{Bel}}$
      ...
```

Cache keys are `sha256(latex + font_set)[:16]`. Reused across runs when formulas repeat.

## Gate Checks

The gate validates:

1. **Formula coverage**: All `$...$` in spec labels are rendered
2. **Component existence**: Components with formulas must exist in the SVG
3. **Label fidelity**: `data-ph-label` preserves the original text (with `$...$`)

Missing formulas trigger an error:

```
Components with formulas are missing: ['node-loss']. The spec has 2 formulas
in 2 labels; use render_formula to get SVG paths for each $...$ expression.
```

## Troubleshooting

### Docker Not Running

If you see `Docker daemon is not running`:

```bash
# Windows: Start Docker Desktop manually, or PaperHarness will launch it
# Linux: sudo systemctl start docker
```

### XeLaTeX Compilation Failed

If a formula fails to render:

1. Check LaTeX syntax (e.g., unbalanced braces `{}`)
2. Verify font support (rare symbols may need a different font)
3. Check logs in `pack/assets/tex/*.log`

### Path Too Long (Windows)

If Docker mount fails with long paths:

```python
# Use absolute paths (automatic in M1.1)
cache_dir = Path(...).resolve()
```

Or enable long path support: `Set-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem" -Name LongPathsEnabled -Value 1`

## Examples

### Simple Formula

```json
"label": "Predicted $\\hat{y}$"
```

Renders as: ŷ (with proper math font and accent positioning)

### Complex Loss Function

```json
"label": "Loss $\\mathcal{L}_{\\text{total}} = \\mathcal{L}_{\\text{cls}} + \\lambda\\mathcal{L}_{\\text{reg}}$"
```

Renders as: ℒ_total = ℒ_cls + λℒ_reg (with script L, subscripts, Greek lambda)

### Mixed Text and Math

```json
"label": "Belief values $Z^{\\text{Bel}}$"
```

Text "Belief values" uses the figure's text font; the formula uses the math font.

## API Reference

### `render_formula(latex, font_set=None, cache_dir=None)`

Render a LaTeX math expression to SVG paths.

**Args:**
- `latex` (str): LaTeX math source without `$` delimiters
- `font_set` (str, optional): Font set name; defaults to pack's configured font
- `cache_dir` (Path, optional): Cache directory; defaults to `pack/assets/tex/`

**Returns:**
- `FormulaResult` with:
  - `svg` (str): SVG fragment (paths only)
  - `bbox` (tuple): Bounding box `(x, y, width, height)` in SVG units
  - `error` (str, optional): Error message if rendering failed

### `extract_spec_formulas(spec)`

Extract all formulas from a spec's labels.

**Args:**
- `spec` (FigureSpec): The figure specification

**Returns:**
- `dict[str, list[str]]`: Component ID → list of LaTeX formulas

## Configuration Reference

### `config.toml`

```toml
[font]
# Font set for formula rendering
set = "stix-two"
```

### CLI Options

```bash
paperharness draw --font stix-two paper.pdf
paperharness draw --font libertinus paper.pdf --width 8.5
```

## Implementation Notes

- Formulas are **frozen in the spec**: the draw agent cannot add new ones
- Only **inline math** (`$...$`) is supported, not display math (`$$...$$`)
- Font choice affects **math only**; figure text uses browser-default sans-serif
- SVG paths are **scalable** without quality loss
- Rendering is **deterministic**: same input always produces same output
- Cache is **portable**: copy `assets/tex/` to reuse formulas

## Future Work (Out of Scope for M1.1)

- Display math (`$$...$$`) for equation blocks
- Custom LaTeX packages or preambles
- Font matching for figure text (currently math only)
- Interactive formula editor in the UI
- Fallback to Unicode symbols when Docker unavailable
