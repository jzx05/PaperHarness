# Roadmap

M0 was committed on the `v1` branch; from M1 on, commits go to `main`. Each milestone ends with a demo (in the dashboard from M2 on, in pi from 2026-11-20), all tests passing, and one commit once you have confirmed it; pushing also waits for your confirmation. The design behind each item is in [design.md](design.md).

2026-11-20: the dashboard, the three planner backends (Claude Code, Codex, DeepSeek Harness), the MCP server (`figo mcp`), the run event file, and the stop flag are all gone, leaving only pi and scripted (scripted was removed on 2026-11-25 as well) ([design.md](design.md) §14, §19). The milestones below are written as history; wherever they touch on these, it is a record, no longer the current state.

2026-11-26: `/figo-paper` now stops at the chosen blueprint (`blueprint_ready`), and the SVG is reconstructed by `/figo-edit <project>`'s `reconstruct`. In the table below, the paper route's draw, SVG gate, and visual review under M2.2, M3.5, and M4 now belong to `/figo-edit` and the old pack paths.

| Milestone | What it covers | Demo at the end | Status |
|---|---|---|---|
| M0 Foundation | Clean out the old structure, switch to Linux and Chromium, fix authentication | Unit tests all pass on Linux; the offline demo renders a figure with Chromium | Done |
| M1 Core loop | Paper PDF or idea (optionally with a sketch) → frozen spec → fast draft (gpt-image-2) → draw the SVG (the three enforced rules) → hard gate → exports → pack | Run the three starter papers once each with their original figure masked; then pick one and run it again with the original figure as the sketch | Done |
| M2 Dashboard MVP | New Task (PDF, idea, sketch), Live Run, Results (fast draft and final version, accept, exports), History | Start a task in the dashboard and watch it run to the end live | Done (deleted 2026-11-20, replaced by pi) |
| M2.2 Terminal UI (pi) | The whole flow as `/figo-paper` inside pi: clarifying questions, blueprint candidates shown and picked, the two agent phases, the gate, status and cost; install with `pi install ./pi`, self-check with `figo doctor` ([pi.md](pi.md)) | Run one paper in pi and get a figure | In progress: channel, backend, extension, and tests are done; awaiting a real run |
| M2.1 Terminal clarification | After reading the paper or idea, the agent asks in the terminal, one question at a time, for the requirements only you know; the answers go into `brief.json` | Run one paper in the terminal; answer a few questions and get a figure | Done |
| M3 Input | LaTeX projects (arXiv IDs included, deferred); crop figures precisely out of the paper, caption them, and embed them in the method figure | Hand over a LaTeX project and get a figure directly | Partly done: LaTeX project input is done; embedding and precise cropping are not |
| M3.5 Blueprint reconstruction | Several image models draw candidates (prompts saved as txt) → OCR screens them → you pick one or write feedback for an edit → blueprint → scene graph (layout.json) → style measured from pixels, first SVG compiled → agent refines; adds a check for crossing lines; `data-ph-*` renamed to `ph-*` | Pick one blueprint from a paper's candidates; the SVG and the blueprint look basically the same side by side, and the gate passes | In progress |
| M4 Style | Reference images and style analysis, favorites, the built-in style library and gallery, the icon library, visual review | Draw the same paper in two styles | Not started |
| M5 Local assets | Vector icons (the local icon library, `figo icons build`), isolated pictures drawn by an image model, transparent backgrounds, OCR checks, provenance | Generate icons and diagrams and put them into the method figure | Framework done, never run for real |
| M6 Revisions and variants | Revision runs with hold checks; parallel variants compared side by side | Write one note and revise a round; pick from 3 variants side by side | Not started |
| M7 PPTX | Export PPTX, render it with LibreOffice, and compare to verify | Edit the exported figure directly in PowerPoint | Not started |
| M9 Memory | Exemplar library (good figures others drew, retrieved by paper content as references); accumulated preferences (taste distilled from your choices); execution experience (runs that passed the gate settle into task memory, task families, and global rules, following Harness VLA / RPent) | When writing a spec, retrieve the most similar exemplars by paper content as image references | Exemplar library framework done, PaperBanana `ref` imported; execution experience was built on 2026-11-22 following RPent and torn out entirely on 2026-12-11 (it was never wired into the current flow, see below) |
| M10 Edit an image from an image | `/figo-edit`: give it one image; the agent turns your request into a plan and, once you confirm, edits it locally with gpt-image (paste back only the plan's regions, register them, have a vision model judge each one), then reconstructs it as an editable SVG (target list, comparison tools, fidelity gate) ([edit.md](edit.md)) | Change one module of an image; reconstruct an image as SVG and report text recall, element positions, and the share left as residual | Revise stage done (2026-11-24), awaiting a real run in pi; reconstruct stage not started |
| M11 Posters | `/figo-poster`: pack → frozen poster spec (claims, figures, capacity per section) → pick a template and style → agent fills the HTML, the browser measures slack and polish → hard gate → PDF, PNG, PPTX (design §21) | One A0 poster from one paper that passes the gate, with a PPTX you can edit in PowerPoint | Design settled (2026-11-24); the full `/figo-poster` flow (brief → pick template → fill → PDF) was built on 2026-12-11, awaiting a real run to confirm; PPTX not done |

The original M9, "whole-figure draft", was folded into M1's fast draft. M9 now means memory (decided 2026-11-18).

## M9 Memory (planned)

The skills mechanism is wired up (2026-11-18, [skills.md](skills.md)): 4 layout skills and 4 domain style skills are the first batch, induced from exemplar-library statistics. As the library grows, update them through collect → label → measure → revise the skill.

The three kinds of memory are built separately, in this order: exemplar library → preferences → execution experience (withdrawn):

- **Exemplar library**: good figures others drew (PaperBanana-Bench's `ref` split, DiagramBank, figures from your field). When writing a spec, retrieve the closest few by paper content as image references. Borrow the composition only, and rebind the content to this paper.
- **Preferences**: choices such as picking a blueprint, `decide`, and rejecting review comments are logged automatically as feedback, distilled periodically into proposed edits to `preferences.md`, and take effect once you confirm them.
- **Execution experience** (≈ Harness VLA's task memory and global memory): built on 2026-11-22 following RPent (three tiers: fixes, layout, papers; automatic inbox merging; reliability set by counted evidence). Withdrawn on 2026-12-11: the paper flow stops at the blueprint, so the draw session it hung on no longer runs, `/figo-edit`'s reconstruction never hooked into it, auto-merge was never called, and the data it had gathered was cleared. `figo/memory/`, `/figo-memory`, the `read_memory` and `write-memory` skills, and `--memory` were all deleted; git history still has them.

## M0 Foundation (done)

- **Environment**:
  - Python 3.12 or newer (3.13 recommended); manage the environment with pip or uv.
  - Chinese paths and encodings: every file read and write specifies UTF-8 explicitly; command-line output is pinned to UTF-8 too.
  - Add `.gitattributes` to normalize line endings to LF.
  - CI runs on Linux only, once on Python 3.12 and once on 3.13.
- **Deletions and moves**:
  - Removed the switches that hid tools by tier (`code`, `render`, `inspect`, `fill`, `ops`) and the mechanism that hid check results from the agent during a session. Every run offers every tool and full observations.
  - Removed the unused memory module (`figo/memory/` and `run`'s `--memory-*` arguments); no automatic memory, see design §19.
  - Moved the original Reel code from `skills/` to `reference/reel/` (later moved off main; upstream is <https://github.com/microsoft/ResearchStudio>, MIT); the poster task was frozen.
- **Browser**: look for Chromium first, then Chrome, or set `FIGO_BROWSER`; every version and run records the browser name and version.
- **Authentication**: the `claude_code` backend read the variables needed to reach a relay from `~/.claude/settings.json` and passed them in through the SDK's `env` argument; very long system prompts were passed as files.
- **Fixed defects**:
  - Paper section numbers: opening the workspace used to re-parse `paper.md` every time, shifting every section number by one. Sections are now extracted once when the paper is attached, stored in `paper/sections.json`, and read from there; `paper.md` is for the agent to read only and is never re-read.
  - Codex backend: when the SDK was not installed or the reasoning effort was misspelled, the session failed before it started, yet `result.json` showed no error. Such errors now go into the run record.
  - Parse errors and render errors: these used to be told apart by whether the message text contained "parse"; they are now told apart by whether the source parses.
  - Command line: a misspelled `--task` prints a one-line usage error instead of a whole traceback.
  - Prompts: `render` actually returns only the count of each kind of object, but the prompt said it returned object IDs and bounding boxes. Fixed, and it now points at `inspect_objects`.
- **Code comments**: important code got English comments (protocols, concurrency, coordinates and units, thresholds, platform-specific handling). For the comments-only round, a script verified that the syntax tree without comments was unchanged.
- **README and developer guide**: kept in step with the code.
- **Demo result**: unit tests and the browser end-to-end tests all pass on Linux, including a workspace path with Chinese characters and spaces. The offline demo rendered with Chromium: the first version had 4 errors, the second fixed them all, and the verdict passed.
- **Real-model validation**: after clearing every relay variable in the terminal, `claude_code` ran one full session on the example paper. The harness handed over 7 variables from `settings.json` (the log records only their names), the agent rendered twice and finished, and the verdict passed (0 errors, 0 warnings, exact geometry) in about 2 minutes, at an SDK-estimated cost of $0.5. The figure's main flaw was too much white space above and below, so only half the canvas was used; no existing check caught it, and it was left to M1's hard-gate layout check.

## M1 Core loop (done)

Built to the conclusions in design §5–§8 and §10. A few scope agreements:

- Only `claude_code` was built out and accepted; Codex and DeepSeek kept working, unaccepted.
- No limits at first (cost, time, rounds, calls); a run stops only when the agent finishes on its own.
- Removed the poster task and its HTML measuring code; removed the estimated geometry used when no browser was available.

Built step by step, with all tests passing at the end of each step:

1. **Cleanup**: removed the poster task, HTML measuring, the null renderer, and estimated geometry. All geometry comes from the browser, and measurement records arrow endpoints and actual font sizes along with everything else. Browser-dependent tests joined CI too.
2. **Pack**: replaced the old workspace and `runs/` directory, under `packs/<date>-<name>/`; layout in architecture.md.
3. **Input**: a paper PDF gets its text extracted by section and every page rendered to an image; a `--mask` run masks one region of the paper (such as its own method figure); idea text; sketch.
4. **Spec**: the spec fields were finalized (pydantic validation), written by the first agent session, and frozen; a "stop after the spec" switch.
5. **Fast draft**: gpt-image-2 through an OpenAI-compatible image API (the beeapi.dev relay at the time), an image edit when there is a sketch; provenance recorded; skipped on failure.
6. **Drawing and hard gate**: the second agent session draws the SVG. 6 classes of checks, including "fills 90% of the canvas" and the export check. Up to five rejections; a figure that still fails is marked "awaiting your decision". Three Claude Code hooks.
7. **Delivery**: export PDF and PNG; write `report.md` with a three-column verdict; `figo decide` records accept or reject; an accepted figure is copied into the paper project.
8. **Starter papers**: three, fetched directly by arXiv ID, with no separate list saved.
9. **Demo**: run the three starter papers once each with their original figure masked; then pick one and run it again with the original figure as the sketch.

**Demo results** (2026-11-10, `claude_code` through the relay with Opus 5.5, reasoning effort `medium`, Chromium):

| Paper | Input | Spec | Gate | Rejections | Fast draft | Spec session | Draw session |
|---|---|---|---|---|---|---|---|
| 2605.11987 RS-GNN | Fig. 2 masked | 14 components · 15 relations · 3 groups | Passed (r10) | 0 | Generated, 30 s | 19.2 min, $2.11 | 5.8 min, $0.98 |
| 2605.25061 GL-LFGNN | Fig. 1 masked | 14 · 18 · 4 | Passed (r4) | 0 | Generated, 32 s | 14.7 min, $2.20 | 22.0 min, $4.46 (max) |
| 2607.00529 NoPA | Fig. 2 masked | 14 · 18 · 4 | Passed (r5) | 0 | Generated, 33 s | 15.4 min, $2.25 | 7.5 min, $1.33 |
| 2605.25061 GL-LFGNN | Fig. 1 as the sketch, cropped by the agent | 26 · 27 · 4, listing 6 differences between the sketch and the paper | Passed (r10) | 0 | Image edit, 40 s | 13.5 min, $1.99 | 24.0 min, $3.88 (max) |

- The packs are under `packs/` in the repository (not in git); each has `report.md`, `exports/figure.pdf`, `exports/figure.png`, and the fast draft.
- Problems fixed during the demo: the SDK's default 1 MB message buffer could not hold a few page images; the CommonStack key had no image-model permission, so we switched to beeapi.dev; starting a run inside a Claude Code session inherits `CLAUDE_CODE_EFFORT_LEVEL=max`, so a complex figure uses up the output limit of a single response before writing its first version and spins idly (the two GL-LFGNN draw sessions ran at max before this was fixed); the minimum font size in the prompt was not rounded up; the spec table squeezed the drawing hints and the labels into one cell.
- Costs of sessions stopped partway and rerun are not in the table.

## M2 Dashboard MVP (done; deleted 2026-11-20)

> 2026-11-20: the dashboard, the event stream below (`.figo/events.jsonl`), and cooperative stop (`RunControl`) are all gone; pi's `/figo-paper` and `/figo-stop` replace them. What follows is the record from then.

- The technical approach copied RPent: FastAPI, SSE, plain JS. Run `figo dashboard`; once the server is listening, it opens in the default browser.
- **New Task**: PDF or idea, sketch, width and height, aspect ratio, caption and style notes, copy target, "stop after the spec", "generate the fast draft". The form has no mandatory intent questions; whatever needs asking, M2.1 asks in the terminal.
- **Live Run**: the agent's text and tool calls (reasoning collapsed by default, expandable), the current render (switchable to an object-ID overlay), the gate checklist updating live by class (failures list the object name and the amount), the version timeline (click any version to see its render), the phase and cost of each session, a stop button.
- **Results**: fast draft and final version side by side, the final report, accept or reject, download SVG/PDF/PNG, copy into the paper project. The PPTX button only appears in M7.
- **History**: every pack, still viewable after a dashboard restart.
- **Event stream**: a run's events are written to the pack's `.figo/events.jsonl` (`seq` increases monotonically). SSE replays with `Last-Event-ID`, so a page refresh, a reconnect, and two open tabs all see the whole run and never take over from each other.
- **Stop**: cooperative. Later tool calls return `stopped`, and the pipeline raises `RunStopped` between phases; a model response already streaming runs to completion, but its changes do not land.
- **Per-object comparison** was postponed to M6, because revision runs are what give it comparison semantics.

## M2.1 Terminal clarification (done; since 2026-11-20 the questions live in pi's dialogs)

> 2026-11-20: the terminal question-and-answer loop (`DialogueAsker`) is gone; pi's dialogs (`BridgeAsker`) ask the questions, `--no-ask` takes the recommended answer (`DefaultAsker`), and scripted runs ask no one. What follows is the record from then.

- In the spec session, the agent reads the paper or idea and first asks for the requirements only you know, then writes the spec and the image prompts.
- **The shipped prompt skill** `figure/skills/intent/SKILL.md` (rewritten from grilling's round-by-round questioning method) loads as a local plugin; with `setting_sources=[]` only plugins can load skills, so it depends on no local configuration.
- **Question list**: the agent first writes the questions to `notes/questions.json` (2–4 options each, a recommended one, and `why`; `field: "aspect"` means the answer binds the spec's aspect ratio), then calls `ask_user` one question at a time.
- **Terminal dialogue**: Enter takes the recommendation, a number picks another option, any other text is a free-form answer, and `done` finishes. Each answer is written atomically to `input/brief.json`. Ctrl-C ends immediately (a thread waiting on a question is woken, so nothing hangs) and prints the `resume` command; `resume` puts the answered questions and their answers into the new spec session's prompt and asks only the unanswered ones; Ctrl-D equals `done`.
- **Non-interactive**: with no terminal, omitting `--no-ask` is an error and exit; with it, default answers are used and the report notes "the user did not take part in clarification". codex and dsh have no dialogue channel, so they can only use defaults.
- **Settled answers**: once you have chosen the aspect ratio, `submit_spec` rejects a spec that disagrees; changing an answer has to go through `resume`, which re-validates, re-freezes, and invalidates the old fast draft.
- **Report**: a new "Questions" section lists each question, its answer, and whether the recommended value was taken.

## M3 Input (partly done)

The main line is LaTeX projects: hand it a folder, a `.zip`, a `.tar.gz`, or a single `.tex`, and the harness reads the same material as from a PDF, except the math stays in its original LaTeX, the captions are the authors' own, and each figure is its own file rather than a region on a page. arXiv download is not the main line and is deferred (see below).

**Done** (`tex_project.py`, `latex.py`, `authors.py`, `figures.py`, `latex_pack.py`, `inputs.py` under `sources/`):

- **Finding the main file**: honors `toplevel` in arXiv's `00README.json`; otherwise finds the file that contains `\begin{document}` and that no other file `\input`s, preferring names like main, paper, ms, manuscript, article, and finally taking the largest.
- **Expanding text**: strips comments, `comment` environments, and `\iffalse` blocks (a commented-out `\input` is not followed); replaces `\input`, `\include`, and `\subfile` with the file's content, reading only files inside the project directory (`../` and links pointing outside are never read); expands the authors' own `\newcommand`, `\def`, and `\DeclareMathOperator` (reading `.sty` files in the project too) in both text and math, with a size cap on expansion.
- **Turning it into material**: parsed with pylatexenc and split into sections at `\section`; math is kept as `$...$` and `$$...$$` (formulas in spec labels are copied from here); `\ref` becomes the number the reader sees, `\cite` keeps its key, footnotes are dropped; figures, tables, and algorithms become one line, `[Figure N: caption]`, with subfigure captions merged into the main one; lists and `\paragraph` are kept. A section that will not parse keeps its raw LaTeX and does not take down the rest of the paper.
- **Figures**: each `figure` records its number, caption, label, image file, and section; the file is found the way TeX looks for it (PDF before raster, honoring `\graphicspath`) and rendered to `extracted/figures/figNN.png` (a PDF rendered to a long side of about 2400 px, but at no less than 150 DPI and no longer than 4000 px; a raster image's transparent background is filled white and oversized ones are scaled down). `paper_outline` lists every figure's caption and file, and the agent views them with `view_image`. EPS needs Ghostscript and is not rendered; the reason is recorded under `missing` in `pack.json`.
- **Masked runs** (`--mask`): the paper's figure files stay out of the pack, with only their captions kept. A LaTeX project has no PDF of its own and cannot be masked, so LaTeX projects do not accept `--mask` or `--sketch-figure`.
- **Authors and affiliations**: only two styles are read (Springer llncs and ECCV's `\inst` plus `\institute`, and NeurIPS-style `\And` blocks); placeholder authors left in the template ("First Author", "Springer Heidelberg") are dropped wholesale; anything unreadable comes out empty.
- **Input detection**: an existing path always wins, so a folder named `2605.11987` is a folder; only something that is not a path and looks like an arXiv ID goes to arXiv. Both the command line and `/figo-paper` in pi accept LaTeX projects.
- **The LaTeX sources of the three starter papers** (RS-GNN, GL-LFGNN, NoPA) run offline: 1–3 seconds each, every figure rendered, authors read per the rules, and the placeholder authors wrapped in `\begin{comment}` in GL-LFGNN were not read. NoPA has 9 figures and its pack is about 16 MB.

**Code exists, but deferred: arXiv download** (`arxiv.py`, `acquire.py`). What works: recognizing IDs and links (versioned `v2` ones, old-style `hep-th/9901001`); fetching metadata, the PDF, and the source; a 3-second gap between requests; waiting as long as arXiv asks when it says it is busy (429, 503); caching by versioned ID under `cache/arxiv/`, so the same version never hits the network again (an unversioned ID asks for the current version each time, which is how a new version gets noticed); source archives are untrusted input, so unpacking rejects absolute paths, `..`, and links pointing outside, and caps the file count and size; with no source (a PDF-only submission) or a source whose body cannot be read, it falls back to the PDF's text and says so in `pack.json` and the report. The problem is the network: this machine reaches the internet through a local proxy, and the proxy randomly drops TLS handshakes. Two of the three papers downloaded and built their packs; the third's source failed 4 attempts in a row (retries included). The client retries an interrupted connection 3 times, then fails with an error that explains why, leaving no half-built pack. When that happens, the way out is to download the source archive yourself and hand the `.tar.gz` or the unpacked folder to `figo new`. This part is neither continued nor deleted for now.

**Not done** (the other half of M3; it needs a design first):

- **Embedding the paper's figures into the method figure**: the agent can see the files under `extracted/figures/` now, and technically can reference them by relative path in the SVG (rendering and export are both relative to the pack), but I have not tried it and the prompts do not encourage it; there is no tool to crop a region out of one (say, the photos in NoPA's framework figure), and no provenance record for "embedded images are listed in the report", which design §6 requires.
- **Precise cropping when only a PDF is available**: detecting image regions in the PDF, matching captions, and cropping at high DPI are not done; PDF input is still M1's whole-page rendering.
- **EPS falling back to cropping from the PDF**: for now only the reason is recorded.
- **The third family of author templates** (IEEE's `\IEEEauthorblockN`, ICML's `\icmlauthor`, `\affil`): not read, so the result is empty.
- **M3's real-model demo**: not run.

## M3.5 Blueprint reconstruction (in progress)

Settled on 2026-11-16 after 4 rounds of discussion (design §1, §5, §8, §10). Goal: a good-looking generated image serves as the blueprint, the SVG reconstructs it as losslessly and automatically as possible, and the gate catches crossings.

- **Rename**: the representation contract's `data-ph-*` all became `ph-*` (code, prompts, guides, examples, and tests together).
- **Image client**: multi-model configuration in `[[image.models]]`; gpt-image gets a legal size computed from the spec's aspect ratio (a multiple of 16, no wider than 3 : 1, about 2K), Gemini gets the closest ratio bucket at 2K; candidates = models × directions, at most 6.
- **Candidates**: one `image_prompts` entry per direction in the spec; the full prompt sent is saved as `blueprint/candidates/<name>.txt`; a failure is retried once, and if that fails too the run stops.
- **Screening and picking**: RapidOCR compares the labels; pick in the terminal or the dashboard, or write feedback for an image edit; with no one to ask, the recommendation wins.
- **Scene graph**: `layout.json` (blueprint pixel coordinates), `preview_layout` to check it as an overlay, `submit_layout` to validate and then freeze it.
- **Measuring and compiling**: measure fill, stroke, corner radius, font size, text color, and edge color and width from pixels; compile the first `figure.svg`; illustrations are cropped by frame to PNGs under `assets/`, and the cropped region must contain no text.
- **Observations**: every version carries a "blueprint | render" side-by-side image.
- **Checks**: new errors for an edge through a node, an edge through text, and an edge label on a line; warnings for edge crossings, repeatedly entering and leaving a group, and deviation from the layout; removed "fills 90% of the canvas".
- **Delivery**: the report lists the candidates, the screening, the pick and its feedback, and the prompt files; the dashboard can pick images.

**Status (2026-11-16)**: the code and offline tests for all of the above are done (320 unit tests pass).

- Measured: the relay's `gpt-image-2.5-flare` accepts 2560×1024 and returns an image at exactly that size. The local proxy drops TLS, so this needs a direct connection.
- Measuring accuracy was checked against the demo blueprint (it is `v2.svg` rendered at 2×, so the true values are known):
  - text font size is off by no more than 8%;
  - stroke widths, dashes, colors, and corner radii are all within 1–2 pixels;
  - the compiled first SVG passes the gate directly, with 0 warnings.
- When picking, besides the candidates there is an option to "redraw the recommended one with the original prompt"; it works even when there is only one candidate.
- Offline demo: `python examples/scripts/figure_demo/offline_demo.py`.

**Real run (2026-11-16, QSRC's idea, 3:1, `--no-ask`)**: the gate passed with 0 errors and 3 warnings (one edge crossing, plus deviation from the blueprint).

- Time and cost: spec session 117 s, $0.33; reconstruction session 911 s, $3.76; 1 image generated (2784×928, 40 s). The relay rejected the first image request because "the prompt mentions a reference image"; the retry succeeded.
- The blueprint was good, but the text was too small: 48 of its 50 text lines printed below 6 pt.
- The compiled first version had 32 errors, and the agent rewrote the whole figure following the blueprint's layout. Three causes:
  - once raised to 6 pt the text no longer fit its boxes;
  - the compiler also drew relation labels the blueprint did not have;
  - an arrow crossing a photo was measured as a thick line.
- The final version was faithful to the blueprint: the photos were cropped from the blueprint and all 8 formulas were laid out as vectors.
- The first `finish` was rejected by the export check: a shadow filter the agent added turned the PDF into a bitmap.
- Fixed:
  - the prompt gained legibility constraints, and screening reports lines whose text is too small;
  - relation labels are compiled only when the blueprint has them;
  - an anomalous measured line width falls back to the median;
  - the guide forbids filters and patterns.
- No real run has happened since these fixes.

**After that (same day)**:

- image prompts first changed to say no less than the quoted original (`submit_spec` checks against the quoted text), then reverted to a fixed harness system prompt plus an agent-distilled user prompt;
- two product skills added: `image-prompt` (spec session) and `trace-blueprint` (reconstruction session), loaded per session;
- two development skills added: `/figure-brief` (works out the requirements with you and writes the brief that `figo new` takes) and `/run-figure` (runs one real run and reports it).

**After that (2026-11-17)**:

- After the fixes, one real run used Gemini nano-banana 2.1 (`20261116-qsrc-ee-nb21`), and the gate **failed**; what was delivered was the compiled first version, with 52 errors.
  - The spec fixed 3:1, and Gemini draws no wider than 21:9 (3168×1344), so the blueprint's horizontal and vertical scales differed by 27% and the compiled text and shapes were all distorted.
  - The agent decided to rewrite the whole figure and spent 13 minutes laying out formulas; halfway through, the Claude API stream dropped, the session ended, and the whole rewrite was lost.
- Fixed: an aspect ratio can only be one the image model can draw. `[image] aspect` in `config.toml` sets it directly, `[image] aspects` lists the options (with Gemini configured, all of its buckets by default), and with neither set, clarification offers them as choices.
- Fixed: font sizes measured too large. OCR boxes often swallow the line above, the frame, an icon, or a subscript box, and measuring by ink height gave 45–115 px for body text of the same size. Each line is now estimated by height and by width (an Arial width table) and the smaller wins; formula lines and short lines do not take part. Recompiling the nb21 blueprint tightened node font sizes from 44–88 px to 37–42 px.
- Fixed: a dropped stream lost the whole session.
  - Cause: after laying out 22 formulas (179 KB of fragments in all), the agent tried to write the whole figure and every fragment in one response. That response streamed for 15 minutes and the relay cut it off three times; Claude Code retried twice on its own, then gave up and ended the session.
  - First layer: when Claude Code gives up on a dropped stream, the harness sends one more message in the same session (at most 2), saying the previous reply was lost, the files are as of the last successful call, and to continue in smaller steps. The context, files, and versions all survive.
  - Second layer: `render_formula` (returns a fragment for the agent to paste itself) became `place_formulas`, which lays out a batch of formulas in one call and writes them straight into the element named by `into` in `figure.svg`; placing a batch in the same element again moves them. The agent no longer hand-copies fragments, and its replies no longer grow long enough to be cut off.
- Fixed: too many formulas in the spec. nb21's spec had 23 formulas (13 on components, 9 on arrows, 6 full equations), each a hard requirement for the gate; laying them out took 13 minutes and contradicted the image prompt's distillation rule to use few formulas. The spec prompt, `intent`, and `image-prompt` now keep only the key symbols a reader must recognize, at most one or two full equations, and rarely a formula on an arrow, and list every kept formula one by one in the summary. As you chose, this is guidance only; `submit_spec` adds no cap on the number.
- Fixed: when the spec is frozen and unchanged and a blueprint has been chosen, `resume` no longer needs a terminal (there is nothing to ask); a changed spec invalidates the blueprint and still needs a new pick, so it still needs a terminal or `--no-ask`.
- 2026-11-17 also tidied the skills: prompts state only the task, the tools, and the rules the harness checks; how to work goes into the skill, and each rule is written once; backends that cannot load skills natively get the skill body appended to the system prompt.

**Not done**:

- Removing illustration backgrounds: changed on 2026-11-20 to clearing by edge color instead of rembg (see design.md §10).
- Measuring gradients and shadows from pixels.
- Testing Gemini through the relay: there is no Gemini key.
- Style reference images as image-model input: waiting on M4's reference images and favorites.

## M4 Style (in progress)

Reworked on 2026-11-17 around the blueprint paradigm (design §9, §11): the image model decides how the figure looks, so style acts on the generated image; the SVG still reconstructs the blueprint, and the "SVG presets" of the original plan are no longer needed.

- **This run's reference images**: `--ref <file>` on the command line (repeatable; PNG, JPG, or `paper.pdf#3` for page 3 of a PDF). Stored in the pack's `references/`. The reference images go to the image model as input images, and the spec session's agent also writes a style analysis to `notes/style.md` that is distilled into the image prompt; it learns the style only, never the content.
- **Favorites** `preferences/`: images you have saved, plus a `preferences.md` recording long-term preferences. `figo favorite <pack> [candidate name]` saves one. `preferences.md` goes into every image prompt; with no reference images this run, the saved images stand in for them.
- **Built-in style library**: 6–8 named styles chosen by hand, each a snippet of image prompt plus a sample image, picked with `--style-preset <name>` or in New Task. The list is written as a draft for now; the names and their points await your approval, and the sample images are generated after that.
- **Priority**: this run's reference images > saved images > the chosen built-in style > the default look of the image system prompt; `preferences.md` and `--style` always stack on top. At most 3 reference images go to the model per run. (Since 2026-12-16 the default look comes whenever no picture sets the look; see design.md §10.)
- **Visual review**: when the drawing agent has passed the gate and wants to finish, a Claude reviewer with a fresh context sees only the render and the spec (not the blueprint), lists semantic and aesthetic problems, and sends it back; the agent answers each one with `answer_review`, saying what it changed or why not, and the result still has to pass the gate. At most 5 rounds, not counted in the gate; the report lists every comment and how it was handled.
- The vector icon library moved to M5.

**Text and richness (2026-11-17)**: one real run passed the gate, but the text was too small and too light, and the figure was too sparse.

- Font sizes about 20% too small: Gemini's typeface is narrower than Arial (width estimates run 0.80–0.86 of height estimates), so the width always won when taking the smaller value. Each blueprint now calibrates a width coefficient first (design §10).
- Too light: the guide demanded regular weight throughout, but the blueprint used medium or bold. Weight is now measured from stroke thickness.
- SVG text switched throughout to TeX Gyre Termes, embedded in the pack; converted to TrueType, it is a subset TrueType font in the PDF rather than Type 3 ([fonts.md](fonts.md)). The formula default font set changed to `tex-gyre-termes` to match.
- Richness: the image system prompt changed from "distill, few and large" to "less text, more drawing", asking for illustrations and small data plots, multiple panels, zoom-ins, and layering; 2 directions by default (multi-panel, main flow plus illustrations); `trace-blueprint` requires cropping every textured or pictorial region into an illustration and rebuilding panels and illustrations with groups.
- Not yet run for real: a rerun under the new prompts.

**Fidelity (2026-11-18)**: the QSRC-EE real run passed the gate, but the result was far from the blueprint: the compiled first version was already misplaced. Three causes, all fixed with general measures (design §7, §8, §10):

- The spec was frozen before the blueprint and their structures did not line up (the blueprint also drew a stage-overview frame and zoom-ins, and its group membership disagreed with the spec), so the agent moved components onto the wrong objects in the blueprint. The spec now freezes content only; structure (membership, `zooms`, `extras`) comes from the layout; the parts of a zoom-in are equivalent to the module it zooms at the connecting ends.
- Crops could not contain text, so complex structures (scatter plots, layer blocks) could only be drawn by hand. Crops may now contain text: spec text is painted out automatically and written back as SVG; `place_crop` handles it during refinement.
- Shapes were only rectangles, rounded rectangles, ellipses, and diamonds. Automatic fitting is now the default, irregular outlines are traced as polygons, and edges can be curves.
- A new region-comparison warning points out the region that differs most from the blueprint.
- Real rerun (same c2 blueprint): the gate passed, 0 errors and 5 warnings; the structure matches the blueprint, crops went from 4 to 17, and 6 boxes got traced outlines; drawing took 1019 s and $2.89 (1771 s and $3.80 before), and revisions dropped from 47 to 21. Two things were fixed afterwards: illustrations that have no title in the blueprint no longer get one, and a dashed leader line connects a zoom-in to its module.

**Arrows, layers, and slimming down (2026-11-18)**: arrows are no longer only horizontal and vertical but follow the blueprint; a relation the blueprint expresses by position can be marked `implied` instead of getting a drawn line; arrows and spec text inside crops are inpainted away, images go under arrows and arrows under text, and all text moves into the text layer (`ph-owner`); images act as obstacles; gradients and shadows are measured from pixels; components can have no frame. Removed 5 editing tools that 17 real runs never used (`add_node`, `connect`, `move_objects`, `set_text`, `delete_objects`), taking the draw session from 23 tools to 18. Verified by recompiling an old layout; not yet run for real under the new prompts.

**Framework (2026-11-17)**: reference images, favorites, built-in styles (draft list), assembling the style inputs, the review stop protocol, and `answer_review` are all wired up and covered by offline tests; the real Claude review call, the dashboard's favorite button and reference upload, and the sample images have not been run for real (the dashboard was deleted on 2026-11-20, and pi's current model now does the review).

## M5 Local assets (framework done)

Settled on 2026-11-17 (design §10): illustrations in the blueprint are still cropped from it; what the blueprint lacks or crops badly, the drawing agent supplies on demand with tools.

- **Vector icons**: `find_icons`, `place_icon`. Since 2026-11-21 a run uses the curated in-repo library `icons/` (90 concepts common in AI method figures, 253 hand-picked icons), chosen from the full library (`figo icons build`, 10 sets of about 36,000, cleaned and then accepted by the browser); `find_icons` returns a numbered contact sheet for the agent to look at while picking (design §10).
- **Generated images**: `generate_asset`. gpt-image is asked for a transparent background; other models' white backgrounds are cut away from the edges; text found by OCR means rejection; blank margins are trimmed.
- **Provenance**: `assets/provenance.json`, listed in the report; the gate requires every `<image>` to be a crop of the blueprint, an original figure from the paper, or a recorded generated image.
- The code is in `figo/assets/` (icons, background removal, generation, provenance, independent of the figure task) and `vector/asset_tools.py` (the three tools). Offline tests cover: background removal, icon cleaning and id scoping, library acceptance (gradients kept, lost styles rejected), search ranking, Iconify source parsing, rejection on text, tool placement and recording, and the gate.
- **Never run for real**: whether gpt-image on the relay honors `background: "transparent"`; how well generated images turn out.

## M10 Editing an image from an image (planned)

Settled on 2026-11-24, see [edit.md](edit.md). Two stages, one entry point, `/figo-edit`:

- **Revise stage (first)**: the agent turns the request into a plan; once you confirm, gpt-image edits the image, and only the plan's regions are pasted back and registered; the gate checks offset (small offsets are shifted back; only more than 2% of the long side fails), text, and the vision model's judgment, and a failure is redrawn at most 2 times; each edit is a version.
- **Reconstruct stage**: the original serves as the blueprint; tools extract and freeze a target list, and comparison tools report each element's difference; the gate checks text recall, element positions (2%), and that nothing is missing.

## Growing the exemplar library (planned)

Settled on 2026-11-24: grow the exemplar library with new papers from 2026's top conferences.

- A friend lists arXiv IDs; `figo library import` adds a source and takes method figures and captions from the LaTeX source; papers without source are skipped for now.
- A model applies structure and topic labels and writes a style analysis, then a person marks each figure keep or drop, and `figo library prune` deletes the ones not kept.
- The workflow is written up as the pi skill `.agents/skills/add-exemplars/`.

## M6 Revisions and variants

- **Revisions**: write change notes, optionally editing the spec at the same time, then continue from the latest version. Objects the notes do not mention get a hold check; you can go back to any version. Since 2026-11-24 this is carried by M10's revise stage ([edit.md](edit.md)): the delivered figure is rendered to PNG and then edited locally per the notes.
- **Variants**: generate 1–3 in parallel and compare them side by side; the chosen one becomes the delivered figure and can be added to favorites in one click.

## M7 PPTX

- The draw.io export came first (2026-11-24, [drawio.md](drawio.md)): semantic mapping, geometry measured in the browser, and a comparison check with the official viewer; PPTX can follow the same structure.

- Export with python-pptx: nodes become shapes, edges become connectors, text becomes text boxes, images are embedded as they are.
- **Verification**:
  - first check that the structure corresponds;
  - then render the PPTX to images with LibreOffice (installed in the Docker image, design §15) and compare pixel by pixel with the SVG's render, logging a warning when the difference passes a threshold; without LibreOffice, skip and say so in the report.

## M11 Posters (planned, unscheduled)

Design in [design.md](design.md) §21.

- **Port Reel**: move `slack`, `polish`, `preflight`, `compose_poster`, `fit_logos`, and `html2pptx` into `figo/poster/`, change the interfaces, gather the thresholds into one module, and swap poppler for PyMuPDF; split `SKILL.md` into per-stage skills.
- **Cropping**: add precise cropping from page images to `figo/sources/` (a vision model sets the box, a red-box preview checks it, provenance recorded), usable for method figures too.
- **Spec and templates**: poster packs; a frozen poster spec; a first batch of 4–6 templates, each slot with a capacity contract; Reel's style and color combinations.
- **Filling and the gate**: the `measure` tool; the hard-gate checklist of §21.5; a fix budget spent without passing counts as a failure.
- **Exports**: PDF, PNG; html2pptx makes the PPTX, LibreOffice renders it for comparison and logs a warning; `Dockerfile` installs LibreOffice.
- **pi**: `/figo-poster`, with dialogs for picking a template and a style.

## Later

- Run limits: cost, time, rounds, tool calls (M1 sets none for now).

- Assets beyond method figures: teaser figures, icon sets.
- Learning preferences automatically from your past choices.
- Messaging the agent mid-run to correct course.
- Using MinerU for PDFs whose layout is especially hard.
- A Codex plugin entry point.
