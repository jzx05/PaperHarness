# The draw.io export

Every delivery writes `exports/figure.drawio` besides the PDF and the PNG:
open it in draw.io (diagrams.net, in the browser or on the desktop) and every
object can be edited on its own. The code is
`figo/vector/drawio/compile.py` (builds draw.io's elements),
`figo/vector/drawio/style.py` (translates SVG style into draw.io style),
`figo/vector/drawio/engine.py` and `engine.js` (runs draw.io's own engine in
the browser), and `figo/vector/drawio/compare.py` (the check). An older pack
that was delivered before can be exported afterwards with `figo export <pack>`
(`/figo-pack export` in pi).

## What it aims for

The export is a **figure with its semantics**, not every primitive torn
apart:

| Object in the SVG ([representation.md](representation.md)) | In draw.io |
|---|---|
| Groups, nodes, extras, legends, annotations, titles | one shape, nesting kept: drag the group and its members come along |
| A node's main shape (a rectangle, rounded rectangle, ellipse, or straight-edged polygon covering more than half the object's box) | that shape's own style (fill, stroke, line width, dashes, corners, gradient), so its color and outline are editable in draw.io; polygons are written as draw.io stencils |
| Edges | connector lines, both ends glued to the nodes they join: drag a node and the arrow follows; bends, color, width, dashes and arrowheads follow the SVG |
| Edge labels | hung on the edge and moving with it; draw.io's own engine computes the position (see below) |
| Text | one text element per line, inside the object it belongs to, at the box the browser measured; the font is written as Times New Roman (the same widths as Termes, present everywhere); subscripts and superscripts use Unicode characters |
| Pictures with an id (blueprint crops, icons) | one picture each, inside the object it belongs to, movable on its own |
| Placed formulas | draw.io's own formulas: written as `\(LaTeX\)` (taken from `ph-formula`) and editable in draw.io. The file always turns formulas on (`math="1"`); figo has no option for it. The font size is set by draw.io's own MathJax: lay one out first, measure the height it produced, and scale the size by the ratio to the original formula's height (see below) |
| Remaining unnamed decoration inside an object | composed into one SVG picture placed in that object; parts separated by other elements become several pictures, in drawing order, each staying on its original layer |
| A background rectangle covering the canvas | the page background color |

A few rules:

- **Anything addressable becomes its own element; the rest is composed into
  a picture.** What can be edited is editable, and nothing on screen is lost.
- **Geometry comes only from the browser's measurements** (the same ones the
  gate uses). Without a measurement it errors; it never estimates.
- **Layers follow the SVG's drawing order.** An SVG paints in document
  order and the export keeps that order; a parent always precedes its
  children in the document, which also satisfies draw.io's "declare the
  parent first" requirement.
- **Pictures are all embedded** (data URIs), so one file opens anywhere.

## Trade-offs

- **Edge labels are hung on their edges by draw.io's own engine**
  (2026-11-24): draw.io computes an edge's path slightly differently from
  figo, so a label position computed here lands tens of units off. The export
  therefore writes the label where it is and then loads draw.io's engine (the
  bundled viewer carries it) in the browser, using its own
  `getRelativePoint` — the same algorithm draw.io uses when you drag a label
  — to find the label's place on the edge, then adds the offset draw.io
  actually paints at. The result matches the original position, and dragging
  a node or an edge in draw.io moves the label with it (verified by moving
  nodes with draw.io's engine). When the engine cannot run (the viewer is
  missing or the wrong version), labels stay where they are and are not hung
  on edges.
- **No multi-line text and no HTML labels.** As soon as draw.io's viewer
  meets a multi-line label or one containing HTML — even just `a<br>b` or
  `μ<sub>i</sub>` — it silently stops drawing every picture after it
  (reproduced with a minimal case on 2026-11-24). So each line of text is its
  own element, which is how the SVG draws it anyway; subscripts and
  superscripts use Unicode characters (`hᵢ`, `x²`), and a letter with no such
  character is written as it is.
- **Formula size is decided by draw.io's MathJax** (2026-11-24): a formula
  box's height includes hats, fractions and scripts, so a fixed ratio gets the
  size wrong (`V̂_pred`, which carries a hat, came out 1.5× too tall at a
  ratio of 0.9). The export therefore lays each formula out once with
  draw.io's engine, measures its real height, and scales the size by the ratio
  to the original; MathJax's height is proportional to the font size, so one
  adjustment is enough. Across four passing packs, all 20 formulas lined up
  with their originals after the adjustment.
- **A line mixing upright and italic text takes the style of the whole
  line** (an italic *t* in a title, for instance, comes out upright).
- **Formulas are typeset by draw.io itself** (decided 2026-11-24; previously
  a picture of XeLaTeX's output was embedded): a formula can be edited in
  draw.io, at the cost of MathJax's glyphs differing slightly from the
  XeLaTeX-set ones in the figure.
- **Only a basic shape without a `transform` counts as a main shape.** A
  shape carrying a transform, and any curved path, goes into the composed
  picture: it looks the same, it just cannot be recolored in draw.io.

## The check (`compare.py`)

After exporting, **draw.io's official viewer** (`viewer-static.min.js`, the
script diagrams.net itself embeds) draws the `.drawio` in the same Chromium
that rendered the SVG, and the result is compared with the SVG's rendering
region by region (reusing `canvas/regions.py`): regions the original has and
the export does not, regions the export adds, and regions whose color differs
become warnings in the report. They do not enter the gate; the gate judges
the SVG only.

- **The viewer and MathJax ship in the package** (decided 2026-11-24):
  `figo/vector/drawio/viewer/viewer-static.min.js` (version 32.7.5) and
  `figo/vector/drawio/viewer/drawio-mathjax.min.js` (draw.io's build of
  MathJax 4.1.3 with its fonts, 2.1 MB), both Apache-2.0, checked by SHA-256,
  with no network at run time; the page points `DRAW_MATH_URL` at the copy so
  the viewer loads MathJax from the package. They ship rather than being
  downloaded on first use because diagrams.net serves only its current
  version, at an address without a version number: once it updates, a fresh
  clone can never fetch the pinned one again. The Docker image carries them
  too. `figo/vector/drawio/viewer/README.md` says how to move to a newer
  version.
- **Formulas are compared too.** MathJax ships in the package, so the viewer
  typesets formulas offline during the check. A region comparison's cells are
  too coarse (about 25 units each) to notice a formula twice the size, so
  each formula is checked on its own: its box in draw.io against the
  original's box (center offset and height), with a deviation over half the
  formula's height recorded as a warning.
- **Alignment.** The viewer draws starting from the top-left of everything,
  and a title sometimes extends above the canvas's top edge. The copy used for
  the check therefore puts a 1-unit marker at the canvas origin and takes its
  screenshot from where the marker lands, so it lines up exactly with the
  original.
- **Tests need no network**: the viewer is in the package, so the end-to-end
  test runs against the real viewer every time.
- **Results** (2026-11-24, four passing packs): 2302.03004, 2212.09561 and
  2403.05327 showed no difference at all; 2302.13334 differed along the
  canvas's top edge only, where draw.io and the browser start a dashed line
  at a different phase.
- If it is ever needed, draw.io's desktop build could be installed in the
  Docker image and its command line used to export a picture as a second
  check (decided 2026-11-23; the viewer has been enough so far).
