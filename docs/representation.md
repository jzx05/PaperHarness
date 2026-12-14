# The representation contract

Figo's product is source code: the method figure is SVG. The harness reads the object structure out of that source with a handful of `ph-*` attributes. The prefix changed from `data-ph-*` to `ph-*` on 2026-11-16: browsers and SVG parsers read either form, but these are not standard attributes and some editors drop them when saving (certain Inkscape exports, for one), so what the harness checks is always `figure.svg` itself. Figures in older packs that carry `data-ph-*` are no longer recognized. The agent-facing version of this contract is `figo/vector/guides/svg_conventions.md`, and the parsing code is in `figo/canvas/svg.py`. The three must change together.

## Attributes

| Attribute | Meaning |
| --- | --- |
| `ph-role` | `node`, `extra`, `edge`, `extra-edge`, `group`, `label`, `legend`, `title` |
| `id` | An element that has a role must have a unique id. The id is the object's identity, stable across revisions; nodes and groups take it from the frozen `layout.json` |
| `ph-from` / `ph-to` | The object id at an edge's start and end (a node, a group or an extra; inside a zoom inset, the part and the module it zooms may stand in for each other, see below) |
| `ph-frame` | The shape to use as the object's own outline; by default the object's first direct shape. When a shadow is drawn behind the frame, the compiler adds it to the real frame. A nested object's `ph-frame` counts only for that object, not for the enclosing group. When the frame draws nothing (fill and stroke both none or fully transparent, or opacity 0; parts the blueprint gives no frame look like this), the reader cannot see it, so the checks fall back to the bounding box of what the object actually draws (text, images, colored shapes, formulas, arrows excluded) to measure overlap, overflow, endpoints and containment; only when it draws nothing at all do they fall back to the frame (decided 2026-11-21: before that, an agent could change a check's verdict by editing an invisible frame while the picture stayed the same) |
| `ph-owner` | The element's logical parent: an element that names one is resolved as if nested inside that object wherever it is drawn (text ownership, leaving a frame, containment in a group, and node-label inference all use it). Text and formulas in the text layer get their node this way (added 2026-11-18) |
| `ph-label` | The node's name; the visible text in the figure may wrap and may be absent |
| `ph-source` | Optional: the source paper's section id (`s3` and so on in `paper_outline`) |

An element that has an `id` but no role is recorded as an `element` object: it takes part in diffs but not in layout checks.

**Layers** (decided 2026-11-18): back to front they are images belonging to no object, groups (frame, group images, members), nodes and extras (frame, images), arrows, and last the text layer `<g id="layer-text">`. All text (node text, group titles, labels, arrow captions, formulas) lives in the text layer and records its owner with `ph-owner`. So images never cover arrows or text, and nothing covers text. For images the gate checks: an edge crossing an `<image>` that is not one of its two ends is an error; text sitting on an unrelated image, or an image drawn over the arrow or text it covers, is a warning.

`extra-edge`: a leader, a line that points at something and carries no flow (the dashed line between a zoom inset and the module it zooms, for example). Its geometry is checked exactly as an edge's is.

## Correspondence to the original image

Since 2026-12-14 the SVG is drawn only by reconstruction, and the standard it answers to is the original image, not the spec (the branch that drew to spec was deleted with the drawing session, see [design.md](design.md) §19):

- the frozen `layout.json` gives every node, extra and group an id, and the SVG uses the same id; `ph-label` is the node's name (the layout's `lines`, or when those are absent, the text OCR read inside its frame);
- each edge = one arrow drawn in the original image, with `ph-from` and `ph-to` naming the objects at its two ends; for a zoom inset (a group with `zooms`), a part and the module it zooms may be connected either way;
- ownership comes from the frozen `layout.json`: an object belongs to the smallest group around its center, and in the SVG it must sit among that group's elements;
- `ph-role="extra"`: a frame the original image draws that is not a flow component (an overview box around a stage, say) is kept as drawn, and gets the same geometric checks as a node—overlap, overflow, crossings;
- the original image's text, positions and missing regions are checked by reconstruction's gate (`figo/edit/reconstruct/gate.py`, see [edit.md](edit.md)).

## Formula fragments

Formulas in the original image are typeset by the `place_formulas` tool into vector fragments with XeLaTeX and written straight into the node they belong to (the agent does not copy fragments by hand). A fragment is a nested `<svg>` whose elements all start their `id` with `ph-f<key>-`, where the key is a hash of the formula (whitespace collapsed) and the font preset. The prefix keeps several fragments in one SVG from sharing ids. dvisvgm numbers glyphs `g<font number>-<glyph code>`; I could not construct a case where two different glyphs share a number, but the font number depends on the fonts the compilation ran into, which I cannot rule out either, so the namespace stays.

`ph-formula` on a fragment is a record for people to read. The elements inside a fragment have ids but no role, so they are recorded as `element` objects: they take part in diffs but not in layout checks.

## Geometry

All geometry comes from measurements in the browser (Playwright driving Chromium): each element's box (mapped back into canvas coordinates through the inverse of the root element's screen transform), each text run's actual font size, and the endpoints at both ends of each segment. Without a browser it reports an error rather than estimating.

**Arrow heads** (2026-11-25): the compiler's arrow heads use `markerUnits="userSpaceOnUse"`, and their length and width are measured from the blueprint (`Pixels.head`: measuring back from the tip the continuous run of the line's color, scaled onto the stroke width by the head-to-line width ratio); when that measurement fails, the head is about 5× the stroke width, at least 6 units, and never more than half the arrow's total length. The line stops a little inside the head's base, and the marker's `refX` puts the tip back where the end of the line used to be: if the line ran all the way to the tip, its square end would poke out past both sides of the narrowing triangle. So when measuring endpoints, if the path's end carries such a marker, the endpoint counts at the tip (`(viewBox right - refX) / viewBox width × markerWidth`), and the endpoint check measures where the arrow really ends. After freezing, `draw_arrow` creating or redrawing an arrow goes through the same `arrows.draw`/`Markers`: stroke width decides the head size and endpoints snap to the boxes of the objects at both ends; the agent never writes markers itself.

- An edge endpoint that leaves a node's frame (a floating arrow) is an error; one that sinks inside the node (the arrow may be hidden) is a warning.
- Routing of an edge: the browser samples each line (`line`, `polyline`, `path`) about every 4 units, at most 400 points, and the crossing checks run on that string of points: crossing a node other than its two ends, crossing text, or an edge's label sitting on a line or a frame is an error; two edges crossing, or repeatedly entering and leaving the same group, is a warning. `scene.json` stores the simplified polyline (corners only).
- Deviation from the blueprint: once `layout.json` is frozen, each node's and group's target box on the canvas is computed from it, and drifting past the threshold is a warning (design §8).

## Revisions and baseline

The source is the single source of truth. Every time the toolkit is constructed (each reconstruction session, each `check`) it compares the source's hash with the latest revision; when they differ (including when there is no revision yet), it first records the current source as a `baseline` revision. The session starts from that baseline, and `diff_revisions` also defaults to it as the comparison point. After the agent changes `figure.svg` with its own tools, the PostToolUse hook records an `edit` revision.

## Editability and diff

"Editable" here means editable at the object level: text, nodes, edges and groups are all source elements that can be addressed and changed one at a time. A whole bitmap dropped into the SVG does not count, and the export check blocks the case where "the PDF is basically one bitmap".

The diff compares objects by id and looks only at each object's **own** content: its attributes, direct text, and its own frame (or bounding box when it has none). Renaming a member node is not a change to the group itself, so the diff lists only the objects that really changed and never counts the enclosing container.

## Blueprint and layout

- `layout.json` is the blueprint's scene graph, in blueprint pixels (`[x, y, w, h]`, origin at the top left); its structure is in `figo/vector/layout.py`: `nodes` (one per component the blueprint draws, with its shape and the lines of visible text), `groups` (with their title boxes), `edges` (start, corners, arrow tip, dashed or not, label box), `labels` (text outside a frame that must be kept), `illustrations` (pictures to crop from the blueprint).
- Compilation (`figo/vector/compile.py`) turns it into the first SVG that meets this contract: coordinates scale separately per axis by canvas ÷ blueprint; frames sit on the middle of the stroke (an SVG stroke straddles its geometry); styles are measured from pixels (`figo/canvas/measure.py`); formulas stay out of the text and `place_formulas` adds them afterwards.
- A cropped illustration is `<image id="illus-…" href="assets/blueprint/illus-….png" ph-source="blueprint/blueprint.png#xywh=x,y,w,h">`, and `ph-source` records which pixel region of the blueprint it came from.
- Gradients are fine (`linearGradient` in `<defs>`); parsing skips `<defs>`, so they do not affect object structure. `filter` and `pattern` are not: Chromium rasterizes them when printing and the PDF stops being vector.
- A relationship's label is compiled in only when the layout supplies a `label_box` (the blueprint has that label).
- Where a node's name is written follows the blueprint (`figo/vector/naming.py`, 2026-11-22):
  - if the OCR text inside the frame carries its name, the name goes inside the frame;
  - if a `labels` entry in the layout has already written the name near the frame, nothing more goes inside the frame;
  - if OCR text near but outside the frame carries its name, the name becomes an annotation of the node itself: `<g ph-role="label" ph-owner="<node>">`. An annotation is not the node's text, is not subject to the "text inside the frame" check, and arrows pass beside it.
- A group's title is written as `ph-role="title"` and owned by that group. A title is not a group member, so containment checks ignore it, because the blueprint often writes a title on a panel's frame or outside it.
- Once compiled, the browser measures everything once more (`figo/vector/fit.py`): when a node's text is wider than its frame, its font size shrinks until it fits (down to 60%), then the text moves back inside. The compiler carries no Termes width data, which is why this pass exists.
- Before these rules, recompiling 4 packs that had passed the gate gave 58 gate errors in total; after them, 28. Most of what remains needs routing work: arrows avoiding text, leaders avoiding nodes.

## Icons and generated images (M5)

- **Icons**: `place_icon` inserts a nested `<svg id="icon-…" ph-source="icon:<icon set>/<name>">` holding only basic shapes (`path`, `circle` and so on), with the colors already replaced by the ones given at the call.
- **Generated images**: `generate_asset` inserts `<image id="asset-…" href="assets/generated/asset-….png" ph-source="generated:asset-…">` with a transparent background, fitted into its frame with `preserveAspectRatio="xMidYMid meet"`.
- **Asset provenance**: every icon and generated image has an entry in `assets/provenance.json` (model, prompt, size, usage, or icon set, name, source URL). The gate requires provenance for every `<image>`: a crop from the blueprint (`assets/blueprint/`), the paper's own figure (`extracted/figures/`), or a generated image with a record; anything else (data URIs included) is an error.
- **Text lives only in the SVG**: a generated image must not contain text, and `generate_asset` checks with OCR and refuses one that does. All text in the figure must be `<text>`, so that it stays editable and checkable.
