# Editing an image (M10)

Decided 2026-11-24. The revise stage and the reconstruct stage are both built (`figo/edit/`); the reconstruct stage has only been run through scripts, not yet for real in pi.

`/figo-edit` is the second entry point beside `/figo-paper`: you give it **an existing image** (PNG or JPEG), it revises the image according to your instructions, then reproduces the image faithfully as an editable SVG. Either step can run on its own; the artifact is a PNG, with the SVG added when you want it.

How it differs from `/figo-paper`:

| | `/figo-paper` | `/figo-edit` |
|---|---|---|
| Input | A paper or an idea | An image; it does not take a paper |
| Goal | Design a new figure | Revise an existing image, or reproduce it as vector art |
| Image models | Draw candidates from prompts, one of which becomes the blueprint | Used in the revise stage only, and only on the regions the user selected |
| Spec | Written by the spec agent, then frozen | No spec; the tools extract a target list from the original image and freeze that |
| Style | Style references, favorites | Carried over from the original image |

`--sketch` also takes an image, but it is only a reference handed to the image model, which draws a new image, so it cannot be guaranteed to match. `/figo-edit` is the one that holds to the original.

## Entry points and interaction

- In pi it is `/figo-edit <image | edit pack | paper project | figure pack>`, corresponding to `figo edit`. The code is in `figo/edit/` and the CLI in `figo/cli/groups/edit.py`. Like `/figo-paper` it has to ask you questions and to ask pi's model, so the extension starts it as a child process (registered in `index.ts`) and it is not in the catalog; run directly in an ordinary terminal it is refused.
- **Project input (2026-11-26)**: given a paper project with a `project.json`, `/figo-edit` finds the current figure pack and its chosen `blueprint/blueprint.png` itself, copies `figure_spec.json`, `notes/brief.md` and the paper's method excerpt into the edit pack's `context/`, then goes straight to reconstruction; neither `--svg-only` nor `--context` is needed. The context only explains small modules and labels; the blueprint is the only standard.
- **Interactive**: each round first opens an input box asking what to change (type `undo` to undo the previous round; leave it empty or press Esc to finish), then the agent turns that into a plan for you to confirm, and finally you pick a candidate. `--request` replaces the input of the first round.
- One edit is one edit pack. A standalone edit pack lives in `packs/edit/<date>-edit-<name>/` (a project figure's edit pack lives in `packs/paper/<project>/figures/<figure>/edits/`), and its metadata is `edit.json` (not `pack.json`, so the figure commands and dialogs do not mistake it for a method-figure task): `versions/vN.png` are the versions (v0 is the original), and `rounds/N/` holds that round's region image, candidates (the pasted-back image and the image exactly as the model returned it) and check record.

## Revise stage (built first)

Changes the image according to your instructions, touching only the planned regions and leaving every other pixel alone. Each round is "request → plan → draw → keep or discard". The code is in `figo/edit/`. The revise stage is in `revise/`: `plan.py` (the plan and its validation), `plan_tools.py` (the plan session's tools), `prompts.py` (prompts), `session.py` (running the plan session), `paste.py` (the canvas sent to the image model, pasting back, alignment), `gate.py` (the gate), `pipeline.py` (drawing, pasting back, checking), `models.py` (the image models).

The plan session can see: `view_region`, to zoom into a region (its grid is labelled in image pixels); `measure_region`, to measure the region's fill, stroke, corner radius and font size from pixels; and `diff_region`, to show, on a retry, how the last drawing differs from the image before it. When a drawing fails (since 2026-11-25) it automatically goes back once: the failed image and the check findings go back to the plan session, the agent revises the plan, the user confirms again, and it draws again; if that fails too, the choice goes back to you. This uses the agent's ability to read feedback and change its approach, rather than having it retry the same plan on another model. The whole flow is in the root `pipeline.py` (asks what to do, then runs the steps in order), your questions and answers in the root `rounds.py`, and the edit pack in `pack.py`.

1. **Request**: figo opens an input box; you write what to change in your own words (type `undo` to undo the previous round; leave it empty to finish).
2. **Plan** (changed 2026-11-24: it used to ask the model once to fix the regions; it is now an agent session, the same mechanism as `/figo-paper`'s spec phase): in pi a `plan` phase opens; the agent looks at the image, reads the OCR'd text and its position, reads the restatements of the previous rounds' kept edits, and writes `rounds/N/plan.json`:
   - `request`: your own words, written by figo first and unchangeable by the agent;
   - `summary`: the agent's restatement, naming every detail it decided for you (colour values, sizes, positions), above all the ones you did not give;
   - `style`: the original image's style, which every change has to match;
   - `changes`: one entry per change, each with `target` (the element), `region` (a box that holds only this element), `edit` (the concrete English for the image model: colour values, relative size, position, the style of anything new), `new_text` (the words to write) and `keep` (the words the region must keep). One sentence that changes two elements becomes two entries, and whatever lies between the two regions (an arrow, say) is not released.

   The plan and the questions are **always in English**, whatever language you asked in (decided 2026-11-24: all text in the dialogs is English, consistent with the rest of figo); they are shown to you and also spliced into the image prompt, where Chinese would make the prompt a mix of languages. The gate rejects CJK characters in `summary`, in `style`, in each entry's `target` and `edit`, and in the questions.

   When the agent does not understand, or your words are not clear enough, it asks you with `ask_user`, turning a vague word into a concrete option ("light red #F4A0A0, matching the other light boxes"); when the question is "which element is it", it can attach the numbered region image it drew with `preview_regions`. `preview_regions` is also the tool it uses to check the regions itself before confirming. Finally `confirm_plan` shows you the plan: the region image's path in the dialog, the restatement in the transcript, and the region image displayed. You can confirm, cancel, or type a correction for the agent to fix before asking again. How to ask and how to write the plan are in the `edit-plan` skill (`figo/edit/skills/`; only the `plan` phase lists it).
3. **Draw**: a gpt-image model through `images/edits`, or a Gemini model through `generateContent` with the image and the prompt in one request, always with **no mask attached** (changed 2026-11-24: with a mask attached, the relay's gpt-image cannot see what is under the mask and can only redraw it, never change its colour; one request to turn a green Decoder dark blue came out as black blocks three times and was once refused for having no green Decoder in the image. The same request without the mask came out right). The model redraws the whole image, but pasting back takes only the planned regions, so everything outside them stays as it was. Each API gets its own canvas, padded on the right and bottom with the median colour of the original's edge: for gpt-image the original is first scaled into the pixel range the API accepts, then padded to a multiple of 16 in both dimensions (to 3:1 when the aspect ratio is wider than that); Gemini only answers at its fixed ratios (1:1 … 21:9), so the original is padded, unscaled, to the closest one, and the size Gemini answers at does not matter. After generation, the answer is brought to the canvas size, the padding is cropped away at the recorded position, and the image is scaled back. The prompt is composed by code from the plan (`revise.compose_prompt`): first that only the listed contents change and the rest stays as it is, then `style`, then each change's `edit` in turn, then all the `keep` words. Each round draws **only 1 image** (changed 2026-11-24: two used to be drawn in parallel, but the two drawn from the same plan were nearly identical, so the second only cost more); a failed check redraws with the same plan, at most 2 more times, rotating through the models when several are enabled. pi shows progress the way it does for blueprint candidates: a ✓ when a check passes, and a ✗ with the reason when one does not.
4. **Paste back**: first the model's image is shifted back into place by the measured offset, then only the pixels inside each region are taken back into the original, so pixels outside the regions are exactly the original's. When the model redraws, the whole image's colours drift slightly (white becomes 253), and pasting back directly leaves a faint frame around each region, so the edit is first corrected as a whole by the median colour difference between the two images along a ring at the region's edge (no correction when the difference is over 24 levels, which counts as a real change), then feathered 6 px inside the region.
5. **Keep or discard**: asks whether to keep this one (the question carries the image's path); keeping it makes a new version.

### The gate

In the plan phase (before the agent ends the session): `plan.json` is well-formed, `request` is unchanged, there is at least one change, the ids run c1, c2 …, every region lies in the image and has area (when it does not, the finding says which edge it passes and by how many px), and the `keep` words can be found in the OCR result; you confirmed it, and did not change anything after confirming. Your cancel also ends it.

Every drawn image:

| Check | Rule | Verdict on failure (example) |
|---|---|---|
| Alignment | When the model moved the whole image, it is shifted back by the measured offset before pasting; only an offset past 2% of the image's long side counts as a failure, meaning what it drew is no longer this image (changed 2026-11-24: it used to fail past 2 px, which was too strict—a few px of offset is fine once shifted back) | "the image model moved the figure by (+40.0, +0.0) px; at most 16 px (2% of its long side) is corrected" |
| Text | Per change: the `keep` words are still there, the `new_text` is written, and no other text in the region is lost (except words the `edit` names) | "c2: the text 'Decoder' is gone" |
| Judge | Per change, whether it was done; when not, which element and what is wrong | "c2: The flame icon is outside the Encoder box." |

- Nothing outside the regions is checked separately: pasting back takes only the planned regions, so pixels outside them are always the original's.
- The first two are rule checks, and the judge only fills in what the rules cannot check: it is asked only after the rule checks pass, so it can never overturn a rule's failure; no verdict from it, or a change it fails to answer, also counts as a failure. Using a model to decide a gate is the exception to "the environment judges", limited to this one check, because "was the plan carried out" has no rule to check it.
- The judge uses pi's `consult` (pi's current model) and is not configured separately.
- On failure it redraws with the same plan, at most 2 retries. If that fails too, it asks you: keep it anyway (the question states the first failure reason), discard (recommended), **replan from the failure reasons** (a new round, with the request carrying the previous restatement and each failure reason), or type a correction direct (a new round, with the request carrying your correction).

### Saving

Everything from a round stays in `rounds/N/`, failures included:

| File | Contents |
|---|---|
| `plan.json`, `questions.json` | The plan and questions the agent wrote (the agent may write only these two files) |
| `round.json` | figo's record: the answer to each question, each answer to the plan (`yes` with the hash of the plan confirmed, `cancel`, or the correction verbatim), and each drawing (model, elapsed time, offset, check verdicts) |
| `regions.png` | The numbered region image |
| `request/prompt.txt` | The prompt actually sent to the image model; when the image had to be scaled or padded, the canvas each API got is saved alongside as `canvas-openai.png` or `canvas-gemini.png`, otherwise what was sent is the current version's image |
| `<n>-raw.png`, `<n>.png` | The image as the model returned it and the image after pasting back, for the n-th drawing of that round; the number goes up on redraws, nothing is overwritten |

The plan session's prompts, tools and record are figo's own state, kept in `.figo/runs/round<N>-plan/`, the same as the method-figure task's `.figo/runs/`.

`edit.json`'s `rounds` records only each round's request and outcome (`kept`, `discarded`, `failed`, `cancelled`); `versions` records which round and which drawing each version came from.

### Versions

Each edit is saved as a new version, the next edit builds on the latest version, and you can go back to any version. The reconstruct stage does not run after every edit—only once, on the final version.

### Configuration

The revise stage's models are configured separately, apart from the blueprint's `[[image.models]]`:

```toml
[[edit.models]]
api = "openai"                  # gpt-image; "gemini" for a Gemini image model
base_url = "https://.../v1"
model = "gpt-image-..."
api_key = "..."
```

`api` is `openai` (gpt-image) by default and can be omitted, or `gemini` (the Nano Banana series, `base_url` ending in `/v1beta`); anything else is an error. With several enabled, the redraws of a round go through them in turn. In pi, `/figo-Editer` shows and switches them (beside `/figo-Imager` for the blueprint models), and the command line is `figo editer show|use`. With no edit model configured, `/figo-edit` fails at the start, saying where to configure one, rather than quietly switching to another model.

### Real runs

2026-11-24, `gpt-image-2.6-sunburst` on the relay:

- The first version (asking the model once to fix the regions) ran for real in pi: for the one sentence "make Input red and add a flame icon on the Encoder", the regions it fixed enclosed both boxes together with the arrow between them; the result was correct, but each region had a faint frame at its edge.
- The current version has not been run in pi; a script stood in for the plan session and really called the image model on the same request: two changes, each with its own region, the arrow no longer released, and no faint frames; one candidate hit a 504 from the relay the first time and passed on the redraw. Two problems showed: the model drew both boxes a little taller and the region's bottom edge cut the rounded corners flat (the regions that time were written by hand, with only a few px of margin at the bottom); and the "Encoder" text was moved down a little, which the text check cannot detect and only the judge can catch (a stand-in was used that time).

## Reconstruct stage

Reproduces an image faithfully as an editable SVG, in the original's style (built 2026-11-24; run through a script in place of the agent, not yet for real in pi). The code is in `figo/edit/reconstruct/`: `gate.py` (the gate and fidelity), `prompts.py` (prompts), `session.py` (the session), `pipeline.py` (the pack and delivery); the method-figure side gained only a few small openings, listed below.

- **Entry**: `/figo-edit` first asks what to do: revise the image only, convert to SVG only, or revise and then convert. If you choose conversion, it reconstructs the latest version once the edits are done. `figo edit <image> --svg-only` asks nothing and goes straight to reconstructing; offline tests use `tests/unit_tests/fake_planner.py`'s replay planner.
- **Pack**: the edit pack's `svg/v<N>/` is a real method-figure pack, where N is the version reconstructed. The input type is `image`, with no paper; the original is the `blueprint/blueprint.png`, the OCR'd text lines are written to `blueprint/ocr.json`, and the same set is frozen as `blueprint/target.json` (its hash recorded in `pack.json`'s `target`; any change is an error). Revision history, run record, exports (PDF, PNG, draw.io) and report all follow the method figure's.
- **Session**: one agent phase, `reconstruct`, fully automatic, asking you nothing and with no review (the original is the standard, and a review looking at "is it pretty" would only push the agent to change the original's design). The agent writes `layout.json` from the original (nodes, groups, connections, crops, the same as `/figo-paper`); `submit_layout` measures colours, outlines, corner radii, font sizes and line widths from pixels, compiles `figure.svg`, and then refines it. Text is the only thing the tools can extract automatically and reliably, so the agent writes the boxes and lines, and anything missed is caught by the region comparison below.
- **Context**: when the edit pack came from a paper project, `context/` holds `figure_spec.json`, `brief.md` and `method.md`; both the reconstruct session and the revise plan session can read them. They are only for understanding small modules and labels—they cannot add components, change the layout or override the blueprint.
- **Correcting misspellings against the spec** (2026-12-14): the blueprint is still the only standard, with text the single exception. Image models often misspell, and the spec is what you confirmed, so when `context/figure_spec.json` exists, code compares each line before freezing `target.json` (`figo.edit.reconstruct.gate.corrected`): only when the line's edit distance to some spec text (a title, a component or group label, a relation label) is greater than 0, within the `recall_edits` budget, and strictly closer than to every other spec text, is it changed to the spec's spelling, with the original recorded in that line's `ocr` field. Lines shorter than 3 letters and spec texts containing inline math are not corrected; when two spec texts are equally close, nothing is corrected. `ocr.json` keeps the OCR as it was. The correction is fixed by code at freeze time and never left to the agent, so the prompts, skills and gate all read the same target. Only whole lines are compared; a spec text split across two lines is not corrected.
- **Residual rounds** (2026-12-14, `figo/edit/reconstruct/feedback.py`): when the gate passes and the agent wants to stop, the latest render is compared cell by cell with the original (`figo.canvas.regions.compare`, the same grid as the region checks), and the regions still different (missing, extra, different colour) are handed back to the agent, the 3 largest by size, to look at with `compare_region`, measure with `measure_region` and fix; differences that are only glyph shapes or the original's texture can be ignored. It stops on any of: no regions; 3 rounds already sent; this round's residual share not falling by 10% from the previous one; the agent settling again on the same revision (its judgement that all is noise). Each round (including the one it stopped on) is recorded in `pack.json`'s `residual_rounds` (revision number, residual share, regions), and the residual share at the end in `fidelity.residual_share`, so one run shows the difference the residual rounds made. The original is not touched; this hangs off `critique()` after the gate passes (`FigureToolkit`'s `critic` argument).
- **Fonts**: `layout.json`'s `font` selects the whole figure's typeface: `serif` (Termes, like Times), `sans` (Arimo, like Arial), `sans-modern` (Inter). Compiling switches the typeface and converts font sizes by each face's cap height (0.662, 0.688 and 0.728, read from the font files); the draw.io export writes Times New Roman, Arial or Helvetica to match. The method-figure task does not write this field and keeps using Termes.
- **Skill**: a new `reconstruct-figure` (`figo/edit/skills/`): reproduce the original item by item without "improving" it, what to draw versus crop, and how to read the three fidelity checks' verdicts. `trace-blueprint` was split: the general part of reading the image and writing `layout.json` is listed for both the method figure and reconstruction (`phases: draw, reconstruct`), and the rules that concern only the spec moved to `references/with-a-spec.md`; `place-icons` and the four `layout-*` skills are listed for reconstruction too. These shared skills live in `figo/skills/` (see [skills.md](skills.md)).

### The gate

The method figure's 21 scene checks hold as usual (overlaps, text overflow, arrow ends and so on), plus four more, all errors:

| Check | Rule |
|---|---|
| `text_recall` | Every line of text in `target.json` has a `<text>` in the SVG writing it (one character may differ, after ignoring case and spaces), near its original position (within 2% of the canvas's long side); text inside a crop does not count |
| `original_position` | Every node and group in the layout has each of its four edges within 2% of the canvas's width or height of where it was in the original |
| `original_regions` | No region the original draws is missing from the SVG by more than 0.5% of the canvas's area |
| `crop_structure` | A crop of the original holds no arrow ends (ones within 10% of the crop's edge do not count—they are arrows connecting to its frame) and no line of text from `target.json` |

Text recall only recognizes `<text>`, so cropping a labelled block whole is blocked; a photo region with no text can be cropped whole, with no area limit.

**Draw by default, crop only pictures** (changed 2026-11-24): in the first real reconstruction (a CDPruner method figure) the agent cropped 12 blocks as images—the token row, the S\* row, the r bars, the L matrix and the legend swatches. The method figure's `trace-blueprint` already tells it to crop "token grids, heatmaps, layer stacks", which is the best way to keep a blueprint drawn by an image model intact but exactly the opposite of what reconstruction wants, since what the user wants is to be able to edit those blocks. And by the representation contract images sit under arrows, so an arrow connecting to a box inside a crop went straight through the middle of the box; the crop's edge also cut half a letter. Now:

- the "what to crop" list in `trace-blueprint` moved into its `references/with-a-spec.md` and applies to the method figure only (deleted with the drawing session on 2026-12-14); `reconstruct-figure` says only photos, natural images, rendered 3D and dense data plots may be cropped, anything built from flat shapes is always drawn, and any box an arrow connects to is always a node.
- the gate gained `crop_structure` (the table above). Re-judging that run, three blocks were blocked: the S\* row, the H_v\* tokens and the colour bar on the right; the L matrix and the legend touch no arrows or text and are left to the skill's rules.
- grids, stacks and cylinders (merged into "parts" since 2026-11-25, see the parts section of [design.md](design.md)): `trace_grid`, until then reconstruction-only, became `trace_part`, shared by both stages, with the code in `figo/vector/parts/`. The agent counts the rows and columns itself and the tool no longer does (automatic counting is often thrown off by the text and strokes in the cells, which gets in the way); where each cell is, the tool finds from pixels (the cells an image model draws are not evenly spaced). The commonest way is to write them straight into `layout.json`'s `parts`, and the compiler draws them at `submit_layout`.
- looking closely at a region (2026-11-25, `figo/vector/detail_tools.py`, for reconstruction; the drawing phase of `/figo-paper` had it too until it was deleted with the drawing session on 2026-12-14): once the whole image is scaled down, line widths, arrows, corner radii and font sizes are unreadable, and zooming into a region is more accurate than simply raising effort. `compare_region(region)` scales the same region of the original and of the latest render to the same size and puts them side by side (wide ones stacked, tall ones side by side), draws the same grid on both with ticks in canvas units, and lists the objects in the region; `measure_region(region, route)` reads the region with the compiler's own measurements (`Pixels`): the main colours and their shares, the boxes it encloses (fill, stroke colour and width, corner radius, dashes), the text (font size converted to the figure's typeface, cap height, weight, colour), and, given a `route`, that line too (colour, line width, dashes, arrowhead length and width), all converted to canvas units and rounded to one decimal, ready to be written into the SVG. A region is `[x, y, w, h]` in the original's pixels, the same form as `read_blueprint` and the region checks. The refinement steps of `trace-blueprint` gained "compare region by region": once the gate's errors are fixed, `compare_region` each region from step 1's division, and where a detail is wrong, `measure_region` it and only then fix it. The same day also fixed the arrowhead measurement: when the tip touched a frame of the same colour, the frame became part of the head, the head was judged invalid and the default size used; the run is now skipped, and the head width's upper bound went from 5 to 9 times the line width (thin lines often carry wide heads; the demo's is 7).
- judging "can this be drawn" from pixels is unreliable: the share of the 8 main colours was 0.80–0.94 for this crop, and a real photo in the method figure had 0.905, so it was not made a gate.
- formulas (f_φ, X_q's subscript and italics) are not supported this round and are written as plain text in the reconstruction.

The method figure's drift and region warnings become the errors above in reconstruction (the region warning stays, flagging things like different colours).

### What changed on the method-figure side

Since 2026-12-14 the image-to-SVG tool chain serves reconstruction only; there is no longer a branch that draws from the spec:

- `layout_problems` and the compiler do not read the spec: a node's name comes from `lines` or from the text OCR'd inside its box, a group's title from the text in its `title_box`, and a connection's label from the text in its `label_box`.
- `FigureToolkit` must be given the check list and the check context, which reconstruction supplies in `toolkit_for`.
- `start_source` starts a blank figure at the canvas size; `record_session` is public.
- The report knows the `image` input; `Layout.font` and the three typefaces (`TEXT_FACES` in `figo/fonts/faces.py`).

## Fidelity

When the reconstruction ends, code measures five quantities into the pack's `pack.json` under `fidelity` (`figo.edit.reconstruct.gate.measures`), and the report cites them; they do not decide the gate: text recall (the share of the original's text lines written as SVG text near their place), element position (the share of nodes and groups with every edge within 2%), the number of crops, the share of the canvas covered by crops, and the residual share (the share of the whole figure whose cells still differ between the render and the original); the report writes the residual as "first round -> end".

## Order

1. Revise stage: the plan session, gpt-image editing, pasting back, alignment, the gate, versions. First verify whether "an image model's local edit plus pasting back" is a sound key assumption.
2. Reconstruct stage: the target list, the comparison tools, the `reconstruct-figure` skill, the gate, fidelity.
3. The revise stage can be used directly on the figure `/figo-paper` delivers (after rendering it to PNG); this is the "revision" in M6's plan.
