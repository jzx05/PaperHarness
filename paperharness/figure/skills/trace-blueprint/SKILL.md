---
name: trace-blueprint
description: Turn the chosen blueprint into layout.json and refine the compiled figure.svg until it looks like the blueprint and passes the gate; use it in the draw session.
---

# Trace the blueprint, then refine

The blueprint is a picture the user chose. You reproduce it as SVG: same
arrangement, proportions, palette, and look, but crisp, editable, and passing
the gate. Work in two steps; the first decides most of the result.

## Step 1: the layout

1. **Survey.** `read_blueprint()` once for the whole picture. Name the regions:
   panels, rows, the input column, the output column.
2. **Zoom region by region.** `read_blueprint([x, y, w, h])` on each panel, at
   most a quarter of the width at a time. The OCR lines give exact text boxes;
   read frame edges off the zoom, not the overview, which is scaled down.
3. **Classify what you see.**
   - A spec component: a `node`, with its box tight on the drawn outline (the
     compiler snaps to the outline within a few pixels, not more).
   - A frame around several components: a spec `group`, with `title_box` on
     its title.
   - A photo, plot, heatmap, scatter, token grid, 3D object, or drawn icon: an
     `illustration` cropped as is, `inside` the node or group it belongs to.
     Crop tight and leave every letter out; text stays SVG text.
   - Other text worth keeping (panel titles, callouts like "LLM Depth: 32 →
     20"): a `label`.
   - An arrow: an `edge` with every bend in `points`, from where it leaves the
     source to its tip. Give `label_box` only where the blueprint shows the
     relation's label; a label the blueprint lacks is not drawn.
4. **What the blueprint lacks or gets wrong.** A spec component it omits still
   gets a node: put it where the layout has room. A misspelled label keeps its
   box; the compiler writes the spec's label.
5. **Check.** `preview_layout` until it lists no problems and every outline
   sits on its shape; then `submit_layout`.

## Step 2: refine the compiled figure

The compiled figure carries the measured colors, outlines, radii, and text
sizes. Look at the side-by-side image after every change.

- **Fix gate errors first**, then drift. The usual errors after compiling:
  - Text that overflows its frame: the blueprint's text was smaller than the
    print minimum, so it grew. Widen or heighten the frame, or break the label
    into lines (`set_text` with a newline); shrink neighbors' gaps before
    shrinking anything else's text.
  - An edge through a node or across text: add bends to route around.
- **Keep edits local.** Move, resize, restyle a few objects per edit. Rewrite
  the whole file only if the compiled one is unusable, and then keep its ids,
  colors, and crops.
- **Formulas.** Every `$...$` of the spec goes in with one `place_formulas`
  call, sized like the text beside it, after the shapes and words. The tool
  writes the fragments; never paste them by hand, and never write the whole
  figure in one response: a long response is cut off by the connection.
- **No `filter`, no `pattern`.** The browser prints filtered content as a
  picture and the PDF is no longer vector. Fake a shadow with an offset,
  slightly darker copy of the shape; draw a grid with rectangles or lines.
- **Drift warnings** are fine where they clear an error; otherwise move the
  object back to where the blueprint has it.

Finish when the gate passes and the side-by-side shows the same figure.
