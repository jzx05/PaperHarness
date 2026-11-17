---
name: trace-blueprint
description: Turn the chosen blueprint into layout.json and refine the compiled figure.svg until it looks like the blueprint and passes the gate; use it in the draw session.
---

# Trace the blueprint, then refine

The blueprint is a picture the user chose. You reproduce it as SVG: same
arrangement, proportions, palette, and look, but crisp, editable, and passing
the gate. Your prompt holds the file formats, the tools, and the gate; this
skill is how to work. Two steps; the first decides most of the result.

## Step 1: the layout

1. **Survey.** `read_blueprint()` once for the whole picture. Name the regions:
   panels, rows, the input column, the output column.
2. **Zoom region by region.** `read_blueprint([x, y, w, h])` on each panel, at
   most a quarter of the width at a time. The OCR lines give exact text boxes;
   read frame edges off the zoom, not the overview, which is scaled down.
3. **Classify what you see.**
   - A spec component: a `node`, its box tight on the drawn outline (the
     compiler snaps to the outline within a few pixels, not more).
   - A frame around several components: a spec `group`, with `title_box` on
     its title.
   - A photo, plot, heatmap, scatter, token grid, waveform, noise texture,
     feature-map stack, 3D object, or drawn icon: an `illustration` cropped as
     is, `inside` the node or group it belongs to. Crop tight and leave every
     letter out; text stays SVG text. Crop every such region: the richness of
     the figure lives in them, and a rich region is never flattened to a
     plain box.
   - A panel (a), (b), (c) or a zoom-in inset: a `group` (with its title box
     where it has one); the panel letter and other text worth keeping
     (callouts): a `label`.
   - A group whose spec entry `zooms` into a component is the inset; that
     component is the module drawn in the main flow (a stacked or glowing
     block, say), a `node` of its own with its picture cropped inside. Keep
     both: dropping the module breaks the main flow.
   - An arrow: an `edge` with every bend in `points`, from where it leaves the
     source to its tip. Give `label_box` only where the blueprint shows the
     relation's label; a label the blueprint lacks is not drawn.
4. **What the blueprint lacks or gets wrong.** A spec component it omits goes
   where the layout has room. A misspelled label keeps its box; the compiler
   writes the spec's label.
5. **Check.** `preview_layout` until it lists no problems and every outline
   sits on its shape; then `submit_layout`. If it reports a problem, the
   layout is not frozen yet: fix it and submit again.

## Step 2: refine the compiled figure

The compiled figure carries the measured colors, outlines, radii, and text
sizes. Look at the side-by-side image after every change.

- **Judge the compile first.** Close to the blueprint: refine it. Far off
  (text much too large, shapes squashed): find out why before redrawing:
  which boxes or lines in `layout.json` are wrong, which measured sizes
  (`blueprint/style.json`) are off. Rewrite the file only if refining cannot
  get there, and then keep its ids, colors, and crops.
- **Fix gate errors first**, then drift:
  - Text that overflows its frame: widen or heighten the frame, or break the
    label into lines (`set_text` with a newline); tighten neighbors' gaps
    before shrinking any text.
  - An edge through a node or across text: add bends to route around.
- **Work in small steps.** A few objects per edit, one bounded edit per
  response. A response that writes the whole figure at once runs for minutes
  and is cut off by the connection; whatever it held is lost.
- **Formulas last.** After the shapes and words, place every `$...$` with one
  `place_formulas` call, sized like the text beside it; place one again to
  move it.
- **Icons and pictures.** Keep the blueprint's crops where they look right.
  Where one is blurred, holds text, or is missing: a simple symbol (database,
  document, gear) is a vector icon (`find_icons`, then `place_icon` in the
  node's outline color); a photo-like object or small scene is
  `generate_asset`, which costs a minute and money, so ask for exactly what
  the box needs, without text.
- **Depth as the blueprint has it.** Gradients with `linearGradient`; a
  shadow as an offset, slightly darker copy of the shape (no `filter`); a
  card stack as two or three offset copies behind the frame; a grid with
  rectangles or lines (no `pattern`). The inset's callout as dashed lines
  from the module to the inset.
- **Drift warnings** are fine where they clear an error; otherwise move the
  object back to where the blueprint has it.

Finish when the gate passes and the side-by-side shows the same figure.
