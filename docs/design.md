# Design decisions

> **2026-11-26 change:** `/figo-paper` now stops at the chosen blueprint and delivers only the blueprint PNG, the OCR hints, and the report; it no longer runs draw, visual review, or PDF/draw.io. Editable SVG is produced uniformly by `/figo-edit`'s `reconstruct`, which automatically reads the project's spec, brief, and excerpt of the paper's method section as context, but the blueprint is the only standard; the one exception is text: lines that differ from the spec text by only one or two characters are corrected to the spec (2026-12-14, see [edit.md](edit.md)). The reconstruction loop, hard gate, and export description in §5 below apply to `reconstruct` and to older packs.

This document records the conclusions of the 2026-11-10 repositioning, settled over 8 rounds of item-by-item discussion; 3 more rounds that same day covered M1's details, and those conclusions are here too. On 2026-11-16 a further 4 rounds promoted image generation from a "quick version" to the layout blueprint, with the changes concentrated in §5, §7, §8, §10, and §11; implementation is roadmap's M3.5. Where something is marked "current state", the code is authoritative; the rest is v1's target design, with the implementation order in [roadmap.md](roadmap.md) and the components and data flow in [architecture.md](architecture.md). The design under the old positioning (an ablation-research platform for paper publication) is void; see §19.

## 1. Positioning

**Figo is a paper method figure generator for its author's own use.** The input is a paper (PDF, arXiv ID, or LaTeX project), or a clearly stated idea, optionally with a rough framework sketch. The image model first draws several whole-figure candidates; you pick one (you can write comments and have it revised) as the **blueprint**; a coding agent then reconstructs the blueprint component by component as an editable SVG, following the blueprint's layout as closely as it can, with the environment checking for crossed lines and other problems, and exports PDF, PNG, and PPTX.

- **Blueprint first (2026-11-16).** Good looks come from the image model; editability and correctness come from SVG and the gate. The work centers on two things: getting the image model to draw better-looking figures, and getting the SVG to reproduce the blueprint as losslessly, attractively, and automatically as possible. The goal is close agreement, not pixel-exact sameness.

- **Tools first.** The goal is to produce figures reliably on real papers. Research claims are out of scope for now; they come up once the tool has run on enough papers and the failure modes are clear.
- **Goal-oriented.** Organized along Harness VLA's lines: the agent plans, a fixed set of mature tools executes, and the environment decides success or failure, not what the agent says about itself.
- **Production-grade quality, personal use only.** Not open source, not distributed, not commercialized. Choices are made purely on whether something works well, with no regard for licenses.
- **Cross-platform support.** Used mainly on Linux, depending only on pip-installable libraries and Playwright's bundled Chromium.
- **The product is all English.** The interface, intent questions, reports, prompts to the models, and text inside figures are all English. Project documentation stays Chinese.
- **v1 does method figures only.** The method figure is the first asset type paper2assets produces. paper2poster is paused, and the poster task's code was deleted in M1; a rewrite was decided on 2026-11-24 (§21, M11) but has not been scheduled.

## 2. Acceptance criteria

Validated on three starter papers (§17):

| Item | Criterion |
|---|---|
| Usability (primary) | For at least 2 of the 3 papers, you would put the method figure into a submission after no more than 15 minutes of hand edits |
| Gate pass rate | 3 runs per paper: at least 8 of the 9 runs pass the hard gate automatically |
| Time | No more than 20 minutes per figure |
| Cost | Recorded every run; not an acceptance condition |
| Blind comparison | A blind comparison against the paper's own figure; results recorded only, no target |

## 3. What we borrow from Harness VLA

Following [Harness VLA](https://arxiv.org/abs/2607.08448) (the paper) and [RPent](https://github.com/RLinf/RPent) (the implementation). There is a local copy of RPent at `Desktop\科研项目\RPent`.

| Harness VLA | Figo |
|---|---|
| A ready-made coding agent as the planner | pi (the only real backend since 2026-11-20, see §14) |
| Parsing primitives: few and fixed, and the agent cannot extend them | Render, measure, check, version diff, semantic edit, export. All wrap mature tools: Chromium/Playwright, PyMuPDF, pylatexenc, python-pptx |
| Model primitives: a frozen VLA, retryable | Frozen image models (gpt-image, Gemini): drawing whole-figure candidates as the blueprint, plus local assets code cannot draw well (§10) |
| Observation: RGB-D | Rendered images, ID overlays, the object scene, check reports |
| Success is the simulator's `terminated` | Success is the hard gate (§8); the agent calling `finish` is only a claim |
| Task memory and global memory | Not done (removed 2026-12-11, see §19). The favorites library is maintained by hand (§9) |

RPent's implementation is also followed directly: the structure of the planner adapter layer.

## 4. What we borrow from ResearchStudio-Reel

[Reel](https://arxiv.org/abs/2607.04438) turns papers into posters, videos, and blog posts; it does not generate method figures itself. v1 borrows 7 of its mechanisms:

| Reel's mechanism | In Figo |
|---|---|
| The asset pack is extracted once, frozen, and shared everywhere | paper2assets produces one asset pack; when paper2poster returns it reads that directly |
| Measure first, then report exact deltas | Check results state how far off things are, e.g. "the arrow end is 40 units away from the node", "text overflows the box by 12 px" |
| Return only the source fragments at fault | The agent doesn't need to read and write the whole SVG |
| Layout × style × theme combinations | Method-figure style presets: layout × palette × typeface × stroke width and corner radius (§9) |
| A fresh-context sub-agent reviews independently | It used to be the visual review (deleted 2026-12-14, see §11); now `/figo-edit`'s revise-stage image check and the poster faithfulness review use it |
| Anti-oscillation rules | How much to change is decided by the measured delta; flip-flopping on the same spot halves the change size; the same change is never made twice |
| A delivery gate | A hard gate, and enforced by the program (§8) |

Reel has a few shortcomings, and they are exactly the ones Figo exists to close:

- **The final check is too weak.** It only checks that 4 files exist and exceed a certain size (`paper2poster/scripts/utils/deliverables.py:45`). "Filled enough" is only stated in the instructions and the final check never verifies it, and the threshold for "full" disagrees between the docs and the code.
- **No local LaTeX.** Figures passed in with `--images` get empty captions, so the figure-selection script never uses them.
- **System software dependencies.** It depends on poppler, fontconfig, and LibreOffice; html2pptx even installs fonts into the user's home directory and edits fontconfig. Figo accepts LibreOffice only (installed in the Docker image, §15), replaces poppler with PyMuPDF, and ships its fonts with the repository.

Reel's original is reference only: it is not in the repository and the product never calls its scripts. Upstream is <https://github.com/microsoft/ResearchStudio> (MIT).

## 5. A run

```text
input ───────── paper PDF or idea text · optional: rough sketch, width and aspect ratio, a one-line style note
  │
  ▼
asset pack ──── extracted once and frozen: text by section, page images (a masked run covers a region of the
  │             paper, e.g. its own method figure)
  ▼
brief and spec ─ the agent reads the paper and sketch, asks about what only you know, then writes: components ·
  │              relations · groups · reading direction · aspect ratio · image prompts (one per layout
  │              direction), each item with its source; frozen on write
  ▼
candidates ──── one from each configured image model × layout direction; the full prompt as sent is saved per
  │             image as .txt. OCR prescreen: compared against the spec's labels, flagging misspellings and
  │             missing components; annotation only
  ▼
choice ──────── you pick one in pi; you can also write comments and have it redrawn from the image until you
  │             approve → blueprint
  ▼
reconstruction loop ─ the agent parses the blueprint into a scene graph (layout.json: nodes, edges, groups,
  │                   illustrations), verifies it, then freezes it; code measures colors, stroke widths, and
  │                   font sizes from pixels and compiles a first figure.svg; the agent then refines it. The
  │                   program enforces three rules: auto-capture after every change (with a "blueprint |
  │                   render" side-by-side) · a failed gate sends it back · spec, blueprint, layout, and
  │                   revision log are read-only
  ▼
hard gate ────── fails → back to the reconstruction loop, at most five times; still failing → stop, marked
  │              "awaiting your decision"
  ▼
export and delivery ── SVG · PDF · PNG · blueprint and all candidates · final report; after the gate passes or
  │                    you adopt it, copied to the path you name in the paper project
  ▼
revisions / variants ── write revision comments and run another round; or compare 1–3 variants side by side
                        and pick one (M6)
```

**Three enforced rules.** They correspond to Harness VLA's "the environment captures state automatically once an action finishes" and "the environment decides success". pi implements them with event hooks (see [agents.md](agents.md), [pi.md](pi.md)):

1. **Auto-capture after a change** (`tool_result`): every time the agent changes `figure.svg`, figo renders, checks, and records a revision automatically, then feeds back the failing checks and a "blueprint | render" side-by-side image.
2. **A failed gate sends back** (`agent_before_settle`): when the agent wants to stop, the hard gate is computed. If it fails, the agent isn't allowed to stop; the failing items go back to it, up to five times. If it still fails after the fifth, the run stops, marked "awaiting your decision", and you decide whether to adopt it.
3. **The spec and the revision log are read-only** (`tool_call`): intercepts writes to the frozen `figure_spec`, the frozen `layout.json`, `blueprint/`, `.figo/`, and to the input and extraction results in the asset pack.

**Caps.** M1 sets none for now: no limit on spend, duration, turns, or tool calls, and a run stops only when the agent ends it. Caps come later.

## 6. Input and the brief

Every input is first turned into the same brief, and the rest of the flow knows only that brief:

| Input | Handling |
|---|---|
| Paper PDF (M1) | PyMuPDF 2.1 extracts text by section and renders each page as a page image. The agent can see both text and images, including figures already in the paper |
| Idea text (M1) | A Markdown description, used directly as the method description |
| Rough framework sketch (M1, optional) | The sketch you have: a standalone image, or a figure from the paper PDF (the agent finds it and names which one in the report) |
| LaTeX project (M3) | A folder, `.zip`, `.tar.gz`, or `.tex`. pylatexenc parses sections, abstract, title, and figure environments (captions, labels, image files); `\input` and the author's own macros are expanded by our own code; math is kept as LaTeX; each figure is rendered to `extracted/figures/figNN.png`; authors and affiliations are extracted the way two common templates write them, and placeholder authors are dropped. Details in roadmap M3 |
| arXiv ID (M3, deferred) | Fetch metadata from `export.arxiv.org`, download the PDF and the LaTeX source, and handle the source as in the row above; without source, use the PDF's text. Downloads are cached by versioned ID under `cache/arxiv/`. Retry on a flaky network, and error out if it still fails; the workaround is to download the source package yourself and hand it in as a LaTeX project |

- **What the brief holds**: method description, what the figure should convey (caption or intent), size and aspect ratio, style note. This matches PaperBanana-Bench's input format (method section, caption, aspect ratio), and advanced users can write the brief themselves.
- **How the sketch is used**: when you draw your own figures you always have a rough framework sketch on hand and never start from nothing, so the sketch is a first-class input.
  - The sketch decides which parts are drawn and roughly how they are arranged; the paper text fills in names and details.
  - Where the two disagree, the sketch wins, and the disagreements are listed item by item in the report for you to judge.
  - The image model takes the sketch as an input image (image-to-image) when generating candidates; where the sketch and the chosen blueprint's layout conflict, the blueprint wins.
  - With no sketch, the figure is drawn from the paper text alone.
- **Illustrative pictures embedded in the figure prefer the paper's own figures** (M3): the image files in the LaTeX source, or figures cropped precisely from the PDF. Generation is allowed only when the input is an idea and no real figure exists, and generated ones are listed in the final report. **Current state**: LaTeX input already renders the paper's image files into the asset pack for the agent to see; cropping out a region, embedding it in the figure, and recording its provenance is not built yet.
- **EPS originals** need Ghostscript (system software), so EPS falls back to cropping from the PDF. **Current state**: EPS is only noted with its reason, not rendered; the crop-from-PDF fallback is not built yet.
- **PDFs with especially hard layouts** could later go through MinerU (the model downloads from ModelScope). Not in v1.
- **Masked run** (`figo new --mask PAGE:L,T,R,B`): deletes the given region of a page (for example the paper's own method figure, when you are redrawing it from scratch) from the PDF, text and images and lines together, and keeps only the redacted copy in the asset pack. The rest of the paper stays visible as usual. Daily use doesn't mask. When the paper comes from LaTeX or arXiv, a masked run keeps the paper's image files out of the asset pack and keeps only the captions.

## 7. The figure spec (figure_spec)

Before drawing anything, the agent writes a structured figure spec from the brief (and the sketch):

- **Components**: ID, label, kind;
- **Relations**: source, target, label;
- **Groups** (names only) and the **reading direction**;
- **Aspect ratio**: copied when the brief gives one; otherwise proposed by the agent from the content;
- **Source**: every item names the paper section, the idea sentence, or the sketch it comes from;
- **Sketch/paper differences**: listed item by item and carried into the final report.

The agent writes the image-model prompts at the same time: one per layout direction, the directions kept well apart, chosen from four common layouts (§10), with the number of directions set in `config.toml` (§10). The spec is frozen once written, its hash recorded, and read-only for the rest of the run. The hard gate checks against it that "every component and relation is drawn and the labels match".

- **The spec freezes content only; the blueprint fixes structure** (decided 2026-11-18): the spec is written before image generation and cannot know how the blueprint will come out. In a real run the spec put three components in one group while the blueprint drew them in two places; the blueprint drew a stage-overview box and a magnified inset, with no counterpart in the spec. To satisfy both the frozen spec and the blueprint, the agent could only move components onto the wrong objects or delete modules the blueprint drew, and the reconstruction lost fidelity. So there are two freezes: the spec freezes content (components, labels, formulas, relations, group names); after the blueprint is chosen, `layout.json` freezes structure (which group a component belongs to is computed from box containment; `zooms` records which module a magnified inset magnifies; `extras` are boxes the blueprint drew that the spec does not have). The gate's membership check follows the frozen layout; a part inside a magnified inset and the module it magnifies are equivalent as relation endpoints (`vector/structure.py`).

- **Clarification before the spec (M2.1).** Before writing the spec, the agent asks about the needs only you know: what the figure should emphasize, whether the structure should change from the paper's own figure, the aspect ratio, and who it is for. The rules are grilling's, one round at a time: 2–4 options plus a recommended answer per question, one answer then the next question, until "every item in the spec traces back to the paper or to your answer"; each item is marked with its source, anything the input doesn't answer and that would change the figure must be asked, and what you leave open goes into the summary's Assumptions; facts the paper can answer are not asked, nor is anything the agent can decide itself (shape, colors, spacing).
  - **Summarize, then confirm** (decided 2026-11-16): once the questions are done, the agent merges the input and all the answers into `notes/brief.md`, listing item by item the requirements the figure must follow (information, content, layout and aspect ratio, appearance, scientific constraints, exclusions, assumptions), each with its source. Answers override the input, and say so. It then shows you the result with `confirm_brief` in pi: Enter confirms, typing corrects, and a correction is shown again after the fix. The spec and image prompts are written from the confirmed summary, not literally from the original text. `submit_spec` requires the summary to have been confirmed and left unchanged since; assumptions in the summary also need your separate acceptance, or it refuses. With `--no-ask` the summary is confirmed automatically and the report notes it was "not confirmed". The full summary goes into the report.
  - Questions are first written to `notes/questions.json`, then pushed one at a time to pi's dialog through `ask_user`; each answer is written atomically to `input/brief.json`, and `resume` continues the questioning after an interruption.
  - **An unstated aspect ratio must be asked** (decided 2026-11-16): when the command line gives no `--aspect` and `config.toml`'s `[image] aspect` is empty, the aspect ratio is always asked as a clarification question, even if the input says something like "about 3:1", which then only becomes a recommended option; if it was never asked, `submit_spec` refuses.
  - **The aspect ratio can only be a tier the image model can draw** (decided 2026-11-17): `[image] aspects` lists the allowed ratios, and with Gemini configured it defaults to all of its tiers (1:1, 2:3, 3:2, 3:4, 4:3, 4:5, 5:4, 9:16, 16:9, 21:9). The options offered are the most suitable few from that list, with all of them listed in `why`; a ratio not on the list (within 1% error counts as on it) in `--aspect` or the spec is refused. Why: in a real run the spec set 3:1 while Gemini draws at most 21:9, the blueprint's horizontal and vertical scales differed by 27%, and every character and shape in the compiled first version was distorted. The exception is when you type `done` to end the questioning; a run that cannot ask lets the agent decide.
  - An answer that binds a field (currently only the aspect ratio) is a hard constraint: `submit_spec` refuses an inconsistent spec. Changing an answer goes through `resume`, which re-freezes and invalidates the old candidates and blueprint.
  - `--no-ask` takes the default answers, and the report notes that you did not take part in clarification.
- **Why freeze**: if the agent could change the spec, it could delete hard-to-draw components to get past the gate. Freezing also closes the hole where "an empty template passes the check".
- **User-supplied spec**: when the spec is given at startup, the agent no longer generates one.
- **Stop after the spec**: with this switch on, the run stops once the spec is written. Once you have fixed it up, the run continues from your spec. Off by default, for fully autonomous runs; on for manual debugging.

**The brief's four elements** (method description, what the figure should convey, size and aspect ratio, style note) are settled by M2.1's clarification: what you pre-fill in New Task is used as is, and the agent asks for the rest.

**Fields** (finalized in M1, `figo/figure/spec.py`; a misspelled or extra key is an error and is not silently ignored):

| Field | Contents |
|---|---|
| `title` | What this figure conveys, in one sentence |
| `reading_direction` | `left-to-right`, `top-to-bottom`, `right-to-left`, `bottom-to-top`, `radial` |
| `aspect_ratio` | Canvas width ÷ height, between 1/3 and 3, and one of `[image] aspects`; if you gave one with `--aspect` or `[image] aspect`, it must be copied exactly |
| `components[]` | `id` (starts with `node-`, and is the node's id in the SVG), `label`, `kind` (input, output, module, operation, data, loss, other), `ref` (source), `note` (drawing hints such as icon, shape, symbol). Membership is not written here; the layout decides it |
| `relations[]` | `source`, `target` (a component or group id), `label`, `kind` (flow, feedback, optional), `ref` |
| `groups[]` | `id` (starts with `group-`), `label`, `ref`: a named stage or module. Its box, its members, and whether it is a magnified inset are decided by the layout |
| `sketch` | Where the sketch came from; empty with no sketch |
| `sketch_differences[]` | Where the sketch and the paper disagree, item by item |
| `image_prompts[]` | English prompts for the image model, one per layout direction; the count must equal the configured number of directions. The harness appends the fixed structural constraints when it sends them (§10) |

- A supplied spec uses `--spec`; stop-after-spec uses `--stop-after-spec`, then `Figo resume` after you fix it up, and the harness validates your version before freezing.
- When the sketch is a figure from the paper, the agent crops it to `input/sketch.png` with `use_paper_figure` and names which figure it is in `sketch`.

## 8. Hard gate

Since 2026-12-14, SVG is drawn only by reconstruction (`/figo-edit`) and the gate's standard is the original image: the spec-driven branch (spec coverage, aspect ratio, `implied` relations, formula checks, offset warnings against the layout) was deleted with the drawing session, see §19. "Done" is decided by the following kinds of checks (2026-11-16 removed "readability"):

| Kind | What is checked |
|---|---|
| Fidelity (reconstruction) | every line of text in the original is written as SVG text near its original position (`text_recall`), every node and group is in its original position (`original_position`), every region the original drew is present (`original_regions`), crops contain no arrow ends or text (`crop_structure`), see [edit.md](edit.md); the frozen `layout.json` and the target text were not changed during the run |
| Layout | nodes don't overlap, text stays inside its box, text doesn't cover other text, arrow ends land on boxes with the right direction, grouped nodes stay inside their group, content stays on the canvas; **edges don't pass through nodes other than their two ends, edges don't pass through text, and edge labels don't cover other lines or boxes** (added 2026-11-16); **edges don't pass through pictures that are not one of their two ends** (added 2026-11-18) |
| Assets | every referenced file exists; generated assets all have a provenance record (model, prompt, seed); checked with OCR (RapidOCR), generated assets must contain no text — all text is written by the SVG |
| Export | the PDF is exactly one page, its size equals the canvas, it is vector rather than one big bitmap, and fonts are embedded; the PPTX checks are in M7 |

- **All geometry comes from the browser's measurements.** A browser is required; without one the run errors out, and the "estimate positions from the source" fallback is gone. The existing 15 figure checks keep working inside the "layout" and "assets" kinds.
- **Layout items that only record warnings and stay out of the gate**: text sitting on an unrelated picture; a picture drawn after the arrows or text it covers (layer order, see representation.md); edge-edge crossings (some crossings can't be avoided, and the blueprint itself may have them); the same edge entering and leaving the same group repeatedly; and **region comparison** (added 2026-11-18, `canvas/regions.py`): both the render and the blueprint are shrunk to a grid about 48 cells wide, and each cell is asked "is anything drawn here" (edge density) and what its color is, with one cell of tolerance; cells where one side drew and the other has nothing nearby, or where colors differ sharply, are merged into regions, and the largest 3 are listed. It catches what the layout didn't name: a scatter plot drawn as an empty box, a deleted module, duplicated nodes. "Does it look alike" is left to warnings and to you; the gate only handles "is it right".
- **"Content fills 90% of the canvas" is deleted** (2026-11-16). The layout follows the blueprint, and blank space in the blueprint is reproduced as blank space; reconstruction's `original_position` pins every object in place.
- **Revision runs** add one preservation check: objects the revision comments don't mention should stay unchanged, and large changes are recorded as warnings (§13).
- **A failed gate sends back, up to five times.** Still failing after the fifth, the run stops, delivers the latest version, and marks it "awaiting your decision". The report has three columns: what the agent said, what the gate decided, what you decided.
- **Current state**: `verdict()` only checks defects, so an empty template passes too; `finish` is let through after two refusals. M1 fixes this.

- **No minimum font size** (decided 2026-11-16): the former "readability" kind (no smaller than 6 pt in print) is deleted. Font size is reproduced from the blueprint exactly: compilation uses the size measured from pixels, and the image prompts no longer require a size either. Why: in a real run, 69 of the blueprint's 71 text lines printed below 6 pt; scaling them up to the minimum made them not fit their boxes, so the reconstruction drifted from the blueprint, and following the blueprint closely is what you wanted.

## 9. Style

Redefined on 2026-11-17 along the blueprint model: the figure's look is decided by the image model (§10), so style acts on **image generation**; the SVG reproduces the blueprint, with colors, stroke widths, and corner radii measured from pixels, so "SVG presets" are no longer needed.

Style source precedence: **this run's reference images > images favorited in the favorites library > the chosen built-in style > the default look of the image system prompt**. The hand-written `preferences/preferences.md` and a `--style` one-liner always apply on top. At most 3 reference images go to the image model per run. Since 2026-12-16 the default look comes with every request that has no picture to take the look from (no picked figure, no `--ref`, no favorite), not only when there is no style input at all; the repository ships no `preferences.md`.

- **This run's reference images** (`figo/figure/style.py`): command line `--ref <file>`, repeatable; PNG, JPG, or `paper.pdf#3` for page 3 of a PDF. Stored in the asset pack's `references/`.
  - Passed to the image model as input images, with the prompt saying "learn only the layout and style, don't copy the content or the text".
  - The spec session's agent looks at the reference images first and writes a style analysis to `notes/style.md` (layout direction, palette, boxes and arrows, typography, icon density), distilled into the image prompt.
  - The figure's content always comes from the frozen spec; the reference images' module names and text must not be copied.
- **Exemplar library** `<home>/library/paper/` (M9, framework done from 2026-11-18, changed 2026-11-23 to one set per direction; the retrieval goals and the approaches tried are in [retrieval.md](retrieval.md)): well-drawn method figures from other papers, with captions, method passages, topic and layout labels (`figo/library/`).
  - **Human review**: every image is reviewed by hand and marked keep (`review: keep`) before it can be used. The standard is "clear, clean, rich, good colors" — you keep it only if you would want your own figure drawn like that. All 565 had been reviewed by 2026-11-20, and the review page (`library export-review` / `apply-review`) and the clarity measurement that only ordered it (`library/quality.py`) were deleted along with that; new images are marked directly in `library/paper/index.json`.
  - **Each image is analyzed once ahead of time** (decided 2026-11-19): `library analyze` uses the configured judge model (`[[judges]]`) to analyze every kept image along the six items of the `read-exemplar` skill's "Read" section (composition, visual vocabulary, palette, hierarchy, text, arrows), with the result stored in the record's `analysis` field and the rules written in one place only, the skill. The analysis has three uses: retrieval also matches the analysis text, so a query can describe the drawing you want; `view_exemplar` hands the agent the analysis together with the original, so the agent starts from a ready-made analysis, checks and adds to it, and only has to write the borrow list specific to this paper; the Library page shows the analysis on the right when you open a large image. The borrow list must name this figure's own parts, so it can only ever be written per run.
  - **One set per direction, with a shared style induced from it** (decided 2026-11-23, replacing the earlier "one image per direction"): with a single exemplar, that image's individual quirks come along too, and swapping the exemplar changes the candidates with it, while the output often came out sparse. This borrows FigureForge's "two-stage induction", but induces style only, never structure.
    - **Style session**: after the spec is frozen and before image generation, a separate `style` session runs (`figo/figure/style_tools.py`, following the `induce-style` skill; `read-exemplar` when one image's analysis isn't enough). The agent retrieves 4 to 8 images of the same `structure` for each direction (the skill asks for 5, see [retrieval.md](retrieval.md); your standing requirements are written by hand in `preferences/preferences.md` and layered into the image request by `preferences_text()`), looks at the images and the ready-made analyses side by side with `compare_exemplars`, then writes a **style contract** with `induce_style` covering: palette (hex values and roles), visual vocabulary, richness, finish, lines and text; the borrow list (the contract rewritten with this figure's component names) was deleted 2026-11-24 because the direction prompt already says what each component is drawn as, and the contract only governs how. The session can end only once each direction has a set (the original "must retrieve" reason still holds: one run on 2026-11-20 skipped this step and all four candidates had no reference). When the exemplar library has no reviewed images, the session is skipped. `--stop-after-style` can stop after this step.
    - **Commonality only**: every item in the contract lists which images in the set have that characteristic, and anything under half is refused; a set also cannot mix different structures. Richness says only "what to draw inside each existing component and how full to make it", never module counts, panel counts, or coordinates — structure is still decided by the spec alone. FigureForge's design contract makes the model follow panel coordinates and per-panel module counts, which here would push the image model to pad module counts, so it was not borrowed.
    - **Image request**: carries the contract text and the 1 reference image you chose (since 2026-11-24; previously the agent picked 2 representative images), and never the exemplars' captions or method text (why: 3 images were previously sent with their captions to every direction, and on test_290 the image model copied an extra module from an exemplar). Where your own style (favorites or `--ref`, `preferences.md`, `--style`) conflicts with the contract, yours wins. The whole set, the contract, and the representative image are copied into `exemplars/` (`set-<direction>-<n>.png`, `exemplars.json`, `analysis.md`).
    - **`extra` in the prescreen**: lines OCR reads that match none of the spec's text (under half the words matching) are recorded as `extra`, to catch modules the model invented while "adding richness". Annotation only; when scores are close, the candidate with fewer extras ranks first.
    - **Comparison and conclusion** (2026-11-23): with 3 packs that had already passed (2212.09561, 2302.03004, 2403.05327), 2 directions each, three arms were compared: a single exemplar, induction plus 2 representative images, and induction with no images; 1 image from the first image model for each, 18 generations in all. You blind-picked 6 times, and the two induction arms won 5 times between them (3.5 with the 2 images, 1.5 without, 1 for the single exemplar; one question tied between the two induction arms and counted half for each). The rule set beforehand also required both induction arms to have a `found` no lower than the single exemplar's: the no-images arm found 1 label fewer (75 against 76) and failed; the 2-images arm passed all three measures. You then decided to switch to "induction plus 2 images" and delete the single-exemplar mode and the no-images option. The results and comparison images were in `evaluations/exemplar-ab/`, now kept on the `experiments` branch; the comparison scripts were deleted along with the single-exemplar mode.

## 10. Image generation and blueprint reconstruction

Decided 2026-11-16: image generation is promoted from "a quick version used as a reference for the SVG" to the **layout blueprint**. The old "agent lays out freely from the spec" route and the quick-version wording are deleted together, with no switch left behind.

**Image models**

- Both vendors are supported, each configured in `config.toml`'s `[[image.models]]` (§16), and which to use is yours to decide:
  - **OpenAI-compatible gpt-image** (`api = "openai"`): generation goes to `<base_url>/images/generations` and image-to-image to `<base_url>/images/edits`. Sizes can be arbitrary, but both sides must be multiples of 16, the long-to-short ratio at most 3 : 1, and the total pixel count between 655,000 and 8,290,000. The harness computes legal sizes from the spec's aspect ratio and the configured resolution tier: 1K, 2K, and 4K correspond to roughly 1.05M, 4.19M, and 8.2M pixels (at 3 : 1, 1776×592, 3552×1184, and 3840×1280).
  - **Gemini** (`api = "gemini"`, the Nano Banana series): goes to `<base_url>/models/<model>:generateContent` and can only use fixed ratio tiers (1:1, 2:3, 3:2, 3:4, 4:3, 4:5, 5:4, 9:16, 16:9, 21:9); the resolution tier is the configured `size`. Reference images go in the same request.
  - Facts from the official docs (checked 2026-11-16): `gpt-image-2` is marked Deprecated and the newer models are `gpt-image-2.5-*` and `gpt-image-2.6-*`; Gemini recommends `gemini-3-pro-image` for diagrams. Which models and sizes a relay supports is whatever testing shows.
- **gpt-image draws on a blank canvas** (2026-11-16): with no sketch, gpt-image's candidates don't go through the "generations" endpoint; instead a white canvas at the target size is attached and the "edits" endpoint is used, with the prompt opening "draw the whole figure on this blank canvas". Why: the relay in use has a model judging intent in front of its image endpoints, and prompts like QSRC's, which say "draw a photo on a desk in the figure", were taken as "edit a photo that wasn't provided" and refused. Long and short prompts and declarations in both English and Chinese were all refused; attaching the white canvas passed on the first try. The white canvas also pins the output size. Gemini uses generation as usual.
- **Candidate count** = number of models × number of layout directions (`[image] directions`), at most 6. During testing the default is 1 model and 1 direction.
- **Switching models** (added 2026-11-22): `[[image.models]]` may hold several tables; one with `enabled = false` keeps its config and key but draws no candidates, and the fallback endpoints inherit from the first enabled table. In pi, `/figo-Imager show` shows each model (a key is shown only as present or not) and whether the config is usable, and `/figo-Imager use <model>` chooses which models draw (on the command line, `figo image show|use`). `use` only changes each table's `enabled` and keeps the file's comments; a new config that fails its check (missing key, more than 4 candidates) is not written. New models and keys are still written into `config.toml` by hand. The template (`figo/config.example.toml`) sets up two since 2026-12-16: Nano Banana Pro (`gemini-3-pro-image`) draws by default, and Nano Banana 3 (`gemini-nano-banana-3`) waits with `enabled = false`.
- **Fallback endpoints** (added 2026-11-20): each candidate first tries its own model twice, and if that fails, the endpoints in `[[image.fallbacks]]` are tried in order, each twice; the record's `fallback` says which endpoint drew it. Fallbacks don't increase the candidate count. Why: a relay's 429 (quota exhausted) and timeouts last for minutes, so retrying the same endpoint immediately is useless, while switching relays often works.
- **Resolution and quality**: configured per model in `config.toml`; `size` is 1K / 2K / 4K (default 2K) and `quality` is low / medium / high (gpt-image-2.5 and 2.6 also have xhigh / max; whether a relay supports them is untested). Candidates are generated at the configured resolution, 2K by default, so illustrations cropped out of them stay sharp, and the "enlarge and redraw after picking" step is gone.
- **Generation failure**: after one retry, a failure errors out and stops the run; with no image model configured, startup errors immediately. There is no falling back to pure code drawing.

**Prompts**

- Written into the spec by the agent as `image_prompts`, one per layout direction (§7). Before sending, the harness appends a fixed block of **structural constraints**: clear boxes and arrows, lines straight or orthogonal, arrows not crossing boxes, no crossings, roomy spacing, white background. **Style is not constrained**: gradients, shadows, and illustrations are all allowed. Reconstruction draws gradients as SVG gradients; shadows cannot use SVG filters, because Chromium rasterizes filtered content when printing to PDF and the export check would catch it (found in a real run on 2026-11-16), so they can only be simulated with an offset dark shape. The style note and preferences are appended too.
- **An image prompt has two parts** (decided 2026-11-16): the **system prompt** is fixed by the harness (`figo/figure/guides/image_system.md`) and sent with every request: fewer words, more drawing (changed 2026-11-17; it used to say "distil, few and large elements", and real runs came out thinner than the official vanilla figures). Content is still distilled, but every module must be drawn; illustrations and data thumbnails that explain content already named may be added; modules, steps, and arrows may not be added, and no modules, data, results, labels, formulas, or numbers may be invented to add richness (decided 2026-11-19; tightened 2026-11-26): illustrations and data thumbnails (waveforms, token grids, feature-map stacks, noise textures, heatmaps, curves, thumbnails, 3D blocks, icons), split into panels when there are stages, each with a short title, reading like bullet points but without (a)(b)(c) labels (changed 2026-11-17; labelled only when your instructions ask for labels), magnified insets for key modules, and gradients, card stacks, and light shadows for depth; text is only short names, only a few key formulas are kept, and the structure is clean. The layout direction is the most suitable of four layouts for the method, with the number set by `[image] directions`, and at 4 all four are drawn (decided 2026-11-18; your config is 4 now): a main flow with magnified insets of key modules (the "anatomy" layout), side-by-side stage panels, stacked horizontal bands (e.g. training above, inference below), and the method's own shape (a closed loop, a branch that forks and merges, hub and spokes). These four come from counting PaperBanana's 298 reference figures, 82% together (the counting notes are on the `experiments` branch); the exemplar library's composition labels use the same names, so each direction can retrieve exemplars by its own layout. The agent writes the most suitable one first; when the OCR prescreen scores are within 0.05, the first one wins. Gemini receives it through `systemInstruction`; gpt-image's endpoint has no such field, so it is prepended to the user prompt. The **user prompt** is written by the spec-writing agent following the image-prompt skill (combining your input and answers), also distilled rather than copied: when the input is itself a long prompt, keep its intent, structure, and hard constraints, and distil the rest. The earlier "better too detailed than too sparse" and the item-by-item check of quoted original text (decided earlier that same day) are withdrawn: in real runs, copied prompts made the image model draw the figure over-full, with formulas piled up. The candidate `.txt` records the two parts separately.
  - **You choose 1 reference image from each set, or none** (decided 2026-11-24, replacing the agent picking 2 representative images): after the style session and before the blueprints, one question per direction shows that set's 5 images, with 5 numbered options plus "none"; the recommendation is the image cited most in the contract's entries (`evidence` already records it, so it is a direct count), and with no asker the recommendation is taken. Choosing "none" sends only the contract text with no image (the wording then has no "attached"), still counts as style input, and adds no default look. The result is stored in `exemplars.json`'s `reference`, not asked again on resume, and cleared when a different set is chosen. In the 2026-11-23 comparison the "2 representative images" arm won the most, but the agent chose them then and a borrow list came along; the current approach has not been compared again.
  - **Look belongs to the style layer, and prompts divide by layer** (decided 2026-11-24; the direction prompt's detail budget raised 2026-11-26): palette, depth, and finish used to be stated once each in the system prompt, the direction prompt, `preferences.md`, the contract, the borrow list, and the reference images, and contradicted each other (the system prompt wanted gradients and shadows while the contract wanted flat; the system prompt wanted "no empty space" while preferences wanted white space). Now: the system prompt keeps only content and structure rules (`image_system.md`), the default look (gradients, card stacks, drop shadows, pastels, density) sits separately in `image_look.md` and is added only when this request has no style input at all; the direction prompt writes only content, layout, how each component is drawn, relative sizes, positions, and connections (700 to 800 words for a full method figure, 800 at most; a simple figure may be shorter, and no component has to be written to a quota), and no look unless you ask for it; the style session sees `preferences.md`, and the contract agrees with it; conflicts are settled by one sentence: your reference images, then preferences and `--style`, then the shared contract, then the default look, and content and structure rules are not changed by any look (`figo/figure/exemplars.py`'s `PRECEDENCE`); reference images are shrunk to 1600 px on the long side before sending. A full request is shown in [image-prompt-input.md](image-prompt-input.md).
  - **The spec session has network access** (decided 2026-11-29): the spec session has pi's `bash` open by default and follows the `web-research` skill to use the arXiv API (no key needed; Brave search is also available when `BRAVE_API_KEY` is set) to find related papers, download their method figures from the arXiv HTML pages, and use `read` to see how others draw the same kind of robots, data, and baselines. When it is unsure how to draw something, it searches before asking you. Drawing inspirations go straight into the brief's `Drawing` and the direction prompts (in its own words, not copying layouts or text); anything the paper doesn't say (baseline modules and so on) goes only into the brief as an Assumption and enters the spec only after you confirm it, with `ref` as `web:<n>` and the sources recorded in `notes/sources.md`. The goal is a better figure. Changed 2026-12-13 to **always search**: in real runs the figures that had been researched online came out better, so the spec session always looks up the closest prior work or baseline method figure, and how everyone else draws each concrete thing in the figure (robots, sensors, data shapes), before writing the brief. This is a requirement in the prompt and the skill, not a hard gate (your call, 2026-12-13): the tool writes an opening log to `.figo/research.jsonl` that the agent cannot change; when `notes/sources.md` cites no page or figure of another paper that was actually opened in this run (the paper's own pages don't count) and has no `## Searched` section saying what was searched, `submit_spec` still freezes the spec and only notes in the result that no search was made. Each spec session searches at most 8 times and opens at most 6 pages (`figo/figure/research.py`). The paper's own pages and original figures are not blocked. The style session is unchanged, and searches only when the exemplar library falls short.
  - **De-AI look** (decided 2026-11-29): boxes are right-angled rectangles throughout (modules, region boxes, insets, data cards), keeping shapes that carry meaning themselves (trapezoid encoders, circular nodes, cylinders). Image models default to rounded corners, hence the explicit line in the system prompt; prompt only, no check, and the SVG is still measured and reproduced from the blueprint; flat, with no shadows, gradients, glossy or stacked cards; all arrows straight or right-angled, feedback and loops as right-angled polylines rather than curves; typography still aligned in rows and columns with one reading direction. The white canvas and white region interiors of 2026-11-29 were dropped on 2026-12-14: figures came out too plain, so region fills are now the style's to decide (the shared contract, the preferences, the references), like any other look.
  - **A picked reference sets the look** (decided 2026-12-15, after the candidates of `a-pre-training-framework-for-relational-2` came out in one palette with square corners against three quite different references): with a figure picked for a direction, the request leaves out `preferences.md` and the set's shared style, says "draw in the look of the attached figure", and carries the look sections of that figure's own library analysis (Palette, Text, Arrows, Depth and finish, from the copy in `exemplars/analysis.md`; never Composition or Visual vocabulary, which describe its parts); the square corners and right-angle arrows of the De-AI look move to `guides/image_shapes.md` and are added only when no picture sets the look (no picked figure, no `--ref`, not an edit). Order: the `--style` note, then the user's own `--ref`, then the picked figure. With "none" picked, everything stays as before. The layout still comes from the brief, never from the reference. Details in [image-prompt-input.md](image-prompt-input.md).
  - **The soft look is allowed everywhere, and is the default** (decided 2026-12-16, after a gemini-3-pro-image candidate of E1's `test_15`, drawn in the look of a picked reference, came out with rounded modules, soft color washes, hatched frames, and hand-lettered labels, a look the user wants by default): the system prompt no longer fixes a Times-like serif, flat fills, square corners, or right-angle arrows, with or without a reference picture; `guides/image_shapes.md` is deleted. It still excludes drop shadows, glow, gloss, and 3D blocks, and so does `EXCLUDED_LOOKS` (gradient fills, rounded corners, and curved arrows are off the list). With no style input at all, `guides/image_look.md` now describes that soft look in words (no picture is sent). The SVG is not held to it: reconstruction still sets text in Termes and draws what it can measure.
  - **The default look comes whenever no picture sets the look** (decided 2026-12-16, the same day: the user's own runs never saw it, since `preferences.md` and each direction's shared style both counted as style input): the default look is added to the system prompt unless the request carries a picture to take the look from (a figure picked from the library, the user's `--ref`, a favorite, or the parent of an edit). It opens by saying where it gives way: the user's `preferences.md`, `--style` note, and `--style-preset` outrank it; the set's shared style only adds what it leaves open, so the contract's Palette section is not sent (the contract keeps it in the pack), and the old precedence line goes only with the user's own pictures. The repository's `preferences/preferences.md` (a saturated journal palette) is deleted, so a fresh checkout draws in the default look; `preferences/palettes/use.py <card>` writes the file again for someone who wants a palette.
  - **Image prompt overhaul** (decided 2026-11-29, two rounds of grilling): the reason is that the same rule was stated three times — in the system prompt, in `preferences.md`, and in the contract — while the contract also carried another set of hex values and entries conflicting with the new rules (band tints, extruded slabs), the direction prompts leaked look words and self-invented arrow labels, and `test_6`'s candidates were thin with oversized thumbnails. Now:
    - **The fixed look is stated once, in the system prompt** (`image_system.md` rewritten into six sections: CONTENT / TEXT / COMPOSITION / SIZE AND DENSITY / LOOK / ARROWS); `preferences.md` keeps only PALETTE and COLOR USE, sent as its own paragraph; the typography (a Times-like serif) and font-size rules were removed from the image prompts on 2026-11-29 and left to the image model (the SVG still uses Termes, see `docs/fonts.md`). `image_look.md` keeps only the default palette.
    - **Richness**: the system prompt asks to "draw it, don't box it": inputs and outputs are realistic thumbnails (scenes, robots, document pages, point clouds), data is drawn as data, and a module shows what it is doing; data visibly changes along the flow (one part's output is the next part's input); one small picture explains the key mechanism (before and after, a process in a few steps); a part whose internal steps the paper states may carry a small inset. No added modules or labels. `intent`'s `Drawing` writes these pictures for each `Must show` component, and you see them, and can ask for more, when confirming; `image-prompt` copies them and makes them more specific. Principles only, no code check (what a picture shows cannot be verified reliably); `intent`'s `Must show` must keep the mechanism of "why the method works", leaving only end labels, proofs, and hyperparameters to the caption.
    - **Size**: modules are the largest; inputs, outputs, and data pictures are about half a connected module's height or less and are not boxed separately; empty space gets internal detail rather than bigger shapes. The direction prompt writes each part's size relative to its neighbors. When asking about the aspect ratio, recommend by density: about 6 parts per row or column or fewer recommends 21:9.
    - **One palette per request; the contract only says how to draw**: when `preferences.md` has hex values, the contract's whole Palette section is not sent (nor the color roles), and which color marks which component is left to the image model following COLOR USE; the contract's palette is still stored in the pack. The drawing vocabulary is removed from the contract: the direction prompt already writes what each part is drawn as, and saying it again in the contract only duplicates and conflicts (e.g. "thumbnail with a frame"). The contract now holds only palette, richness, finish, and lines_and_text (`figo/figure/exemplars.py`).
    - **Check rather than remind**: `figo/figure/style.py`'s `EXCLUDED_LOOKS` lists the excluded looks (shadow, gradient fill, 3D block, glossy/glow, rounded corners, curved arrow; a tinted region was removed from the list on 2026-12-14; it matches look words only, so content words like "gradients" or "3D point cloud" don't count). `induce_style` refuses entries that ask for these looks; `submit_spec` sends back direction prompts containing these words, direction prompts under 40 words per component (600 at most), and `labelled '…'` text that is not a spec label.
- **The full prompt actually sent for each candidate is saved as `blueprint/candidates/<name>.txt`**, alongside the image and the provenance JSON, as an inspectable process file in the working chain. Image-to-image comments are saved the same way.
- With a sketch, the sketch goes in as an input image through image-to-image. This run's reference images and favorites are passed to the model as input images too (wired up in M4), not written into text only.

**Prescreen and choice**

- Every candidate goes through RapidOCR first: the text read is compared against the spec's labels one by one, and found, misspelled, and missing ones are marked; text boxes that overlap are marked crowded. The result is annotation only, with no automatic elimination; the highest score is recommended. Line crossings can't be measured reliably on a bitmap and are left to the SVG gate.
- You pick one in pi; you can also write comments (e.g. "move the encoder to the left"), and the system edits that image by image-to-image, gives you the new one to pick, over as many rounds as you like. The chosen one is copied to `blueprint/blueprint.png`.
- A run that doesn't ask (`--no-ask`) takes the recommended one automatically and says so in the report.

**Reconstruction**

Since 2026-12-14 this step runs only in `/figo-edit`'s reconstruct, against the original image and with no spec; the spec components and spec text mentioned below now mean the boxes and OCR text lines in the original image (see [edit.md](edit.md)).

- **Scene graph** (`layout.json`): the agent looks at the blueprint and the OCR results and marks each component's box, each group's box and title box (`zooms` for magnified insets), boxes the blueprint drew extra (`extras`), each edge's waypoints (`curve` when curved), each piece of visible text, and the illustration regions to crop straight from the blueprint. Coordinates are the blueprint's pixel coordinates. `preview_layout` draws it on the blueprint for the agent to verify, and also test-compiles once in memory, listing the errors compilation would produce using the gate's checks (not written to the pack, added 2026-11-20), so the agent can fix errors in the layout itself (a group box not containing its members, overlapping boxes, and so on) before freezing; `submit_layout` validates (boxes and points inside the blueprint, referenced objects existing, arrows not crossing pictures, unique ids) and freezes, freezing the structure with it (§7).
- **Measurement**: numeric attributes are measured from pixels by code, never estimated by the agent: fill and stroke color, stroke width, and corner radius of nodes and groups; text color, size, and weight (each OCR text line is estimated twice, once from ink height and once from ink width, and the smaller wins: OCR boxes often take in the line above, a border, an icon, or a subscript, all of which only inflate the estimate; the width is converted using Arial's width table, see `canvas/text_metrics.py`, then multiplied by this blueprint's font-width factor relative to Arial: image-model fonts are usually narrower than Arial — one Gemini blueprint was 0.83 — and without the correction the size comes out about 20% too small. The factor is the 75th percentile of "width estimate ÷ height estimate" over all body lines, clamped to 0.6–1.2; formula lines and lines of fewer than 3 letters don't take part. Weight comes from stroke thickness, see [fonts.md](fonts.md)); edge color and width. **Shapes** are automatic by default (added 2026-11-18, `canvas/outline.py`): take the box's solid outline (fill the interior, remove attached arrows with an opening), compare it against a rectangle, rounded rectangles at several radii, an ellipse, and a diamond, and use that regular shape at an overlap (IoU) of 0.95, preferring the simpler shape when equally good; when none fits (trapezoids, hexagons, stacked cards), trace the outline as a polygon and draw it as a `path`. The agent can override the shape in the layout. Semantics (membership, which illustrations to crop) are the agent's judgement. SVG text uses TeX Gyre Termes throughout, with sizes converted from the blueprint's font by cap height, and bold following the blueprint.
- **Compilation**: deterministic code compiles the layout and measurements into a first `figure.svg` that follows the representation contract (`ph-*` attributes). Blueprint coordinates are scaled by "canvas width ÷ blueprint width"; when the blueprint's ratio differs from the spec's by more than ±3%, the two axes are scaled separately to make up the difference. The spec's ratio can only be a tier the image model can draw (§7), so the difference is usually about 1% (Gemini's 21:9 is really 3168×1344).
- **Illustrations**: things that are hard to redraw faithfully (photos, charts, scatter plots, heatmaps, layer stacks, small diagrams with their own labels) are cropped whole from the blueprint and embedded as bitmaps in the SVG (`assets/`), with provenance recorded as "which blueprint, which pixel region". Since 2026-11-18 crops may contain text: text the spec doesn't name (axes, legends, notes) stays in the image; the OCR boxes of spec text the SVG must write are painted out at compile time with the surrounding background color, and SVG text is written in the same place, so no text appears twice and the spec content stays editable and checkable. The earlier rule that "crops must have no text" forced complex structures to be hand-drawn, and real runs mangled scatter plots and layer blocks alike. During refinement, `place_crop` can crop any region of the blueprint into the figure; when a single object sits on a panel background (an icon, a layer stack, a small illustration), `clear_background` can knock the surrounding background out to transparent (see below). Boxes, arrows, spec text, and simple icons are always vector.
- **Arrows follow the blueprint** (decided 2026-11-18): any direction (diagonals, polylines, curves via `curve`), and neither the image prompt nor the SVG guide requires orthogonal lines any more. Color, width, and dashing are measured from pixels (a dashed line requires an evenly repeating dash-gap pattern, at least 3 pixels, and irregular gaps where a curve deviates from its route don't count); arrowheads `head`, two-way `both`, and block arrows `block` (traced from pixels as a polygon) are written by the agent in the layout. Arrows the blueprint drew extra are marked `extra` and become `extra-edge` in the SVG. The code is in `vector/arrows.py`.
- **Implied relations** (decided 2026-11-18, deleted 2026-12-14): under spec-driven drawing, every spec relation needed an arrow, and relations the blueprint expressed with panels, illustrations, or adjacency could be marked `implied` in the layout. Reconstruction draws only the arrows the original drew, with no spec relations to match, so `implied` and `figure/implied.py` were deleted with the spec-driven branch.
- **Layers and crops** (decided 2026-11-18): in real runs a crop took the blueprint's arrows with it, and drawing another arrow in the SVG put it out of place; crops not belonging to an object were drawn last and covered arrows and text. Now compilation patches the arrows and spec text that the SVG draws for itself out of the crops (`cv2.inpaint`, removing only those strokes and restoring the surrounding gradients and textures, `vector/crops.py`); layer order is fixed at pictures, arrows, text, with all text in a top text layer recording its owner via `ph-owner`; pictures act as obstacles (during layout a route through an unrelated crop reports a problem; the gate is in §8); an unframed component's arrows snap to the edge of its picture.
- **Depth** (added 2026-11-18, `canvas/fills.py`): a box's linear gradient is measured from pixels (two stops, one of 8 directions, looking only at pixels close to the fill color, treated as solid when the ends differ by less than 12, and a middle that doesn't lie between the ends doesn't count) and so is a drop shadow (dark bands on two adjacent sides outside the box and none on the opposite sides, drawn as an offset dark shape rather than a `filter`). Radial glows are not measured and come from crops.
- **Refinement**: the agent edits the compiled result with the existing edit operations: fixing gate items, adding formulas (`place_formulas`, which writes the snippet straight into the figure), adjusting details. After every change the observation includes a "blueprint | render" side-by-side. Deviating from the blueprint serves only two purposes: fixing a failed gate item, and correcting a typo to the spec (already fixed when `target.json` was frozen, see edit.md).
- **Background removal** (decided 2026-11-20): clearing by the picture's edge color (`figo/assets/background.py`): take the most common color along the edge, flood-fill from the edge pixels of that color, and clear only background connected to the edge, keeping the whites and light colors inside the subject. No model, no GPU, Pillow only, a few to a hundred-odd milliseconds per image. rembg's `isnet-general-use` (letting a model guess the subject) was tried: on real crops, layer stacks went translucent, a waveform with a grid was almost entirely removed, and heatmaps and photos were left with a small patch; edge-color clearing kept layer stacks, waveforms with grids, distribution curves, and cards intact. Limitation: background enclosed by the subject (between a scatter plot's lines) can't be cleared. Charts, heatmaps, and photos are a single block of content and must not be cleared, so blueprint crops are kept whole by default and the agent decides whether to turn it on (`place_crop`'s `clear_background`).
- **To do**: measuring gradients and shadows from pixels. For now the agent fills them in itself.

**Local assets** (M5, `figo/assets/` and `vector/asset_tools.py`): icons and small diagrams the blueprint lacks, or that were cropped badly, are supplied on demand by the drawing agent with tools, decided 2026-11-17:

- **Vector icons** (changed to a local icon library 2026-11-21):
  - **Curated set** (the only set a run uses): `icons/` in the repository, committed with it. `icons/concepts.json` lists 90 concepts common in AI method figures (counted from the analyses of the exemplar library's 565 images, e.g. frozen vs trainable, document, database, robot, GPU, brand logo, cell), each with search terms and 2 to 3 hand-picked icons, monochrome recolorable ones preferred, plus one colored, 253 in all. `figo icons curate` copies from the full library to `icons/<iconset>/<name>.svg` following that list and writes `icons/index.json` (concepts as categories, search terms as aliases). Your own icons go in `icons/<iconset>/` too, outside the index, and rank first in search; re-curating doesn't touch them.
  - **Full library** (used when picking icons): `figo icons build` downloads 10 pinned sets of about 36,000 icons into `<home>/cache/icons/` (not in git, rebuildable). Monochrome, recolorable mdi, carbon, tabler, lucide, healthicons; the biology and chemistry Bioicons (pinned GitHub commit, whole package downloaded); brand logos simple-icons, logos; colored icon-park, fluent-emoji-flat. The list is in `figo/assets/icon_sources.py`. noto (almost entirely gradients) and material-symbols (duplicates mdi) are not included. `figo icons search <term> --catalog --sheet x.png` searches the full library.
- **Parts** (2026-11-25, `figo/vector/parts/`): things in the blueprint made of flat shapes and measurable from pixels are drawn as editable vectors rather than cropped. Three kinds:
  - `grid`: squares in rows and columns (token rows, matrices, heatmaps, color bands, legend swatches).
  - `stack`: several layers offset and stacked; `sheets` are flat rectangles offset layer by layer, `slices` are blocks seen at an angle and cut into slices.
  - `cylinder`: a database.
  The division of labor: the agent recognizes what it is and counts it (rows, columns, layers, style), and the tool measures the rest: the actual positions of cells and layers (image models space them unevenly), fills, strokes, corner radii, depth. Stack geometry is fitted by "draw it and compare": a grid search over the two parameters the style allows, picking the pair whose outline and edges match best. The agent writes them in `layout.json`'s `parts`, the compiler draws them at `submit_layout` time, attached under their node, extra box, or group; anything missed is added with `trace_part` during refinement. When something can't be measured (say the box is not a two-column grid at all), `submit_layout` refuses with `invalid_layout` and says why. The principle is generalization, not tuning for individual figures: small differences are covered by `compare_region` and `measure_region` in refinement. Separated thin slabs and wave-bottomed document stacks are still crops for now.
  - **Cleaning** (`figo/assets/svg_clean.py`): icons are untrusted input. Keep shapes, gradients, clip paths, masks, and internal `<use>`; remove scripts, external links, images, text, and editor-private tags; rewrite class rules in `<style>` and `style` attributes as plain attributes; prefix internal ids with the element's id when placing.
  - **Accepted by the environment** (`figo/assets/icon_build.py`): render once before and once after cleaning (16×16 cells of 48 px per page); anything with more than 3% of pixels changed, or that renders blank, is rejected, with the reason recorded in `build.json`.
  - **Search and selection**: `find_icons` matches by name, alias, category, and icon-set name in `icons/` (no network) and returns a numbered list and a numbered contact sheet; the agent picks from the image. `place_icon` sets `currentColor` to the given color (colored icons with `recolor: false` keep theirs). Provenance records the license and author, so CC BY icons can be attributed.
- **Generated images**: `generate_asset` uses the first image model to draw a single subject, then places it in the given box. Transparent background: gpt-image is asked for `background: "transparent"` directly; other models draw on white and the background is cleared to transparent by edge color (see above), then blank edges are trimmed. OCR checks the original image for text and refuses if there is any.
- **Provenance**: all recorded in `assets/provenance.json` and listed in the report; the gate requires every `<image>` to have a known provenance (§8).

## 11. The judge

Visual review (M4, originally `figo/figure/review.py`: once the drawing agent had passed the gate, a reviewer with a fresh context looked only at the rendered image and the spec and raised semantic and aesthetic points) was deleted on 2026-12-14: `/figo-paper` stops after the blueprint, the drawing session no longer runs, and the review has no caller; reconstruction measures against the original image and doesn't need a reviewer's taste. Once the gate passes, reconstruction is pointed at the places still differing from the original by residual rounds instead ([edit.md](edit.md)). See §19.

- **The judge** (decided 2026-11-18, now in `figo/judge.py`): configured in `config.toml`'s `[[judges]]` (called `[[eval.judges]]` until 2026-12-14, renamed when evaluation left the product; the old name errors out and suggests the rename), and only one is used: `gpt-6-sol`, which labels and analyzes images in the exemplar and poster libraries (`figo library label` / `analyze`, `figo library poster label` / `analyze`), and which `figo doctor` checks. The judge must not come from the same vendor as the image models: on the same test_250, a Gemini judge rated its own blueprint; Claude Opus 5.5 had the original win all 15 times on fidelity, separating nothing; GPT-6-sol ranks in agreement with Gemini and separates the scores. The evaluation that compares generated figures against originals item by item using the PaperBanana comparison protocol (`figo eval`) is not on main; it is on the `experiments` branch.

## 12. Terminal interface (pi)

Since 2026-11-20 the entry point is `/figo-paper` in pi ([pi.md](pi.md)); the former Dashboard (`figo dashboard`, `figo/dashboard/`) is deleted, see §14.

- Asking questions, picking the blueprint, watching progress, interjecting, and stopping (`/figo-stop`) all happen in pi.
- **Mid-run** you can interject (pi's Enter / Alt+Enter), but the agent's spec stays frozen, and course correction goes through revision (§13).
- To see how a run went, read `transcript.jsonl`, `result.json`, and pi's own session files in the asset pack; `.figo/events.jsonl` no longer exists.
- **The other commands are in pi too** (decided 2026-11-21): every command starts with `/figo-` (`/paper`, `/ask`, `/stop` were renamed to `/figo-paper`, `/figo-ask`, `/figo-stop`), grouped by object: draw, ask, stop, plus `/figo-pack`, `/figo-icons`, `/figo-library`, `/figo-doctor`, and others, with the operation chosen inside the group (there were also `/figo-batch` and `/figo-eval` for evaluation then; they are on the `experiments` branch now). Commands are generated from the Python catalog (`figo/cli/catalog.py`), and the extension hard-codes none of them. Anything that costs money, takes time, or changes data asks first, and only one background command runs at a time. The chat model calls the same set of commands through the `figo_command` tool, with the same rules. Extend pi, never fork it. Details in [pi.md](pi.md).
- **The browser** (decided 2026-12-14): `figo web` runs the same `/figo-paper` flow from a page ([web.md](web.md)). It starts `pi --mode rpc` with the extension and relays between pi and the page, so the questions, the rules, resume and stop are the extension's own and no pipeline logic moves into the web server. This reverses the 2026-11-20 call that pi's terminal is the only front end (§19), not the reasons for deleting the dashboard: that one ran its own pipeline beside pi's, and this one has none.

## 13. Revisions and variants

- **Revisions**:
  - After delivery, write revision comments and start a revision run. It continues from the latest version, just as autonomous, and must pass the same hard gate.
  - The spec is unchanged by default; to add or remove components, change the spec first, then revise.
  - Objects the revision comments don't mention are compared by object ID before and after, and large changes are recorded as warnings.
  - Every revision stays on the version timeline, and you can go back to any version.
- **Images are kept only for key versions** (decided 2026-11-18): every change records a version, and each stores three images (render, ID overlay, blueprint side-by-side), about 1.5 MB; a run with 30 changes leaves 50 MB. The images are for the working agent, so at delivery only the session start, the compiled first version, the version each residual round saw (from 2026-12-14; previously the version each visual review round saw), the delivered version, and the last version keep theirs, and the rest have theirs deleted, with source files, scenes, and check reports kept, so any version can still be restored, compared, and re-judged (`pipeline.slim_revisions`). Measured: one pack went from 49 MB to 13 MB.
- **Variants**: generate 1–3 in parallel, each with a different layout or style, each passing the gate on its own. Compare them side by side, and the chosen one becomes the delivered figure. Default 1; supported from M6.

## 14. Agent and authentication

- **Decided 2026-11-20: keep only `pi` and `scripted`.** Why: only pi is used now, and the Claude Code, Codex, and DeepSeek Harness backends, the MCP server, and the entry-point plugin mechanism are all deleted.
- **2026-11-25: `scripted` is gone too.** Users only ever plug in pi and a second backend is no longer maintained, so the product has only `pi` (`figo/planner/pi.py`); `build_planner` constructs `PiPlanner` directly, and the registry, `--planner`, and `--script` are deleted with it. Offline tests use the fake planner and fake extension channel in `tests/unit_tests/fake_planner.py`, which are not product code.
- **`figo library label` / `analyze`** no longer use Claude Code; they use the judge configured in `config.toml`'s `[[judges]]` (`Judge.consult`, plain HTTP), and `--model` names the judge.
- **Skills** (decided 2026-11-18): the system prompt lists the phase's skills (name and description), and the agent reads one in full with `read_skill` when it needs to. Skills hold only how to work, with no statistics or provenance. Details in [skills.md](skills.md).

## 15. Runtime environment and dependencies

- **System and toolchain**: Linux, Python 3.12 or later (3.13 recommended), with the environment managed by pip or uv.
- **Browser**: required; found in the order Playwright's pinned Chromium → Chrome, and `FIGO_BROWSER` can name one; if none is found the run errors out, with no estimate fallback. To make geometry measurements comparable across machines, Playwright's Chromium is used consistently, and every version record writes down the browser name and version number.

| Purpose | Library |
|---|---|
| Rendering, measuring, printing PDF | Playwright (driving Chromium) |
| PDF parsing | PyMuPDF 2.1 (the layout model ships in the package, so it installs in China) |
| LaTeX parsing | pylatexenc |
| PPTX export and validation | python-pptx |
| Text checks on generated assets | RapidOCR |
| Box shape fitting and outline tracing, region comparison | OpenCV (opencv-python-headless) |
| Formulas (optional) | XeLaTeX, dvisvgm (system TeX Live); without them the figure simply has no formulas, see [fonts.md](fonts.md) |

- **System software** (since 2026-11-24): pip-installable libraries come first. System software that is genuinely needed goes in the `Dockerfile`, is called only where it is used, and when missing either fails with a clear error or is skipped and named in the report. TeX Live already works this way; LibreOffice renders PPTX to images for checking (M7, M11) and only records warnings, without entering the hard gate. Anything a pip package already covers is not installed: PyMuPDF replaces poppler's `pdfinfo`, `pdftoppm`, and `pdftotext`, so neither poppler nor ghostscript is installed; fontconfig and cairo are not depended on either.
- **CI**: Linux only. GitHub's Linux runners install Playwright's Chromium, so browser-dependent tests run in CI too; no test touches the network or calls a model.

## 16. Storage and configuration

User data and code live in the same directory (the repository root), and except for the exemplar library and favorited reference images (`preferences/`) none of it goes into git (see `.gitignore`). The exemplar library `library/` is committed (decided 2026-11-19; the repository is private), holding reviewed images, labels, and analyses, about 550 MB. `FIGO_HOME` moves all of it elsewhere, e.g. the D drive:

```text
<repo>/
├── config.toml                 image generation, judging, and other config, with keys
├── packs/                      asset packs, one per task, in folders by task; layout in architecture.md
│   ├── paper/<name>/           paper projects: the method figure (figures/fig-<slug>/)
│   ├── poster/<name>/          poster packs
│   └── edit/<name>/            standalone edit packs
├── cache/                      download cache: arXiv papers by versioned ID
├── preferences/                favorites: favorited reference images, preferences.md (hand-written) (M4)
├── styles/                     built-in style library (M4)
└── library/                    both libraries, both in git
    ├── paper/                  exemplar library (paper method figures): reviewed images in folders by topic (agent_reasoning, etc.), index.json holds labels and analyses
    └── poster/                 poster library: other papers' conference posters, in folders by orientation and layout, index.json holds labels
```

- It has been laid out this way since 2026-11-10 (it used to be in `~/PaperHarness/`, moved into the repository at your request).

- After the gate passes, `figure.pdf` is copied into the paper project at the path you name, e.g. `fig/method.pdf`. Nothing else is ever written into the paper project.
- Example config (the `[image]` keys became multi-model on 2026-11-16, `[[judges]]` was decided 2026-11-18 and renamed from `[[eval.judges]]` on 2026-12-14):

```toml
[image]
directions = 1                          # layout directions per model; candidates = models × directions, at most 6
aspect = ""                             # the figure's aspect ratio, one of aspects; empty means ask during clarification
aspects = ["1:1", "2:3", "3:2", "3:4", "4:3", "4:5", "5:4", "9:16", "16:9", "21:9"]
                                        # allowed ratios; with Gemini configured, only its tiers; omitted means all tiers

[[image.models]]                        # one table per image model, as many as you need
api = "openai"                          # openai (OpenAI-compatible gpt-image) or gemini
base_url = "https://api.example/v1"
model = "gpt-image-2.5-flare"
quality = "high"                        # openai only: low / medium / high, newer models also xhigh / max
size = "2K"                             # 1K / 2K / 4K, accepted by both APIs
api_key = "sk-..."                      # or key_env to name an environment variable

# [[image.models]]
# api = "gemini"                        # api defaults to gemini when omitted
# base_url = "https://generativelanguage.googleapis.com/v1beta"
# model = "gemini-3-pro-image"
# api_key = "..."

# [[image.fallbacks]]                   # fallback endpoints: tried in order when the main endpoint fails twice (429, timeout, relay down)
# base_url = "https://another-relay.example/v1beta"
# api_key = "..."                       # only what differs from the first model; api, model, size, quality come from it

[[judges]]                              # the judge (exemplar library labeling and analysis); the first table is used, more as fallbacks
api = "openai"                          # openai (OpenAI-compatible /chat/completions) or gemini
base_url = "https://api.example/v1"
model = "gpt-6-sol"                     # a different vendor from the image models
api_key = "sk-..."                      # or key_env

# [limits]                      # M1 sets no caps; later, only to prevent runaway runs, never part of acceptance
# image_usd_per_run = 10
# minutes_per_run = 45
# tool_calls_per_run = 300
```

## 17. Starter papers

**Starter papers**: all arXiv papers with LaTeX source, avoiding NeurIPS 2025 because PaperBanana-Bench is drawn from NeurIPS 2025 and must be kept for evaluation, so the two must not overlap. Every method figure was actually downloaded, rendered, and looked at:

| Paper | Method figure | Difficulty | What it tests |
|---|---|---|---|
| [2605.11987](https://arxiv.org/abs/2605.11987) Random-Set GNNs | Fig. 2 | Simple | one left-to-right line: input image → vector block → probability simplex |
| [2605.25061](https://arxiv.org/abs/2605.25061) GL-LFGNN | Fig. 1 | Medium | two branches, global and local, fused through a gate; dashed module boxes, subscript math, an operator legend; a one-sentence caption |
| [2607.00529](https://arxiv.org/abs/2607.00529) NoPA (ECCV 2026) | Fig. 2 | Complex | four stage panels, input and output boxes, embedded photos, depth maps, and 3D renders, a decision diamond, and matrices |
| Alternative: [2401.01326](https://arxiv.org/abs/2401.01326) ATG | Fig. 2 | Medium | encoder-decoder structure, many math labels |
| Alternative: [2606.06878](https://arxiv.org/abs/2606.06878) cross-view grasp | Fig. 2 | Complex | a two-branch structure with renders, the two branches sharing weights |

3D-Mem (basically photo collage) and RA-SGG (too dense) are not used. Starter papers are pulled by arXiv ID.

The development set (FigureBench, PaperBanana-Bench, Paper2Poster), the PaperBanana-Bench regression evaluation, `figo eval`, and unattended batch runs (`figo batch`, including the plan for the first baseline batch) are not on main; they are on the `experiments` branch.

## 18. Development workflow

- Follow the milestones in [roadmap.md](roadmap.md). Each milestone ends with a demo (in the dashboard from M2, in pi since 2026-11-20) and all tests passing, and the next one starts only after confirmation.
- Develop on the `v1` branch, committing once per milestone after confirmation. Confirm before pushing to the private GitHub repository.

## 19. Abandoned or paused directions

| Direction | Handling | Reason |
|---|---|---|
| The ablation ladder (five rungs: code, render, inspect, fill, ops) and fair cross-agent comparison | Deleted in M0, recoverable from git history | Ablation is no longer a research contribution |
| paper2poster | Paused; the poster task's code was deleted in M1, recoverable from the M0 commit; a rewrite was designed on 2026-11-24 (§21) | Method figures first; the rewrite follows §21 and M11 |
| Estimating positions from the source with no browser | Deleted in M1 | A browser is required; two sources of geometry would make check results inconsistent from one run to the next |
| Open source and licenses | Not doing it | Personal use only |
| Automatic memory (preferences) | Not doing it | Start with a hand-maintained favorites library and see how it goes |
| Execution memory (RPent's three layers: repair, layout, paper) | Removed 2026-12-11, recoverable from git history | The paper flow stops after the blueprint, so the drawing session it hung on no longer runs, reconstruction never wired it up, and the auto-merge was never called; stay simple for now |
| Mid-run course correction | Not in v1 | Conflicts with the fully autonomous principle; revisions replace it |
| Claude Code plugin entry point | Not in v1 | pi is the only entry point since 2026-11-20 |
| Dashboard (built in M2, `figo dashboard`) | Deleted 2026-11-20; a browser front end came back on 2026-12-14 as `figo web`, which drives pi instead (§12) | Only pi is used now; the other planner backends (Claude Code, Codex, DeepSeek Harness) and `figo mcp` were deleted the same day, not hidden behind a switch |
| Chinese UI and Chinese labels | Not doing it | The product is all English |
| Generated images as the final version | Not doing it | Bitmap, may misspell text, can't be edited; it is the blueprint, and the deliverable is the reconstructed, gated SVG |
| The SVG route that laid out freely from the spec | Deleted 2026-11-16 | The layout is decided by the blueprint now; a generation failure errors out instead of falling back to pure code drawing |
| The "content fills 90% of the canvas" gate | Deleted 2026-11-16 | Conflicts with "layout follows the blueprint"; replaced by a warning against the layout's content box |
| The drawing session and visual review (`pipeline.draw`, `review.py`, `answer_review`) | Deleted 2026-12-14, recoverable from git history | `/figo-paper` stops after the blueprint and has no caller; editable SVG comes uniformly from reconstruction, which measures against the original image, with residual rounds after the gate |
| The spec-driven SVG branch (spec coverage, aspect ratio, `implied` relations, formula checks, offset warnings against the layout; the spec branches in layout and compilation; `trace-blueprint`'s `with-a-spec.md`) | Deleted 2026-12-14, recoverable from git history | After the drawing session was deleted, only `figo check` on older packs used it; reconstruction has no spec at all. `figo check` now judges only reconstructed packs |
| Research notes (the old `research/`), process plans and specs (the old `docs/superpowers/`) | Moved off main, kept on the `experiments` branch; background only | Written before the repositioning |

## 20. Open questions

| Item | When decided |
|---|---|
| The built-in styles' exact categories and names | M4 |
| Whether gpt-image supports transparent backgrounds on the relay (it is usable either way, since white backgrounds get knocked out); the OCR threshold for "has text" (now a word of at least 2 characters) | M5 real run |
| The PPTX shape mapping, and the threshold for comparing against the SVG render | M7 |
| Whether gpt-image on the relay can output arbitrary sizes, and whether Gemini can be called through a relay | M3.5, tested with your key |
| Measuring gradients and shadows from pixels | After M3.5 |
| The first poster templates' exact topologies (4–6), the capacity contract values for each slot, the conversion of the body-text minimum size | M11 |
| The regression on the 100 PaperQuiz and Paper2Poster pairs | After M11 |

## 21. paper2poster (decided 2026-11-24, M11, unscheduled)

The survey of existing approaches is `research/paper2poster-survey.md` on the `experiments` branch. The decisions below were made with you item by item after reading the survey. Since 2026-12-11 the code is in `figo/poster/`: the root holds the shared pack (`pack.py`), spec, template parts, measurement, and gate, and each of the two agent phases is a subpackage (`brief/`, `fill/`), with the whole flow in `pipeline.py`.

### 21.1 What we borrow

No existing system can be adopted wholesale, so this combines three sources:

- **The skeleton is Reel's paper2poster**: fixed-canvas HTML, the browser measuring real geometry, and `slack` reporting "which section, its fill ratio, how many pixels short". The deterministic parts (`slack`, `polish`, `preflight`, `compose_poster`, `fit_logos`, `html2pptx`) move into `figo/poster/` as unchanged as possible, changing only the interface, with the MIT attribution kept; poppler calls become PyMuPDF. Reel's `SKILL.md` is not copied: it is split into Figo's per-phase skills (the `figo/figure/skills/` format), and the rules that "must pass" move into the gate, to be judged by the program.
- **Gate discipline learned from PosterMELD and PosterVisor**: a vision model cannot override a failed deterministic check; exhausting the repair budget records a failure and delivers nothing; layout capacity is settled once, when the spec is written.
- **Anti-cheating learned from RAP's CSS Safety Guard**: anything that hides a problem to pass a check fails the gate outright.

Approaches not taken: writing PPTX directly with python-pptx (overflow can't be measured locally), and letting a vision model be the main detector (Paper2Poster, P2P, Any2Poster).

### 21.2 Representation and artifacts

- The poster skeleton is fixed-canvas HTML/CSS, with a separate representation contract (`docs/poster-representation.md`, to be written at M11); `docs/representation.md` and `figo/canvas/svg.py` are not changed.
- The canvas is portrait A0 by default (33.1×46.8 in), optionally landscape 60×36 in.
- **The hard gate covers PDF/PNG only** (geometry measured by the browser). The PPTX is exported from the HTML's measured geometry and only checked for structural correspondence; after rendering with LibreOffice each block is compared, differences are recorded as warnings, and with LibreOffice missing the step is skipped and noted in the report.

### 21.3 A run

The same flow as method figures, and the same way of working with a person: the person settles the requirements up front, the middle is fully autonomous, and the person judges the result. A poster is its own kind of pack, in `packs/poster/<name>/`, separate from method figures' `packs/paper/`. Given a paper, the poster pack extracts into `input/` and `extracted/` itself; given an existing paper project, `extracted/` links to the project's extraction without re-extracting, and the project's Figo method figure can be chosen too; each step's result is recorded in the pack's `pack.json`, and after an interruption `/figo-poster <poster pack>` continues from the step it stopped at (decided 2026-12-11):

1. **Entry**: `/figo-poster <paper>`, where the paper can be a PDF, an arXiv ID, a LaTeX project, or an existing paper project under `packs/paper/` (reusing its extraction and method figure). A poster's figures are cropped from PDF pages, so input with no PDF (an idea) is refused outright. At pack creation the paper's figures are cropped to `figures/fig<N>.png` and any Figo method figure in the project (the chosen blueprint) is copied to `figures/figo-<id>.png`, with `figures/index.json` saying what each file is. Later, requirements can be settled in the pi chat first and handed in as a brief (following `figure-brief`, later).
2. **Clarification**: in the brief phase (`figo/poster/brief/`) the agent follows the `poster-brief` skill and calls `ask_user` one question at a time, asking only what the paper can't answer.
   - Always ask about the canvas (`q-canvas`): portrait A0 or landscape. For a size a conference fixes, take the closer orientation and record it as an assumption.
   - When the project has a Figo method figure, always ask which one fills the method cell (`q-method-figure`), see §21.4.
   - Ask as needed: the one message to get across at a glance; links the paper doesn't have (code repository, project page) and institutional logos.
   - Don't ask about layout, colors, or font sizes, nor anything the paper answers.
3. **Confirm and freeze the outline**: the agent writes what it will say to `notes/brief.md` and shows it to you with `confirm_brief` (shared with method figures through `figo/tools/brief_tools.py`), then writes `poster_spec.json` (orientation, each card's claim, the numbers that must appear, which figure goes where) and `header.json` (title, authors, affiliations, venue, links, logos, the method cell's figure and caption), and calls `submit_spec`. The program checks: the cards are exactly those of some layout; each card has at least one claim; every number appears verbatim in the paper's body text; figures exist, are each placed once, and the method figure is not repeated into a card; the must-ask questions were asked (unless you ended the questioning early); the outline was confirmed. On success both files are frozen by hash and the agent can no longer change them. How many words each section gets is not decided here; see step 5.
4. **Settle style**: the style phase (`figo/poster/style/`, an agent session, decided 2026-12-13) first works out which directions this orientation has: each layout with at least 2 posters in the library counts (portrait `hero_band`, `columns`, `rows`; landscape also `wide_center`). For each direction it retrieves 2–8 posters of the same layout (by paper title and claims, narrowing by topic when that helps), looks at the images and the pre-read analyses, and induces the style they share: palette (hex and roles), card decoration, header-bar look, text density, how figures are placed. Every item must name which posters have it, and fewer than half the set is refused. The result goes into `style.json` and the posters' images are copied to `style/<direction>/`; afterwards you pick one reference poster per direction with the image picker (or none), also recorded in `style.json`. The portrait library has only 27 posters, so a small set of 2–4 is allowed; when a direction has fewer than 2, other layouts of the same orientation may be mixed in, and the style says so. When the library is empty, no direction is usable, or you skip this step, it goes straight to the next one.
5. **Pick a template**: the style contract is first mapped onto existing parts: the palette to the nearest theme, the card decoration to the styles that draw it, the header-bar look to a header bar with or without a logo slot. The program picks 4 part combinations by orientation and cards (portrait `full` only for wide method figures; header bars without a logo slot when there are no logos; with a contract, only from matching parts, falling back to the full set with a note in the preview when nothing matches), renders the spec's claims in them as previews, and shows them side by side in pi for you to pick; you can also choose "Show another set" for a different combination. A template is not a preassembled whole page but a combination of four parts (decided 2026-12-11, `figo/poster/templates/`): layout (portrait `full`, `half`; landscape `full`, `half`, `3col`) × style × header bar × palette, landscape also having a code-scan area. Each round is seeded with its turn number, so it is reproducible; the previews and each card's measured capacity are recorded in `previews/<round>/`, and options note which direction's style they follow. After you choose, the program computes each card's word range from the area left after its title and figure, writes it into the spec, and freezes the spec (`by: harness`); cards where the preview can't hold the spec's content are marked in the options (§21.8). Drawing a poster blueprint with the image model and reconstructing it (the §10 approach) comes later, and will use the same style sets.
6. **Fill**: fully autonomous, with `ask_user` off; you step in only by interjecting or `/figo-stop`. The loop is §21.7. The filling prompt states the chosen direction, the style in one sentence, and the reference poster; the agent may open the reference image, but the template and the styles cannot be changed.
7. **Wrap-up**: print to PDF and show the final screenshot and conclusion in the conversation. If the budget runs out before it passes, the run stops, marked `needs_decision`, listing the findings that fell short; running `/figo-poster <poster pack>` again refills from the current cards. PPTX export and the report are not in this version (after M11); `decide` adoption isn't either. Per-card revision comments that refill only those cards come after v1 (the poster counterpart of method figures' M6).

Extras: logos and QR codes (Reel's `fit_logos`); no narration audio. A pack holds only what it will actually use (decided 2026-12-14): the fonts the template references (not the whole `figo/fonts/data/`), no page images (a poster reads body text and figures, not pages), each revision round keeping only cards, parameters, and measurements while poster images keep only the last round, and style posters shrunk to 1600 px on the long side; after a poster is delivered, the unchosen directions' style images are deleted, keeping only the chosen direction and its reference images.

- **Poster library** `<home>/library/poster/` (created 2026-12-13): 660 conference posters from ICLR and ICML 2026, taken from paperdata's (the conference-paper collection tool on the `experiments` branch) `ccf-a-2026-additional-700` (method figures already removed), stored as JPEGs 2400 px on the long side (1.9 GB original, about 490 MB shrunk). The poster library is not in git (decided 2026-12-14) and ships in the dataset `figo library export` writes. Each record holds the paper, abstract, source, and original size, plus labels read from the image: orientation (from the size), layout (`columns` equal-width columns, `wide_center` a wide center column holding the main figure, `hero_band` a full-width method-figure band, `rows` read row by row, `other`, see `figo/library/taxonomy.py`), main column count, and topic. Folders are split `<orientation>/<layout>/` for human browsing; `index.json` is the authoritative one. `figo library poster import|label|analyze|list` (`figo/library/posters.py`) imports, labels with `[[eval.judges]]` (4 posters per question composited into one image, recording layout, column count, and topic), and counts. Each poster is also pre-read once for how it is drawn, per the `read-poster` skill (`figo/poster/skills/`), with the whole Markdown stored in `analysis` (decided 2026-12-13): the abstract says what the paper is about, while a poster blueprint borrows someone else's design, so referencing reads the analysis and the original image, and the abstract only serves topic retrieval and excluding the paper itself. The poster style phase (step 4) retrieves by orientation and layout and induces style from the result; the paper being drawn never has its own poster returned.

### 21.4 Figures in a poster

Always the paper's own figures; generated images never go into a poster. Figure sources live in `figo/sources/` and are useful to method figures too (also closing §6's precise-crop to-do):

1. With LaTeX source, use the source's image files (the existing `figo/sources/figures.py`).
2. For a figure made of several files, or with PDF only: the vision model places a box on the page image, following Reel's approach of drawing a red box on the page and previewing the crop to check it; the crop's provenance goes into the report.
3. Reel's `figure_semantics` classifier that assigns roles to figures is not rebuilt: when writing the spec the agent gives each figure a section and a role, and once the spec is frozen the assignment is fixed too, so the rule appears in one place only.
4. The method cell's figure is settled in the brief phase: when the project has a Figo method figure (the chosen blueprint), you must be asked whether to use the paper's original or that one; when it doesn't, the agent picks from the paper's figures, using the one that best explains the method when the paper has no method figure, and saying so in the question or an assumption. The chosen figure goes into `header.json`'s `method_figure` and cannot be placed in any other card.

### 21.5 Hard gate

Thresholds are written only in one constants module in `figo/poster/`; documents refer to it rather than copying numbers (Reel's docs and code disagreed, see §4).

| Hard gate (fail and nothing is delivered) | Warnings only |
|---|---|
| Outside the canvas; cards overlapping | the rest of polish's items |
| Any card not FULL: judged by whitespace at the card's bottom (from 2026-11-25, no longer Reel's fill ratio; short cards' padding means the fill ratio never reaches 0.90). Whitespace of at most one line of text or 6% of the content area is FULL, ink reaching into the bottom padding is SPILLAGE, past the border is OVERFLOW, values in `limits.py` | the PPTX vs HTML render comparison |
| Any text below the minimum size (24 pt on A0, `limits.MIN_TEXT_PX`) | sentences the faithfulness review still hasn't changed in its last round (§21.7) |
| A figure less than 90% in at least one direction within its card | |
| Ink clipped by an element with overflow set (judged by ink, not by scroll size) | |
| Whitespace between two blocks of ink inside a card over 1.2 line heights (added 2026-11-25: in a real Sonnet run, paragraph gaps pushed to the limit moved the whitespace under the heading, where the bottom-whitespace check couldn't see it; the template's own widest spacing is about 1.05 lines, values in `limits.INNER_VOID_LINES`) | |
| Every claim in the spec and every required figure appears on the poster (matched by `data-spec-id`) | |
| LaTeX leftovers, placeholder text, referenced image files missing | |
| The PDF is 1 page, with the declared size | |
| CSS safety rules: hiding problems with `display:none`, `overflow:hidden`, `white-space:nowrap`, ellipsis, or a font size smaller than the template's own | |

### 21.6 Evaluation

Poster evaluation (request-level pass rate, i.e. a gate pass rate that counts failed requests in the denominator; the regression on the 100 PaperQuiz and Paper2Poster pairs comes later) is not on main; it is on the `experiments` branch.

### 21.7 The fill loop (decided 2026-11-25, prototype under test)

Using the method figures' loop skeleton (auto-capture after a change, restorable versions, the gate not letting the run stop, a cap on rounds), Reel's rules written into prompts move to program enforcement wherever possible:

- **What the agent writes**: only each card's content fragment `cards/<id>.html`, with only body-text tags and classes already present in the template CSS, and no inline styles. The template is frozen and the harness assembles the poster, so "hide the problem in CSS" is closed off at the root. The card count and positions are fixed by the template and which section a figure goes to is fixed by the spec, and the agent can change neither; if a card simply can't be filled or can't fit, say so and record a failure with a suggestion to change templates.
- **Continuous levers**: `set_lever(target, lever, value)`, with ranges in `figo/poster/limits.py` and out-of-range values refused outright. Two per card: the height of that card's figure (`figure_scale`) and the paragraph gap (`gap`); one for the whole poster: the font-size multiplier (`font_scale`, with target `poster`, and body text no smaller than the minimum size). Font size used to be per card and became one for the whole poster on 2026-11-25: in real run 046 the agent pushed all four cards' font size to the 1.1 ceiling to fill them, and adjacent cards ended up with body text of different sizes. No `min-height` is given.
- **The program closes small shortfalls itself**: when the distance to FULL is small (ceiling in `limits.py`), the program increases the paragraph gap to close it and says so in the feedback; larger shortfalls are left to the agent to fill with content.
- **Feedback after every change**:
  - all findings, hard-gate ones first;
  - each card that falls short: its band, fill ratio, pixels short, which element the whitespace sits under, and roughly how tall one line of text is;
  - the current text of that card's fragment;
  - a zoomed screenshot of the problem card.
  - a full-page screenshot (2576 px on the long side; both the Opus and Sonnet 5 generations can read body text) only in the first round, when the agent calls `render`, and when the gate passes; the `zoom` tool shows any card or region at native resolution.
- **Anti-oscillation**: each card's fill-ratio history is recorded; crossing back and forth over the FULL band, or two consecutive moves that don't get closer to the target, is named in the feedback — a reminder only, never a block.
- **Faithfulness review** (added 2026-11-25, `figo/poster/fill/review.py`): when the template is chosen, the paper's body text `paper.md` is copied into the pack (read-only), and the prompt requires every sentence on a card to come from it, with any added content also taken only from there. When the gate passes and the agent wants to stop, the planner's consult (a fresh pi session with no tools, the same `critique()` mechanism as reconstruction's residual rounds) is sent `paper.md` and the plain text of all cards, and lists any statement the paper doesn't support; if there is one, it goes back to the agent to fix, and the gate must pass again afterwards. The same state is reviewed once, at most 2 rounds, with results in `faithfulness.json` and included in the session result. If the review fails or there is no consult, it is skipped. Origin: 046 wrote "less memory traffic", which the paper doesn't say, to make up word count.
- **Skills**: `poster-fill` (whether to add content or pull a lever when short of pixels, and how to spot a deadlock) and `poster-writing` (how to write poster text), kept separate; rules the program already enforces are not written into skills.

### 21.8 Conclusions from three real runs (2026-11-25)

Sonnet 5.5 ran Paper2Poster's 057, 035, and 046 in pi (specs and initial fragments hand-written from the papers, with Reel's portrait A0 template). After the template was fixed, all three passed: 057 in 17 rounds and $0.79; 035 in 19 rounds and $0.93; 046 in 12 rounds and $0.65. What was settled along the way:

- **Capacity has to line up when the template is picked**: 035 and 046 both got stuck on Headline Numbers the first time. The bottom row's three cards share one height, and the two beside it had more text and pushed the row taller, while the spec gave Headline only 15–60 words: adding words exceeds the spec, and pulling the gap gets caught by "whitespace in the middle of the card". Making the number blocks inside the card stretch to the card height was tried; the gate passed, but most of each block was empty background — filling the space another way — so it was withdrawn. Decision: the frozen spec is "what to say" (claims, numbers, figures); each card's word range is set from that card's area once the template is chosen. Templates must mark each card's capacity, and step 5's preview also checks whether the spec's content fits (M11).
- **Three fixes to Reel's template** (moved into `figo/poster/templates/` with the parts consolidation on 2026-12-11, with the change list in its README; the KaTeX CDN reference was removed at the same time; body text used to be the system Arial (on Linux falling back to whatever font the system substitutes, so glyphs changed between machines), changed 2026-11-25 to TeX Gyre Termes carried with the run directory (the TrueType in `figo/fonts/data/`, the same serif as method figures), narrower than Arial for the same content so each card needs more text to fill; fonts are copied into the pack by `figo/poster/pack.py` when the template is chosen): `@page` changed to px; the Headline small block's fixed height and `overflow: hidden` removed, so text is no longer clipped; `fit()`'s 90% width floor for a card's figure used to be computed before subtracting the caption, so wide figures with captions got only 75–79%, and now the caption is subtracted first with a 91% floor.
- **Tinted blocks count as ink** (except a card's own background): content extends as far as the tint or gradient is laid down.
- **Handled, pending confirmation in a real run**: the agent prefers pulling levers first (046 pushed all four cards' font size to the 1.1 ceiling) → font size became a single poster-wide lever; writing words the paper doesn't have to pad the word count ("less memory traffic") → the run directory carries the paper's body text, and a faithfulness review follows the gate (§21.7).
