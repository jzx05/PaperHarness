# Design decisions

This document records what Figo is designed to do and why. Components and data
flow are in [architecture.md](architecture.md); the representation contract is
in [representation.md](representation.md). Each section states the decision,
then the reason or the measurement behind it.

## 1. Positioning

**Figo turns a paper (PDF, arXiv ID, or LaTeX project) or a clearly stated idea, optionally with a rough framework sketch, into an editable method figure.** The image model first draws several whole-figure candidates; you pick one (you can write comments and have it redrawn) as the **blueprint**. A coding agent then reconstructs the blueprint component by component as SVG, following its layout as closely as it can, with the environment checking for crossed lines and other problems, and the figure is exported to PDF, PNG, and draw.io.

- **Blueprint first.** Good looks come from the image model; editability and correctness come from SVG and the gate. The work centers on two things: getting the image model to draw better-looking figures, and getting the SVG to reproduce the blueprint as losslessly, attractively, and automatically as possible. The goal is close agreement, not pixel-exact sameness.
- **Tools first.** The goal is to produce figures reliably on real papers. Research claims are out of scope.
- **Goal-oriented.** Organized along Harness VLA's lines: the agent plans, a fixed set of mature tools executes, and the environment decides success or failure, not what the agent says about itself.
- **Open source, Linux and macOS first.** Apache-2.0. It depends only on pip-installable libraries and Playwright's bundled Chromium; system software goes in the `Dockerfile` (§15).
- **The product is all English.** The interface, intent questions, reports, prompts to the models, and text inside figures are English.
- **Three tasks.** `/figo-paper` draws a method figure up to the chosen blueprint; `/figo-edit` revises an existing image and reconstructs an image as editable SVG ([edit.md](edit.md)), and is how a chosen blueprint becomes SVG; `/figo-poster` makes a poster of a paper (§18).

What Figo does not do, and why:

- **A generated image is never the deliverable.** It is a bitmap, may misspell text, and cannot be edited; it is the blueprint, and the deliverable is the reconstructed, gated SVG.
- **No fallback to pure code drawing.** The layout comes from the blueprint; if no candidate can be drawn, the run stops with an error.
- **No geometry estimated without a browser.** Two sources of geometry would make check results differ from one run to the next.
- **No automatic memory.** Standing preferences are a hand-maintained favorites library (§9); the agent keeps nothing between runs.
- **No mid-run course correction of the spec.** It conflicts with the autonomous run and the frozen spec (§7); changes go through `/figo-revise` or `/figo-edit` rounds (§13).
- **No Chinese UI or Chinese figure labels.** Text in figures is English.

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

Following [Harness VLA](https://arxiv.org/abs/2607.08448) (the paper) and [RPent](https://github.com/RLinf/RPent) (the implementation).

| Harness VLA | Figo |
|---|---|
| A ready-made coding agent as the planner | pi, the only backend (§14) |
| Parsing primitives: few and fixed, and the agent cannot extend them | Render, measure, check, version diff, semantic edit, export. All wrap mature tools: Chromium/Playwright, PyMuPDF, pylatexenc, OpenCV |
| Model primitives: a frozen VLA, retryable | Frozen image models (gpt-image, Gemini): whole-figure candidates as the blueprint, plus local assets code cannot draw well (§10) |
| Observation: RGB-D | Rendered images, ID overlays, the object scene, check reports |
| Success is the simulator's `terminated` | Success is the hard gate (§8); the agent calling `finish` is only a claim |
| Task memory and global memory | Not done; the favorites library is maintained by hand (§9) |

RPent's planner adapter layer is followed directly.

## 4. What we borrow from ResearchStudio-Reel

[Reel](https://arxiv.org/abs/2607.04438) turns papers into posters, videos, and blog posts; it does not generate method figures itself. Figo borrows these mechanisms:

| Reel's mechanism | In Figo |
|---|---|
| The asset pack is extracted once, frozen, and shared everywhere | A project extracts the paper once; its figure packs and poster packs link to the same extraction (§16) |
| Measure first, then report exact deltas | Check results state how far off things are, e.g. "the arrow end is 40 units away from the node", "text overflows the box by 12 px" |
| Return only the source fragments at fault | The agent does not need to read and write the whole SVG |
| Layout × style × theme combinations | Poster templates are combinations of layout, style, title bar, and palette (§18); method-figure styles are image-prompt fragments (§9) |
| A fresh-context sub-agent reviews independently | Reconstruction's residual rounds, `/figo-edit`'s revise check, and the poster's faithfulness review each ask a fresh session |
| Anti-oscillation rules | The poster's fill loop names back-and-forth moves in its feedback (§18.7) |
| A delivery gate | A hard gate, enforced by the program (§8) |

Reel has shortcomings that Figo exists to close:

- **The final check is too weak.** It only checks that 4 files exist and exceed a certain size (`paper2poster/scripts/utils/deliverables.py:45`). "Filled enough" is only stated in the instructions, and the threshold for "full" disagrees between the docs and the code. Figo's thresholds live in one module (§18.5).
- **No local LaTeX.** Figures passed in with `--images` get empty captions, so the figure-selection script never uses them.
- **System software dependencies.** It depends on poppler and fontconfig, and its converter installs fonts into the user's home directory and edits fontconfig. Figo replaces poppler with PyMuPDF and ships its fonts with the repository.

Reel's code is not kept in the repository and the product never calls its scripts; the poster task ports parts of it with attribution in `NOTICE`. Upstream is <https://github.com/microsoft/ResearchStudio> (MIT).

## 5. A run

```text
input ───────── paper PDF, arXiv ID, LaTeX project, or idea text · optional: rough sketch, aspect ratio, a
  │             one-line style note
  ▼
project ─────── extracted once and frozen: text by section, page images (a masked run covers a region of the
  │             paper, e.g. its own method figure)
  ▼
clarify ─────── the agent asks about what only you know; the answers and the input become a summary
  │             (notes/brief.md) that you confirm
  ▼
spec ────────── components · relations · groups · reading direction · aspect ratio · image prompts (one per
  │             layout direction), each item with its source; frozen on write
  ▼
style ───────── per direction, a set of exemplar figures and the style they share; you pick one reference
  │             figure per direction or none
  ▼
candidates ──── one from each enabled image model × layout direction; the full prompt as sent is saved per
  │             image as .txt. OCR prescreen against the spec's labels: annotation only
  ▼
choice ──────── you pick one in pi; you can also write comments and have it redrawn from the image until you
                approve → blueprint                                         ← /figo-paper ends here
  │
  ▼
reconstruction ─ /figo-edit: the agent parses the blueprint into a scene graph (layout.json: nodes, edges,
  │              groups, illustrations), verifies it, and freezes it; code measures colors, stroke widths,
  │              and font sizes from pixels and compiles a first figure.svg; the agent then refines it
  ▼
hard gate ────── fails → back to the agent, at most five times; still failing → stop, marked
  │              "awaiting your decision"
  ▼
export ───────── SVG · PDF · PNG · draw.io · report; after the gate passes or you adopt it, copied to the
                 path you name in the paper project
```

**Three enforced rules.** They correspond to Harness VLA's "the environment captures state automatically once an action finishes" and "the environment decides success". pi implements them with event hooks (see [agents.md](agents.md), [pi.md](pi.md)):

1. **Auto-capture after a change** (`tool_result`): every time the agent changes `figure.svg`, figo renders, checks, and records a revision, then feeds back the failing checks and a "blueprint | render" side-by-side image.
2. **A failed gate sends back** (`agent_before_settle`): when the agent wants to stop, the hard gate is computed. If it fails, the agent may not stop; the failing items go back to it, up to five times. After the fifth, the run stops, marked "awaiting your decision", and you decide whether to adopt it.
3. **The frozen files and the revision log are read-only** (`tool_call`): writes to the frozen `figure_spec`, the frozen `layout.json`, `blueprint/`, `.figo/`, and the input and extraction results are blocked.

**No caps.** There is no limit on spend, duration, turns, or tool calls; a run stops only when the agent ends it.

## 6. Input and the brief

Every input is first turned into the same brief, and the rest of the flow knows only that brief:

| Input | Handling |
|---|---|
| Paper PDF | PyMuPDF extracts text by section and renders each page as a page image. The agent sees both text and images, including figures already in the paper |
| Idea text | A Markdown description, used directly as the method description |
| Rough framework sketch (optional) | A standalone image (`--sketch`), or a figure from the paper PDF (`--sketch-figure`, which needs a PDF; the agent crops it with `use_paper_figure` and names which one in the spec) |
| LaTeX project | A folder, `.zip`, `.tar.gz`, or `.tex`. pylatexenc parses sections, abstract, title, and figure environments (captions, labels, image files); `\input` and the author's own macros are expanded by our own code; math is kept as LaTeX; each figure is rendered to `extracted/figures/figNN.png`; authors and affiliations are extracted the way two common templates write them, and placeholder authors are dropped. Details in [architecture.md](architecture.md) ("Reading a LaTeX project and arXiv") |
| arXiv ID or URL | Metadata from `export.arxiv.org`, the PDF, and the LaTeX source, which is then handled as a LaTeX project; without source, the PDF's text is used. Details in [architecture.md](architecture.md). Downloads are cached by versioned ID under `cache/arxiv/` and spaced three seconds apart, as arXiv asks. The source package is untrusted: unpacking refuses paths outside its directory and links, and caps file count and size |

- **What the brief holds**: method description, what the figure should convey (caption or intent), size and aspect ratio, style note. This matches PaperBanana-Bench's input format (method section, caption, aspect ratio), and advanced users can write the brief themselves.
- **The sketch is a first-class input**: when you draw your own figures you always have a rough sketch on hand and never start from nothing.
  - The sketch decides which parts are drawn and roughly how they are arranged; the paper text fills in names and details.
  - Where the two disagree, the sketch wins, and the disagreements are listed item by item in the report for you to judge.
  - The image model takes the sketch as an input image when generating candidates; where the sketch and the chosen blueprint's layout conflict, the blueprint wins.
  - With no sketch, the figure is drawn from the paper text alone.
- **Pictures embedded in the figure have a known source.** The gate accepts crops of the blueprint, the paper's own figure files, and generated assets with a provenance record (§8, §10).
- **EPS originals** are not rendered: they need Ghostscript, which Figo does not depend on. The report names them, and the paper's PDF page holds the figure.
- **Masked run** (`figo new --mask PAGE:L,T,R,B`): deletes the given region of a page (for example the paper's own method figure, when you are redrawing it from scratch) from the PDF, text and images and lines together, and keeps only the redacted copy. The rest of the paper stays visible. It needs a PDF: a LaTeX project or an idea is refused, and an arXiv paper is masked through its PDF; then the source's image files are kept out of the pack and only the captions stay.

## 7. The figure spec (figure_spec)

Before drawing anything, the agent writes a structured figure spec from the brief (and the sketch):

- **Components**: ID, label, kind;
- **Relations**: source, target, label;
- **Groups** (names only) and the **reading direction**;
- **Aspect ratio**: copied when the brief gives one; otherwise proposed by the agent from the content;
- **Source**: every item names the paper section, the idea sentence, or the sketch it comes from;
- **Sketch/paper differences**: listed item by item and carried into the report.

The agent writes the image-model prompts at the same time: one per layout direction, the directions kept well apart, chosen from four common layouts (§10), with the number of directions set by `[image] directions`. The spec is frozen once written, its hash recorded, and read-only for the rest of the run.

- **Why freeze**: if the agent could change the spec, it could delete hard-to-draw components to get past the gate. Freezing also closes the hole where an empty template passes the check.
- **The spec freezes content only; the blueprint fixes structure.** The spec is written before image generation and cannot know how the blueprint will come out. In a real run the spec put three components in one group while the blueprint drew them in two places, and the blueprint drew a stage-overview box and a magnified inset with no counterpart in the spec. Satisfying both the frozen spec and the blueprint forced the agent to move components onto the wrong objects or delete modules the blueprint drew, and the reconstruction lost fidelity. So there are two freezes: the spec freezes content (components, labels, formulas, relations, group names); once the blueprint is chosen, `layout.json` freezes structure (which group a component belongs to is computed from box containment; `zooms` records which module a magnified inset magnifies; `extras` are boxes the blueprint drew that the spec does not have). The gate's membership check follows the frozen layout; a part inside a magnified inset and the module it magnifies are equivalent as relation endpoints (`vector/structure.py`).

**Clarification before the spec.** The agent asks about the needs only you know: what the figure should emphasize, whether the structure should change from the paper's own figure, the aspect ratio, and who it is for. The rules are grilling's, one at a time: 2–4 options plus a recommended answer per question, one answer then the next question, until every item in the spec traces back to the paper or to your answer. Facts the paper can answer are not asked, nor is anything the agent can decide itself (shape, colors, spacing); what you leave open goes into the summary's Assumptions.

- **Summarize, then confirm.** Once the questions are done, the agent merges the input and all the answers into `notes/brief.md`, listing item by item the requirements the figure must follow (information, content, layout and aspect ratio, appearance, scientific constraints, exclusions, assumptions), each with its source; answers override the input, and say so. It shows the result with `confirm_brief` in pi: Enter confirms, typing corrects, and a correction is shown again after the fix. The spec and image prompts are written from the confirmed summary, not literally from the original text. `submit_spec` requires the summary to have been confirmed and left unchanged since, and assumptions in it need your separate acceptance. With `--no-ask` the summary is confirmed automatically and the report notes it was not confirmed.
- Questions are first written to `notes/questions.json`, then asked one at a time through `ask_user` as pi dialogs; each answer is written atomically to `input/brief.json`, and `resume` continues the questioning after an interruption.
- **An unstated aspect ratio is always asked**: when the command line gives no `--aspect` and `[image] aspect` is empty, the aspect ratio is asked even if the input says something like "about 3:1", which then only becomes a recommended option. `submit_spec` refuses otherwise.
- **The aspect ratio is a tier the image model can draw**: `[image] aspects` lists the allowed ratios, and with Gemini configured it defaults to all of its tiers (1:1, 2:3, 3:2, 3:4, 4:3, 4:5, 5:4, 9:16, 16:9, 21:9). The options offered are the most suitable few from that list; a ratio not on the list (within 1% counts as on it) in `--aspect` or the spec is refused. In a real run the spec set 3:1 while Gemini draws at most 21:9, the blueprint's horizontal and vertical scales differed by 27%, and every character and shape in the compiled first version was distorted. The exception is when you type `done` to end the questioning; a run that cannot ask lets the agent decide.
- An answer that binds a field (the aspect ratio) is a hard constraint: `submit_spec` refuses an inconsistent spec. Changing an answer goes through `resume`, which re-freezes and invalidates the old candidates and blueprint.
- `--no-ask` takes the default answers, and the report notes that you did not take part.
- **User-supplied spec** (`--spec`): the agent no longer generates one.
- **Stop points**: `--stop-after-spec`, `--stop-after-style`, and `--stop-after-candidates` stop the run after that step; `resume` continues, validating your edited spec before freezing it. They default to off, for fully autonomous runs.

**Fields** (`figo/figure/spec.py`; a misspelled or extra key is an error and is not silently ignored):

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
| `image_prompts[]` | English prompts for the image model, one per layout direction; the count must equal the configured number of directions. The harness adds the fixed rules when it sends them (§10) |

## 8. Hard gate

Success is decided by the final artifact. SVG is drawn only by reconstruction, and its standard is the original image (the blueprint), not the spec. "Done" is decided by these kinds of checks (the fidelity checks are described in [edit.md](edit.md)):

| Kind | What is checked |
|---|---|
| Fidelity | every line of text in the original is written as SVG text near its original position (`text_recall`), every node and group is in its original position (`original_position`), every region the original drew is present (`original_regions`), crops contain no arrow ends or text (`crop_structure`); the frozen `layout.json` and the target text were not changed during the run |
| Layout | nodes don't overlap, text stays inside its box, text doesn't cover other text, arrow ends land on boxes with the right direction, grouped nodes stay inside their group, content stays on the canvas; edges don't pass through nodes other than their two ends, through text, or through pictures that are not one of their two ends; edge labels don't cover other lines or boxes |
| Assets | every referenced file exists; every embedded picture has a known source (a blueprint crop, a figure of the paper, or a record in `assets/provenance.json`); generated pictures contain no text (OCR with RapidOCR, refused when the picture is generated) — all text is written by the SVG |
| Export | the PDF is exactly one page, its size equals the canvas, it is vector rather than one big bitmap, and fonts are embedded |

- **All geometry comes from the browser's measurements.** A browser is required; without one the run errors out.
- **Warnings that stay out of the gate**: text sitting on an unrelated picture; a picture drawn after the arrows or text it covers (layer order, see representation.md); edge-edge crossings (some cannot be avoided, and the blueprint itself may have them); the same edge entering and leaving the same group repeatedly; and the **region comparison** (`canvas/regions.py`): the render and the blueprint are each shrunk to a grid 48 cells wide, and each cell is asked whether anything is drawn there (edge density) and what its color is, with one cell of tolerance; cells where one side drew and the other has nothing nearby, or where colors differ sharply, are merged into regions, and the largest 3 are listed. It catches what the layout did not name: a scatter plot drawn as an empty box, a deleted module, duplicated nodes. "Does it look alike" is left to warnings and to you; the gate only handles "is it right".
- **No fill requirement.** The layout follows the blueprint, and blank space in the blueprint is reproduced as blank space; `original_position` pins every object in place.
- **No minimum font size.** Font size is reproduced from the blueprint: compilation uses the size measured from pixels, and the image prompts do not require a size. In a real run 69 of the blueprint's 71 text lines printed below 6 pt; scaling them up to a minimum made them not fit their boxes, and the reconstruction drifted from the blueprint.
- **A failed gate sends back, up to five times.** Still failing after the fifth, the run stops, delivers the latest version, and marks it "awaiting your decision". The report has three columns: what the agent said, what the gate decided, what you decided.
- **Revisions** to a delivered figure go through `/figo-edit` rounds ([edit.md](edit.md)); the same gate judges them.

## 9. Style

The figure's look is decided by the image model (§10), so style acts on **image generation**; the SVG reproduces the blueprint, with colors, stroke widths, and corner radii measured from pixels.

Style source precedence: **this run's reference images > images favorited in the favorites library > the chosen built-in style > the default look of the image system prompt**. The hand-written `preferences/preferences.md` and a `--style` one-liner always apply on top. At most 3 reference images go to the image model per run. The default look comes with every request that has no picture to take the look from (no picked figure, no `--ref`, no favorite), not only when there is no style input at all. The repository ships no `preferences.md`, so a fresh checkout draws in the default look; `preferences/palettes/use.py <card>` writes one for someone who wants a palette.

- **This run's reference images** (`figo/figure/style.py`): `--ref <file>`, repeatable; PNG, JPG, or `paper.pdf#3` for page 3 of a PDF. Stored in the pack's `references/`.
  - Passed to the image model as input images, with the prompt saying to learn only the layout and style, not the content or the text.
  - The spec session's agent looks at them first and writes a style analysis to `notes/style.md` (layout direction, palette, boxes and arrows, typography, icon density), distilled into the image prompt.
  - The figure's content always comes from the frozen spec.
- **Exemplar library** `<home>/library/paper/` (`figo/library/`; retrieval's goals and the approaches tried are in [retrieval.md](retrieval.md)): well-drawn method figures from other papers, with captions, method passages, topic and layout labels.
  - **Human review**: every image is reviewed by hand and marked `review: keep` before it can be used. The standard is "clear, clean, rich, good colors": keep it only if you would want your own figure drawn like that. New images are marked directly in `library/paper/index.json`.
  - **Each image is analyzed once ahead of time**: `library analyze` uses the configured judge (`[[judges]]`) to analyze every kept image along the six items of the `read-exemplar` skill's "Read" section (composition, visual vocabulary, palette, hierarchy, text, arrows), stored in the record's `analysis` field; the rules are written in one place, the skill. Retrieval also matches the analysis text, so a query can describe the drawing you want; `view_exemplar` hands the agent the analysis together with the original, so it starts from a ready-made analysis and only writes what is specific to this paper.
  - **One set per direction, with a shared style induced from it.** With a single exemplar, that image's quirks come along too, swapping the exemplar changes the candidates with it, and the output often came out sparse. This borrows FigureForge's two-stage induction, but induces style only, never structure.
    - **Style session**: after the spec is frozen and before image generation, a separate `style` session runs (`figo/figure/style_tools.py`, following the `induce-style` skill; `read-exemplar` when one image's analysis is not enough). The agent retrieves 4 to 8 images of the same `structure` for each direction (the skill asks for 5), looks at them and their analyses side by side with `compare_exemplars`, then writes a **style contract** with `induce_style`: palette (hex values and roles), richness, finish, lines and text. The session ends only once each direction has a set; the requirement exists because a run that skipped this step sent every candidate out with no reference. The contract does not repeat what each component is drawn as, which the direction prompt already says. When the library has no reviewed images, the session is skipped.
    - **Commonality only**: every item in the contract lists which images in the set have that characteristic, and anything under half is refused; a set cannot mix different structures. Richness says only what to draw inside each existing component and how full to make it, never module counts, panel counts, or coordinates: structure is decided by the spec alone. FigureForge's design contract makes the model follow panel coordinates and per-panel module counts, which here would push the image model to pad module counts.
    - **Image request**: carries the contract text and the 1 reference image you chose (§10), and never the exemplars' captions or method text: when three images were sent with their captions to every direction, the image model copied an extra module from an exemplar. Where your own style (favorites or `--ref`, `preferences.md`, `--style`) conflicts with the contract, yours wins. The whole set, the contract, and the chosen image are copied into the pack's `exemplars/`.
    - **Comparison**: on 3 packs, 2 directions each, three arms were compared with 1 image from the first image model each (18 generations): a single exemplar, induction plus 2 representative images, and induction with no images. In 6 blind picks the two induction arms won 5 (3.5 for the 2-image arm, 1.5 for the no-image arm, 1 for the single exemplar; a tie counts half for each). The rule set beforehand also required both induction arms to find at least as many spec labels in the OCR prescreen as the single exemplar: the no-image arm found 1 label fewer (75 against 76) and failed; the 2-image arm passed all three measures. The results are kept outside this repository. The current approach, where you choose the reference image, has not been compared again.

## 10. Image generation and blueprint reconstruction

Image generation draws the **layout blueprint**; the SVG reproduces it.

**Image models**

- Both vendors are supported, each configured in `config.toml`'s `[[image.models]]` (§16), and which to use is yours to decide:
  - **OpenAI-compatible gpt-image** (`api = "openai"`): generation goes to `<base_url>/images/generations` and image-to-image to `<base_url>/images/edits`. Sizes can be arbitrary, but both sides must be multiples of 16, the longest edge at most 3840, the long-to-short ratio at most 3 : 1, and the total pixel count between 655,360 and 8,294,400. The harness computes legal sizes from the spec's aspect ratio and the configured resolution tier: 1K, 2K, and 4K correspond to roughly 1.05M, 4.19M, and 8.2M pixels (at 3 : 1, 1776×592, 3552×1184, and 3840×1280).
  - **Gemini** (`api = "gemini"`, the Nano Banana series): goes to `<base_url>/models/<model>:generateContent` and can only use fixed ratio tiers (the list in §7); the resolution tier is the configured `size`. Reference images go in the same request.
- **gpt-image draws on a blank canvas.** With no sketch, gpt-image's candidates go through the "edits" endpoint with a white canvas at the target size attached and the prompt opening "draw the whole figure on this blank canvas". The relay in use has a model judging intent in front of its image endpoints, and prompts like "draw a photo on a desk in the figure" were taken as "edit a photo that wasn't provided" and refused, in long and short prompts and in English and Chinese alike; attaching the white canvas passed on the first try, and it also pins the output size. Gemini uses generation as usual.
- **Candidate count** = number of enabled models × number of layout directions (`[image] directions`), at most 6, because the choice is shown as one question.
- **Switching models**: `[[image.models]]` may hold several tables; one with `enabled = false` keeps its config and key but draws nothing, and the fallback endpoints inherit from the first enabled table. In pi, `/figo-Imager show` shows each model (a key only as present or not) and whether the config is usable, and `/figo-Imager use <model>` chooses which models draw (on the command line, `figo image show|use`). `use` only changes each table's `enabled`, keeps the file's comments, and does not write a config that fails its check. New models and keys are written into `config.toml` by hand. The template (`figo/config.example.toml`) sets up Nano Banana Pro (`gemini-3-pro-image`) as the default and Nano Banana 3 (`gemini-nano-banana-3`) disabled.
- **Fallback endpoints**: each candidate first tries its own model twice, then the endpoints in `[[image.fallbacks]]` in order, each twice; the record's `fallback` says which endpoint drew it. Fallbacks do not add candidates. A relay's 429 (quota exhausted) and timeouts last for minutes, so retrying the same endpoint immediately is useless, while switching relays often works.
- **Resolution and quality** are configured per model: `size` is 1K / 2K / 4K (default 2K) and `quality` is low / medium / high (gpt-image-2.5 and later also take xhigh / max; whether a relay supports them is whatever testing shows). Candidates are generated at the configured resolution so illustrations cropped out of them stay sharp.
- **Generation failure**: after the retries, a failure stops the run; with no image model configured, startup errors immediately.

**Prompts**

An image request has layers, each stating its rules once (a rule stated in several layers contradicted itself: the system prompt wanted gradients and shadows while the contract wanted flat, and the system prompt wanted "no empty space" while preferences wanted white space):

1. **The system prompt** (`figo/figure/guides/image_system.md`, sent with every request; Gemini receives it through `systemInstruction`, gpt-image's endpoint has no such field so it is prepended to the user prompt). It holds the rules for content and structure and never changes with the style: CONTENT / TEXT / COMPOSITION / SIZE AND DENSITY / LOOK / ARROWS.
   - *Draw, don't box*: content is distilled, but every module is drawn, and drawn as what it is. Inputs and outputs are realistic thumbnails (scenes, robots, document pages, point clouds), data looks like data, a module shows what it is doing, data visibly changes along the flow, and one small picture explains the key mechanism. Modules, steps, arrows, labels, formulas, and numbers may not be added or invented to add richness. Principles only, with no code check, because what a picture shows cannot be verified reliably.
   - *Size*: modules are the largest; inputs, outputs, and data pictures are about half a connected module's height or less and are not boxed separately; empty space gets internal detail rather than bigger shapes. When asking about the aspect ratio, recommend by density: about 6 parts per row or column or fewer recommends 21:9.
   - *Text*: short names only, spelled as in the brief, only a few key formulas; no arrow captions the brief does not name. Typography is left to the image model (the SVG always sets text in TeX Gyre Termes, `docs/fonts.md`).
   - *Structure*: clean boxes and arrows so the SVG can reproduce them. Panels are split by stage, each with a short title, lettered (a)(b)(c) only when you ask for letters; key modules may get a magnified inset. Arrows may be any direction (§10 Reconstruction).
   - *Look exclusions*: no drop shadows, glow, gloss, or 3D blocks. SVG filters would be rasterized by Chromium when printing to PDF, so a shadow can only be simulated with an offset dark shape, and the export check would catch a filter. `EXCLUDED_LOOKS` in `figo/figure/style.py` lists these looks; it matches look words only, so content words like "3D point cloud" do not count. `induce_style` refuses contract entries that ask for them, and `submit_spec` sends back direction prompts that do.
2. **The default look** (`guides/image_look.md`, in words, no picture): a soft look of pastel washes, rounded modules, hatched region frames, and hand-lettered labels. It is added to the system prompt unless the request carries a picture to take the look from: a figure picked from the library, your `--ref`, a favorite, or the parent of an edit. It opens by saying where it gives way: your `preferences.md`, `--style` note, and `--style-preset` outrank it, and a set's shared style only adds what it leaves open (the contract's Palette section is not sent, though the pack keeps it).
3. **The style layer**: `preferences.md` (a palette and how to use it), the `--style` note and preset, and the set's contract. One palette per request: when `preferences.md` has hex values, the contract's Palette is not sent. Conflicts are settled by one sentence (`PRECEDENCE` in `figo/figure/exemplars.py`): your reference images, then your preferences and style note, then the shared contract, then the default look; no look changes which modules, arrows, and labels the figure has.
4. **A picked reference sets the look.** With a figure picked for a direction, the request leaves out `preferences.md` and the set's shared style, says "draw in the look of the attached figure", and carries the look sections of that figure's own library analysis (Palette, Text, Arrows, Depth and finish, from `exemplars/analysis.md`; never Composition or Visual vocabulary, which describe its parts). Order: the `--style` note, then your own `--ref`, then the picked figure. The layout still comes from the brief, never from the reference. Reference images are shrunk to 1600 px on the long side before sending.
5. **The direction prompt** (the spec's `image_prompts`, written by the spec session following the `image-prompt` skill, combining your input and answers) writes only content, layout, how each component is drawn, relative sizes, positions, and connections, and no look unless you ask for it. A full method figure takes 700 to 800 words (the skill); `submit_spec` sends back a prompt under 40 words per component (600 at most), because a 450-word prompt for 15 components drew large, empty cards. It is distilled, not copied: when the input is itself a long prompt, keep its intent, structure, and hard constraints; copied prompts made the image model draw the figure over-full, with formulas piled up. `submit_spec` also sends back `labelled '…'` text that is not a spec label.

The four layout directions: a main flow with magnified insets of key modules (the "anatomy" layout), side-by-side stage panels, stacked horizontal bands (e.g. training above, inference below), and the method's own shape (a closed loop, a branch that forks and merges, hub and spokes). With `directions = 4` all four are drawn; with fewer, the agent writes the most suitable first. The four come from counting PaperBanana's 298 reference figures, 82% together; the exemplar library's composition labels use the same names, so each direction retrieves exemplars by its own layout.

- **You choose 1 reference image from each set, or none.** After the style session and before the blueprints, one question per direction shows that set's 5 images with 5 numbered options plus "none"; the recommendation is the image cited most in the contract's entries (`evidence` already records it), and with no asker the recommendation is taken. "None" sends only the contract text with no image, still counts as style input, and adds no default look. The result is stored in `exemplars.json`'s `reference`, not asked again on resume, and cleared when a different set is chosen.
- **The spec session has network access.** It has pi's `bash` open and follows the `web-research` skill: the arXiv API (no key needed; Brave search when `BRAVE_API_KEY` is set) to find the closest prior work or baseline method figure, download method figures from arXiv HTML pages, and `read` how others draw the same kind of robots, sensors, and data shapes. Figures that had been researched online came out better, so it always searches before writing the brief. Drawing inspirations go straight into the brief's `Drawing` and the direction prompts, in its own words; anything the paper does not say (baseline modules and so on) goes into the brief only as an Assumption and enters the spec after you confirm it, with `ref` as `web:<n>` and sources in `notes/sources.md`. This is a requirement in the prompt and the skill, not a hard gate: the tool logs to `.figo/research.jsonl`, which the agent cannot change, and when `notes/sources.md` cites no page or figure of another paper that was opened in this run (the paper's own pages do not count) and has no `## Searched` section, `submit_spec` still freezes the spec and notes in its result that no search was made. At most 8 searches and 6 page opens per spec session (`figo/figure/research.py`).
- **The full prompt actually sent for each candidate is saved as `blueprint/candidates/<name>.txt`**, alongside the image and the provenance JSON; the system and user parts are recorded separately, and image-to-image comments are saved the same way. A full request is shown in [image-prompt-input.md](image-prompt-input.md).
- With a sketch, the sketch goes in as an input image; this run's reference images and favorites are passed as input images too, not written into text only.

**Prescreen and choice**

- Every candidate goes through RapidOCR first: the text read is compared against the spec's labels one by one, and found, misspelled, and missing ones are marked; text boxes that overlap are marked crowded. Lines that match none of the spec's text (under half the words matching) are recorded as `extra`, to catch modules the model invented while adding richness. The result is annotation only, with no automatic elimination; the highest score is recommended, and when scores are within 0.05 the candidate with fewer extras, then the earlier direction, wins. Line crossings cannot be measured reliably on a bitmap and are left to the SVG gate.
- You pick one in pi; you can also write comments (e.g. "move the encoder to the left"), and the system edits that image by image-to-image, gives you the new one to pick, over as many rounds as you like. The chosen one is copied to `blueprint/blueprint.png`.
- A run that does not ask (`--no-ask`) takes the recommended one automatically and says so in the report.

**Reconstruction** runs in `/figo-edit`, against the original image (the blueprint) and with no spec; "components" and "text" below mean the boxes and OCR text lines found in the original image (see [edit.md](edit.md)).

- **Scene graph** (`layout.json`): the agent looks at the blueprint and the OCR results and marks each component's box, each group's box and title box (`zooms` for magnified insets), boxes the blueprint drew extra (`extras`), each edge's waypoints (`curve` when curved), each piece of visible text, and the illustration regions to crop straight from the blueprint. Coordinates are the blueprint's pixel coordinates. `preview_layout` draws it on the blueprint for the agent to verify and test-compiles once in memory, listing the errors compilation would produce with the gate's checks (nothing is written to the pack), so the agent fixes errors in the layout itself (a group box not containing its members, overlapping boxes) before freezing; `submit_layout` validates (boxes and points inside the blueprint, referenced objects existing, arrows not crossing pictures, unique ids) and freezes, freezing the structure with it (§7).
- **Measurement**: numeric attributes are measured from pixels by code, never estimated by the agent.
  - Fill and stroke color, stroke width, and corner radius of nodes and groups; edge color and width.
  - **Text size**: each OCR text line is estimated twice, from ink height and from ink width, and the smaller wins (OCR boxes often take in the line above, a border, an icon, or a subscript, which only inflate the estimate). The width is converted with Arial's width table (`canvas/text_metrics.py`) times this blueprint's font-width factor relative to Arial: image-model fonts are usually narrower (one Gemini blueprint was 0.83), and without the correction the size comes out about 20% too small. The factor is the 75th percentile of "width estimate ÷ height estimate" over all body lines, clamped to 0.6–1.2; formula lines and lines of fewer than 3 letters do not take part. Weight comes from stroke thickness ([fonts.md](fonts.md)).
  - **Shapes** are automatic (`canvas/outline.py`): take the box's solid outline (fill the interior, remove attached arrows with an opening), compare it against a rectangle, rounded rectangles at several radii, an ellipse, and a diamond, and use that regular shape at an overlap (IoU) of 0.95, preferring the simpler shape when equally good; when none fits (trapezoids, hexagons, stacked cards), trace the outline as a polygon and draw it as a `path`. The agent can override the shape in the layout.
  - Semantics (membership, which illustrations to crop) are the agent's judgement. SVG text uses TeX Gyre Termes throughout, with sizes converted from the blueprint's font by cap height, and bold following the blueprint.
- **Compilation**: deterministic code compiles the layout and measurements into a first `figure.svg` that follows the representation contract (`ph-*` attributes). Blueprint coordinates are scaled by canvas width ÷ blueprint width; when the blueprint's ratio differs from the canvas's by more than ±3%, the two axes are scaled separately to make up the difference. The ratio is a tier the image model can draw (§7), so the difference is usually about 1% (Gemini's 21:9 is really 3168×1344).
- **Illustrations**: things that are hard to redraw faithfully (photos, charts, scatter plots, heatmaps, layer stacks, small diagrams with their own labels) are cropped whole from the blueprint and embedded as bitmaps (`assets/`), with provenance recorded as which blueprint and which pixel region. Crops may contain text the SVG does not need to write (axes, legends, notes); the OCR boxes of text the SVG does write are painted out at compile time with the surrounding background color and SVG text is written in the same place, so no text appears twice and that content stays editable and checkable. (A rule that crops must have no text forced complex structures to be hand-drawn, and real runs mangled scatter plots and layer blocks alike.) During refinement `place_crop` can crop any region into the figure; when a single object sits on a panel background, `clear_background` can knock the background out to transparent. Boxes, arrows, text, and simple icons are always vector.
- **Arrows follow the blueprint**: any direction (diagonals, polylines, curves via `curve`). Color, width, and dashing are measured from pixels (a dashed line requires an evenly repeating dash-gap pattern, at least 3 pixels; irregular gaps where a curve deviates from its route do not count); arrowheads `head`, two-way `both`, and block arrows `block` (traced from pixels as a polygon) are written by the agent in the layout. Arrows the blueprint drew extra are marked `extra` and become `extra-edge`. The code is in `vector/arrows.py`.
- **Layers and crops**: a crop that takes the blueprint's arrows with it puts a second, SVG-drawn arrow out of place, and a crop drawn last covers arrows and text. So compilation patches the arrows and text that the SVG draws for itself out of the crops (`cv2.inpaint`, removing only those strokes and restoring surrounding gradients and textures, `vector/crops.py`); layer order is fixed at pictures, arrows, text, with all text in a top text layer recording its owner via `ph-owner`; pictures act as obstacles (a route through an unrelated crop is reported during layout, and by the gate); an unframed component's arrows snap to the edge of its picture.
- **Depth** (`canvas/fills.py`): a box's linear gradient is measured from pixels (two stops, one of 8 directions, looking only at pixels close to the fill color, treated as solid when the ends differ by less than 12, and a middle that does not lie between the ends does not count), and so is a drop shadow (dark bands on two adjacent sides outside the box and none on the opposite sides, drawn as an offset dark shape, never a `filter`). Radial glows are not measured and come from crops.
- **Parts** (`figo/vector/parts/`): things in the blueprint made of flat shapes and measurable from pixels are drawn as editable vectors rather than cropped. `grid`: squares in rows and columns (token rows, matrices, heatmaps, color bands, legend swatches). `stack`: several layers offset and stacked; `sheets` are flat rectangles offset layer by layer, `slices` are blocks seen at an angle and cut into slices. `cylinder`: a database. The agent recognizes what it is and counts it (rows, columns, layers, style); the tool measures the rest: the actual positions of cells and layers (image models space them unevenly), fills, strokes, corner radii, depth. Stack geometry is fitted by drawing and comparing: a grid search over the two parameters the style allows, picking the pair whose outline and edges match best. The agent writes them in `layout.json`'s `parts`, the compiler draws them at `submit_layout` time under their node, extra box, or group, and anything missed is added with `trace_part` during refinement. When something cannot be measured, `submit_layout` refuses with `invalid_layout` and says why. The principle is generalization, not tuning for individual figures: small differences are covered by `compare_region` and `measure_region` in refinement. Separated thin slabs and wave-bottomed document stacks are crops.
- **Refinement**: the agent edits the compiled result with the semantic edit operations: fixing gate items, adding formulas (`place_formulas`, which writes the snippet straight into the figure), adjusting details. After every change the observation includes a "blueprint | render" side-by-side. Deviating from the blueprint serves only two purposes: fixing a failed gate item, and correcting a typo to the spec ([edit.md](edit.md)).
- **Background removal** (`figo/assets/background.py`): clearing by the picture's edge color: take the most common color along the edge, flood-fill from the edge pixels of that color, and clear only background connected to the edge, keeping the whites and light colors inside the subject. No model, no GPU, Pillow only, a few to a hundred-odd milliseconds per image. rembg's `isnet-general-use` (letting a model guess the subject) was tried: on real crops, layer stacks went translucent, a waveform with a grid was almost entirely removed, and heatmaps and photos were left with a small patch; edge-color clearing kept layer stacks, waveforms with grids, distribution curves, and cards intact. Limitation: background enclosed by the subject (between a scatter plot's lines) cannot be cleared. Charts, heatmaps, and photos are a single block of content and must not be cleared, so crops are kept whole by default and the agent decides whether to turn clearing on (`place_crop`'s `clear_background`).

**Local assets** (`figo/assets/`, `vector/asset_tools.py`): icons and small diagrams the blueprint lacks, or that were cropped badly, are supplied on demand by tools:

- **Vector icons**:
  - **Curated set** (the only set a run uses): `icons/` in the repository. `icons/concepts.json` lists the concepts common in AI method figures (counted from the analyses of the exemplar library, e.g. frozen vs trainable, document, database, robot, GPU, brand logo, cell), each with search terms and a few hand-picked icons, monochrome recolorable ones preferred, plus one colored. `figo icons curate` copies from the full library to `icons/<iconset>/<name>.svg` following that list and writes `icons/index.json` (concepts as categories, search terms as aliases). Your own icons go in `icons/<iconset>/` too, outside the index, and rank first in search; re-curating does not touch them.
  - **Full library** (used when picking icons): `figo icons build` downloads 10 pinned sets into `<home>/cache/icons/` (not in git, rebuildable): monochrome recolorable mdi, carbon, tabler, lucide, healthicons; the biology and chemistry Bioicons (pinned GitHub commit); brand logos simple-icons, logos; colored icon-park, fluent-emoji-flat. The list is in `figo/assets/icon_sources.py`. noto (almost entirely gradients) and material-symbols (duplicates mdi) are not included. `figo icons search <term> --catalog --sheet x.png` searches the full library.
  - **Cleaning** (`figo/assets/svg_clean.py`): icons are untrusted input. Keep shapes, gradients, clip paths, masks, and internal `<use>`; remove scripts, external links, images, text, and editor-private tags; rewrite class rules in `<style>` and `style` attributes as plain attributes; prefix internal ids with the element's id when placing.
  - **Accepted by the environment** (`figo/assets/icon_build.py`): render once before and once after cleaning (16×16 cells of 48 px per page); anything with more than 3% of pixels changed, or that renders blank, is rejected, with the reason recorded in `build.json`.
  - **Search and selection**: `find_icons` matches by name, alias, category, and icon-set name in `icons/` (no network) and returns a numbered list and a numbered contact sheet; the agent picks from the image. `place_icon` sets `currentColor` to the given color (colored icons with `recolor: false` keep theirs). Provenance records the license and author, so CC BY icons can be attributed.
- **Generated images**: `generate_asset` uses the first image model to draw a single subject, then places it in the given box. Transparent background: gpt-image is asked for `background: "transparent"` directly; other models draw on white and the background is cleared by edge color, then blank edges are trimmed. OCR checks the original image for text and refuses if there is any.
- **Provenance**: all recorded in `assets/provenance.json` and listed in the report; the gate requires every `<image>` to have a known source (§8).

## 11. The judge

The judge (`figo/judge.py`) is a vision model configured in `config.toml`'s `[[judges]]`; the first table is used. It labels and analyzes images in the exemplar and poster libraries (`figo library label` / `analyze`, `figo library poster label` / `analyze`), and `figo doctor` checks it.

- **The judge must not come from the same vendor as the image models.** On the same evaluation figure, a Gemini judge rated its own blueprint; Claude Opus 5.5 had the original win all 15 times on fidelity, separating nothing; GPT-6-sol ranked in agreement with Gemini and separated the scores. `figo doctor` checks that the judge does not share a key with the image models.
- The evaluation that compares generated figures against originals item by item with the PaperBanana protocol (`figo eval`) is kept outside this repository.
- Fresh-context vision checks inside a task (reconstruction's residual rounds, `/figo-edit`'s revise check, the poster's faithfulness review) do not use the judge; they ask pi's current model through a one-off consultation session (§14).

## 12. Terminal interface (pi)

The entry point is pi ([pi.md](pi.md)): `/figo-paper`, `/figo-edit`, and `/figo-poster`.

- Asking questions, picking the blueprint, watching progress, interjecting, and stopping (`/figo-stop`) all happen in pi.
- **Mid-run** you can interject (pi's Enter / Alt+Enter), but the spec stays frozen; course correction goes through revision (§13).
- To see how a run went, read `transcript.jsonl`, `result.json`, and pi's own session files in the pack.
- **The other commands are in pi too**: every command starts with `/figo-`, grouped by object (`/figo-pack`, `/figo-icons`, `/figo-library`, `/figo-Imager`, `/figo-doctor`, and others), with the operation chosen inside the group. Commands are generated from the Python catalog (`figo/cli/catalog.py`), and the extension hard-codes none of them. Anything that costs money, takes time, or changes data asks first, and only one background command runs at a time. The chat model calls the same commands through the `figo_command` tool, with the same rules. Extend pi, never fork it. Details in [pi.md](pi.md).
- **The browser**: `figo web` runs the same flows from a page ([web.md](web.md)). It starts `pi --mode rpc` with the extension and relays between pi and the page, so the questions, the rules, resume and stop are the extension's own and no pipeline logic lives in the web server.

## 13. Revisions

- Every change records a revision on the pack's timeline, and you can go back to any revision (`restore_revision`) or compare two (`diff_revisions`).
- **Revising a figure.** Before delivery, `/figo-revise` opens the pack's `figure_spec.json` for editing (the old spec is backed up to `.figo/figure_spec.before-revise.json`) and reruns from it, which throws away the old blueprint. After the blueprint is chosen, changes go through `/figo-edit` rounds on the figure ([edit.md](edit.md)): you write what to change, the agent plans it, you confirm, and the result is kept or discarded as a new version. The same hard gate judges the SVG.
- **Images are kept only for key revisions.** Each revision stores three images (render, ID overlay, blueprint side-by-side), about 1.5 MB, and a run with 30 changes left 50 MB. The images serve the working agent, so at delivery only the session's first revision, the compiled layout, the revision each residual round saw, the delivered revision, and the last revision keep theirs. Source files, scenes, and check reports are kept for every revision, so any revision can still be restored, compared, and re-judged (`vector/pipeline.py`'s `slim_revisions`). Measured: one pack went from 49 MB to 13 MB.

## 14. Agent

- **pi is the default planner** (`figo/planner/pi.py`; `build_planner` constructs `PiPlanner` unless `[agent] backend`, `FIGO_AGENT`, or `--agent` names another). External agent CLIs (Codex, DSH, WorkBuddy) are optional backends: `figo/planner/cli_agent.py` runs the CLI as a subprocess and serves the toolkit to it as a stdio MCP server (`figo/planner/mcp.py`), so the gate, revisions, and tools stay in figo. Offline tests use the fake planner and fake extension channel in `tests/unit_tests/fake_planner.py` and the fake Codex CLI in `tests/unit_tests/fake_agent.py`, which are not product code. Details in [agents.md](agents.md).
- **Library commands** (`figo library label` / `analyze`) use the judge (`Judge.consult`, plain HTTP; `--model` names the judge), not pi.
- **Skills**: the system prompt lists the phase's skills (name and description), and the agent reads one in full with `read_skill` when it needs to. Skills hold only how to work, with no statistics or provenance. Details in [skills.md](skills.md).

## 15. Runtime environment and dependencies

- **System and toolchain**: Linux and macOS, Python 3.12 or later, with the environment managed by pip or uv.
- **Browser**: required; Playwright's pinned Chromium first, then Chrome; `FIGO_BROWSER` names `chromium`, `chrome`, or an executable, and a named choice never falls back. With no browser the run errors out. To keep geometry measurements comparable across machines, Playwright's Chromium is the default, and every revision records the browser name and version.

| Purpose | Library |
|---|---|
| Rendering, measuring, printing PDF | Playwright (driving Chromium) |
| PDF parsing | PyMuPDF (the layout model ships in the package, so it installs in China) |
| LaTeX parsing | pylatexenc |
| Text checks on generated assets, prescreening candidates | RapidOCR |
| Box shape fitting and outline tracing, region comparison, inpainting | OpenCV (opencv-python-headless) |
| Formulas (optional) | XeLaTeX, dvisvgm (system TeX Live); without them the figure simply has no formulas, see [fonts.md](fonts.md) |

- **System software**: pip-installable libraries come first. System software that is genuinely needed goes in the `Dockerfile`, is called only where it is used, and when missing either fails with a clear error or is skipped and named in the report. TeX Live works this way. Anything a pip package already covers is not installed: PyMuPDF replaces poppler's `pdfinfo`, `pdftoppm`, and `pdftotext`, so neither poppler nor ghostscript is installed; fontconfig and cairo are not depended on either.
- **CI**: Linux only. GitHub's Linux runners install Playwright's Chromium, so browser-dependent tests run in CI too; no test touches the network or calls a model.

## 16. Storage and configuration

User data and code live in the same directory (the repository root; an installed figo uses `~/.figo`), and `FIGO_HOME` moves all of it elsewhere. Git keeps only what a collaborator needs: the exemplar library, the favorites, and the curated icons; packs, `cache/`, the poster library, and `config.toml` stay out (see `.gitignore`).

```text
<home>/
├── config.toml                 image generation, judging, and other config, with keys
├── packs/                      one directory per task
│   ├── paper/<name>/           paper projects: project.json, shared input/ and extracted/, and the figure
│   │                           packs figures/fig-<slug>/ (pack.json, spec, blueprint, layout, SVG, exports)
│   ├── poster/<name>/          poster packs
│   └── edit/<name>/            standalone edit packs
├── cache/                      download cache: arXiv papers by versioned ID, the full icon library
├── preferences/                favorites: favorited reference images, preferences.md (hand-written)
├── icons/                      the curated icons a run searches, and your own
└── library/
    ├── paper/                  exemplar library: reviewed method figures in folders by topic, index.json
    │                           holds labels and analyses
    └── poster/                 poster library: other papers' conference posters, in folders by orientation
                                and layout, index.json holds labels; not in git, shipped as a dataset
```

- After the gate passes, the figure is copied into the paper project at the path you name with `--copy-to`, e.g. `fig/method.pdf` (`.pdf`, `.png`, `.svg`, or `.drawio`). Nothing else is ever written into the paper project.
- The template [`figo/config.example.toml`](../figo/config.example.toml) lists every key. The ones that carry decisions:
  - `[image]`: `directions` (layout directions per model; candidates = enabled models × directions, at most 6), `aspect` (empty means ask during clarification), `aspects` (allowed ratios; with Gemini, only its tiers).
  - `[[image.models]]`: one table per image model: `api` (`openai` or `gemini`, default `gemini`), `base_url` (default: the API's own service), `model`, `size`, `quality` (openai only), `api_key` or `key_env`, `enabled`. `[[image.fallbacks]]` names only what differs from the first enabled model.
  - `[[edit.models]]`: the image models (gpt-image or Gemini) of `/figo-edit`'s revise stage.
  - `[[judges]]`: the judge (§11); the first table is used, more as fallbacks.
  - `[font]`: the font set for formulas.

## 17. Starter papers

All arXiv papers with LaTeX source, avoiding NeurIPS 2025 because PaperBanana-Bench is drawn from it and must stay available for evaluation. Every method figure was downloaded, rendered, and looked at:

| Paper | Method figure | Difficulty | What it tests |
|---|---|---|---|
| [2605.11987](https://arxiv.org/abs/2605.11987) Random-Set GNNs | Fig. 2 | Simple | one left-to-right line: input image → vector block → probability simplex |
| [2605.25061](https://arxiv.org/abs/2605.25061) GL-LFGNN | Fig. 1 | Medium | two branches, global and local, fused through a gate; dashed module boxes, subscript math, an operator legend; a one-sentence caption |
| [2607.00529](https://arxiv.org/abs/2607.00529) NoPA (ECCV 2026) | Fig. 2 | Complex | four stage panels, input and output boxes, embedded photos, depth maps, and 3D renders, a decision diamond, and matrices |
| Alternative: [2401.01326](https://arxiv.org/abs/2401.01326) ATG | Fig. 2 | Medium | encoder-decoder structure, many math labels |
| Alternative: [2606.06878](https://arxiv.org/abs/2606.06878) cross-view grasp | Fig. 2 | Complex | a two-branch structure with renders, the two branches sharing weights |

3D-Mem (basically photo collage) and RA-SGG (too dense) are not used. Starter papers are pulled by arXiv ID. The development sets (FigureBench, PaperBanana-Bench, Paper2Poster), the PaperBanana-Bench regression evaluation, `figo eval`, and unattended batch runs (`figo batch`) are kept outside this repository.

## 18. paper2poster

`/figo-poster` makes a poster of a paper. The code is in `figo/poster/`: the root holds the shared pack (`pack.py`), spec, template parts, measurement, and gate, and each agent phase is a subpackage (`brief/`, `style/`, `fill/`), with the whole flow in `pipeline.py`.

### 18.1 What we borrow

No existing system can be adopted wholesale, so this combines three sources:

- **The skeleton is Reel's paper2poster**: fixed-canvas HTML, the browser measuring real geometry, and `slack` reporting "which section, its fill ratio, how many pixels short". The deterministic parts (`slack`, `polish`, `preflight`, `compose_poster`, `fit_logos`) live in `figo/poster/` as unchanged as possible, with the MIT attribution kept; poppler calls became PyMuPDF. Reel's `SKILL.md` is not copied: it is split into Figo's per-phase skills, and the rules that "must pass" are in the gate, judged by the program.
- **Gate discipline from PosterMELD and PosterVisor**: a vision model cannot override a failed deterministic check; exhausting the repair budget records a failure and delivers nothing; layout capacity is settled once, when the spec is written.
- **Anti-cheating from RAP's CSS Safety Guard**: anything that hides a problem to pass a check fails the gate.

Not taken: letting a vision model be the main detector (Paper2Poster, P2P, Any2Poster); overflow is measured, not judged by eye.

### 18.2 Representation and artifacts

- The poster skeleton is fixed-canvas HTML/CSS, composed from template parts whose contract with the fill loop is in `figo/poster/templates/README.md`; `docs/representation.md` and `figo/canvas/svg.py` are for method figures and do not apply.
- The canvas is portrait A0 (33.1×46.8 in) or landscape 60×36 in.
- **The hard gate covers PDF/PNG only** (geometry measured by the browser).

### 18.3 A run

The same way of working with a person as method figures: the person settles the requirements up front, the middle is fully autonomous, and the person judges the result. A poster is its own pack in `packs/poster/<name>/`. Given a paper, the pack extracts into `input/` and `extracted/` itself; given an existing paper project, `extracted/` links to the project's extraction, and the project's Figo method figure can be chosen too. Each step's result is recorded in the pack's `pack.json`, and `/figo-poster <poster pack>` continues from the step it stopped at.

1. **Entry**: `/figo-poster <paper>`, where the paper can be a PDF, an arXiv ID, a LaTeX project, or a paper project under `packs/paper/`. A poster's figures are cropped from PDF pages, so input with no PDF (an idea) is refused. At pack creation the paper's figures are cropped to `figures/fig<N>.png`, any Figo method figure in the project (the chosen blueprint) is copied to `figures/figo-<id>.png`, and `figures/index.json` says what each file is.
2. **Clarification**: in the brief phase (`figo/poster/brief/`) the agent follows the `poster-brief` skill and calls `ask_user` one question at a time, asking only what the paper cannot answer.
   - Always ask about the canvas (`q-canvas`): portrait A0 or landscape. For a size a conference fixes, take the closer orientation and record it as an assumption.
   - When the project has a Figo method figure, always ask which one fills the method cell (`q-method-figure`), see §18.4.
   - Ask as needed: the one message to get across at a glance; links the paper does not have (code repository, project page) and institutional logos.
   - Do not ask about layout, colors, or font sizes, nor anything the paper answers.
3. **Confirm and freeze the outline**: the agent writes what it will say to `notes/brief.md` and shows it with `confirm_brief` (shared with method figures through `figo/tools/brief_tools.py`), then writes `poster_spec.json` (orientation, each card's claim, the numbers that must appear, which figure goes where) and `header.json` (title, authors, affiliations, venue, links, logos, the method cell's figure and caption), and calls `submit_spec`. The program checks that the cards are exactly those of some layout; each card has at least one claim; every number appears verbatim in the paper's body text; figures exist, are each placed once, and the method figure is not repeated into a card; the must-ask questions were asked (unless you ended the questioning early); and the outline was confirmed. On success both files are frozen by hash. How many words each card gets is decided in step 5.
4. **Settle style**: the style phase (`figo/poster/style/`, an agent session) first works out which directions this orientation has: each layout with at least 2 posters in the library counts (portrait `hero_band`, `columns`, `rows`; landscape also `wide_center`). For each direction it retrieves 2–8 posters of the same layout (by paper title and claims, narrowing by topic when that helps), looks at the images and the pre-read analyses, and induces the style they share: palette (hex and roles), card decoration, header-bar look, text density, how figures are placed. Every item must name which posters have it, and fewer than half the set is refused. The result goes into `style.json` and the posters' images are copied to `style/<direction>/`; then you pick one reference poster per direction with the image picker (or none), also recorded in `style.json`. A small set of 2–4 is allowed; when a direction has fewer than 2, other layouts of the same orientation may be mixed in, and the style says so. When the library is empty, no direction is usable, or you skip this step, it goes straight to the next one.
5. **Pick a template**: a template is a combination of four parts (`figo/poster/templates/`), not a preassembled page: layout (portrait `full`, `half`; landscape `full`, `half`, `3col`) × style × header bar × palette, landscape also having a code-scan area. The style contract is first mapped onto existing parts: the palette to the nearest theme, the card decoration to the styles that draw it, the header-bar look to a header bar with or without a logo slot. The program picks 4 part combinations by orientation and cards (portrait `full` only for wide method figures; header bars without a logo slot when there are no logos; with a contract, only from matching parts, falling back to the full set with a note in the preview when nothing matches), renders the spec's claims in them as previews, and shows them side by side in pi for you to pick, or "Show another set" for a different combination. Each round is seeded with its turn number, so it is reproducible; the previews and each card's measured capacity are recorded in `previews/<round>/`, and options note which direction's style they follow. After you choose, the program computes each card's word range from the area left after its title and figure (§18.8), writes it into the spec, and freezes the spec (`by: harness`); cards where the preview cannot hold the spec's content are marked in the options.
6. **Fill**: fully autonomous, with `ask_user` off; you step in only by interjecting or `/figo-stop`. The loop is §18.7. The fill prompt states the chosen direction, the style in one sentence, and the reference poster; the agent may open the reference image, but the template and the styles cannot be changed.
7. **Wrap-up**: print to PDF and show the final screenshot and conclusion in the conversation. If the budget runs out before the gate passes, the run stops, marked `needs_decision`, listing the findings that fell short; running `/figo-poster <poster pack>` again refills from the current cards.

Extras: logos and QR codes (Reel's `fit_logos`; the `poster` extra's `segno` writes QR codes); no narration audio. A pack holds only what it will use: the fonts the template references (not the whole `figo/fonts/data/`), no page images (a poster reads body text and figures, not pages), each revision round keeping only cards, parameters, and measurements while poster images keep only the last round, and style posters shrunk to 1600 px on the long side; after a poster is delivered, the unchosen directions' style images are deleted.

### 18.4 Figures in a poster

Always the paper's own figures; generated images never go into a poster. Figure sources live in `figo/sources/`:

1. With LaTeX source, use the source's image files (`figo/sources/figures.py`).
2. For a figure made of several files, or with PDF only: crop from the PDF page by measured drawing clusters (`figo/poster/crops.py`, thresholds in `limits.py`); the crop's provenance goes into the report.
3. The agent gives each figure a section and a role when writing the spec, and once the spec is frozen the assignment is fixed, so the rule appears in one place only.
4. The method cell's figure is settled in the brief phase: when the project has a Figo method figure (the chosen blueprint), you must be asked whether to use the paper's original or that one; when it does not, the agent picks from the paper's figures, using the one that best explains the method when the paper has no method figure, and saying so in the question or an assumption. The chosen figure goes into `header.json`'s `method_figure` and cannot be placed in any other card.

### 18.5 Hard gate

Thresholds are written in one constants module, `figo/poster/limits.py`; documents refer to it rather than copying numbers (Reel's docs and code disagreed, see §4).

| Hard gate (fail and nothing is delivered) | Warnings only |
|---|---|
| Outside the canvas; cards overlapping | the rest of polish's items |
| Any card not FULL, judged by whitespace at the card's bottom: whitespace of at most one line of text or 6% of the content area is FULL, ink reaching into the bottom padding is SPILLAGE, past the border is OVERFLOW (Reel's ink-bottom ÷ card-height ratio cannot judge short cards, whose padding keeps the ratio from reaching 0.90) | sentences the faithfulness review still has not changed in its last round (§18.7) |
| Any text below the minimum size (24 pt on A0, `limits.MIN_TEXT_PX`) | |
| A figure spanning less than 90% of its card on at least one axis | |
| Ink clipped by an element with overflow set (judged by ink, not by scroll size) | |
| Whitespace between two blocks of ink inside a card over 1.2 line heights (`limits.INNER_VOID_LINES`; with paragraph gaps pushed to the limit, the whitespace moves under the heading, where the bottom check cannot see it; the template's own widest spacing is about 1.05 lines) | |
| Every claim in the spec and every required figure appears on the poster (matched by `data-spec-id`) | |
| LaTeX leftovers, placeholder text, referenced image files missing | |
| The PDF is 1 page, with the declared size | |

Hiding a problem is closed off by construction: the agent writes only card fragments with the body-text tags, attributes, and classes the template allows, and no inline styles (§18.7), and the gate reports ink hidden behind an element's overflow.

### 18.6 The poster library

`<home>/library/poster/`: conference posters from ICLR and ICML 2026 (method figures already removed), stored as JPEGs 2400 px on the long side. It is not in git and ships in the dataset `figo library export` writes. Each record holds the paper, abstract, source, and original size, plus labels read from the image: orientation (from the size), layout (`columns` equal-width columns, `wide_center` a wide center column holding the main figure, `hero_band` a full-width method-figure band, `rows` read row by row, `other`; `figo/library/taxonomy.py`), main column count, and topic. Folders are split `<orientation>/<layout>/` for browsing; `index.json` is authoritative. `figo library poster import|label|analyze|list` (`figo/library/posters.py`) imports, labels with `[[judges]]` (4 posters per question composited into one image), and counts. Each poster is also pre-read once for how it is drawn, per the `read-poster` skill (`figo/poster/skills/`), with the whole Markdown stored in `analysis`: the abstract says what the paper is about, while a poster blueprint borrows someone else's design, so referencing reads the analysis and the original image, and the abstract only serves topic retrieval and excluding the paper itself. The style phase (§18.3 step 4) retrieves by orientation and layout; the paper being drawn never has its own poster returned.

### 18.7 The fill loop

Using the method figures' loop skeleton (auto-capture after a change, restorable versions, the gate not letting the run stop, a cap on rounds), with the rules Reel wrote into prompts enforced by the program wherever possible:

- **What the agent writes**: only each card's content fragment `cards/<id>.html`, with only body-text tags and classes already present in the template CSS, and no inline styles. The template is frozen and the harness assembles the poster. The card count and positions are fixed by the template and which section a figure goes to is fixed by the spec, and the agent can change neither; if a card cannot be filled or cannot fit, it says so and records a failure with a suggestion to change templates.
- **Continuous levers**: `set_lever(target, lever, value)`, with ranges in `figo/poster/limits.py` and out-of-range values refused. Two per card: the height of that card's figure (`figure_scale`) and the paragraph gap (`gap`); one for the whole poster: the font-size multiplier (`font_scale`, target `poster`, body text no smaller than the minimum size). Font size is poster-wide because per card, the agent pushed all four cards' font size to the 1.1 ceiling to fill them, and adjacent cards ended up with body text of different sizes. No `min-height` is given.
- **The program closes small shortfalls itself**: when the distance to FULL is small (`limits.AUTOFIT_MAX_PX`), the program increases the paragraph gap to close it and says so in the feedback; larger shortfalls are left to the agent to fill with content.
- **Feedback after every change**: all findings, hard-gate ones first; each card that falls short, with its band, fill ratio, pixels short, which element the whitespace sits under, and roughly how tall one line of text is; the current text of that card's fragment; a zoomed screenshot of the problem card; and a full-page screenshot (2576 px on the long side, which current Claude models read without downscaling) only in the first round, when the agent calls `render`, and when the gate passes. The `zoom` tool shows any card or region at native resolution.
- **Anti-oscillation**: each card's fill-ratio history is recorded; crossing back and forth over the FULL band, or two consecutive moves that do not get closer to the target, is named in the feedback, as a reminder only.
- **Faithfulness review** (`figo/poster/fill/review.py`): when the template is chosen, the paper's body text `paper.md` is copied into the pack (read-only), and the prompt requires every sentence on a card to come from it. When the gate passes and the agent wants to stop, a consultation (a fresh pi session with no tools, the same mechanism as reconstruction's residual rounds) is sent `paper.md` and the plain text of all cards and lists any statement the paper does not support; if there is one, it goes back to the agent to fix, and the gate must pass again afterwards. The same state is reviewed once, at most 2 reviews, with results in `faithfulness.json`. If the review fails or there is no consultation, it is skipped. The reason: in one run the agent wrote "less memory traffic", which the paper does not say, to make up word count.
- **Skills**: `poster-fill` (whether to add content or pull a lever when short of pixels, and how to spot a deadlock) and `poster-writing` (how to write poster text), kept separate; rules the program already enforces are not written into skills.

### 18.8 Template capacity

- **Capacity has to line up when the template is picked.** In real runs two papers got stuck on the Headline Numbers card: the bottom row's three cards share one height, the two beside it had more text and pushed the row taller, while the spec gave Headline only 15–60 words; adding words exceeds the spec, and pulling the gap is caught by the whitespace-in-the-middle check. Making the number blocks inside the card stretch to the card height passed the gate but left most of each block empty background, so it was not kept. Hence the frozen spec is "what to say" (claims, numbers, figures), and each card's word range is set from that card's area once the template is chosen: one word of body text takes about `limits.WORD_AREA_LINES2` squared lines, and a card holds `limits.CAPACITY_WORDS` of the words that would tile its text area (gaps between blocks, bullets, and ragged line ends take the rest). Step 5's preview also checks whether the spec's content fits.
- **Three fixes to Reel's template**, carried in the template parts (the change list is in `figo/poster/templates/README.md`): `@page` in px; the Headline small block's fixed height and `overflow: hidden` removed, so text is no longer clipped; `fit()`'s figure floor computed after the caption is subtracted, at 91% of the card's width (computed before, wide figures with captions got only 75–79%). Body text is TeX Gyre Termes carried with the run directory (copied into the pack by `figo/poster/pack.py`), the same serif as method figures: Reel's system Arial resolved to whatever stood in for it on Linux, so glyphs changed between machines; Termes is narrower than Arial, so each card needs more text to fill.
- **Tinted blocks count as ink** (except a card's own background): content extends as far as the tint or gradient is laid down.
