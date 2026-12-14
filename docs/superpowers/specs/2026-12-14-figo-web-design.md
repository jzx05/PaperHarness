# Figo web: run the figure flow from a browser

Date: 2026-12-14. Status: design, approved approach; not built.

## Intent

The terminal is a poor place for a flow whose decisions are pictures. Picking
a blueprint candidate or a reference figure means looking at images, and pi's
picture picker only draws them in terminals that speak the iTerm2 or kitty
image protocol: Windows Terminal does not, and the user has hit it more than
once. A browser draws any picture. A web front end also makes Figo easy to
show once it is open source.

The model to feel like is DeepSeek Harness's `dsh web`: one command starts a
local server and opens the browser; the page has a chat with the run, a
session list, a trajectory view where each tool call opens to its arguments,
result and time, a right-hand sidebar with tabs, and approvals inside the
page.

## Goals

- Run the whole method-figure flow from the browser: start a figure (PDF
  upload, arXiv ID, LaTeX folder path, or a typed idea), answer every
  question, pick candidates and references by clicking pictures, type to the
  agent mid-run, stop, and resume a paused pack.
- See everything a run makes: the stage chain, each tool call, the gate's
  verdicts, cost and time, the candidates and reference sets at full size,
  every session's transcript, the pack's files, the report.
- Run the other figo commands the pi extension already exposes
  (`/figo-<group>`), with the same confirmations.

## Non-goals

- A second agent runtime. pi stays the only one; the page drives pi.
- Replacing the terminal. pi in the terminal keeps working exactly as today.
- More than one run at a time, more than one user, or access from another
  machine.
- `/figo-edit` and `/figo-poster` in the first version (see Later).
- A Chinese UI: product text is English.

## Anti-goals

- **Pipeline logic in the web layer.** If the server or the page starts
  deciding what figo does next, retrying, or judging, the design has failed:
  Python owns the pipeline and the gate, the pi extension owns the run rules,
  and the web layer only shows and relays.
- **A different flow in the browser than in the terminal.** The same pack
  must be resumable from either.
- **Anything listening beyond this machine.** No `0.0.0.0` by default, no
  page without the token.

## Constraints

- Linux first, Python ≥ 3.12, non-ASCII paths (`科研项目`).
- pi is pinned (1.10.0); the page relies only on what pi's RPC mode
  documents (`docs/rpc.md`, `rpc-commands.md`, `rpc-extension-ui.md`,
  `json.md` in pi's package).
- Optional dependencies are imported at their use sites, so `figo --help` and
  the core work without them (`poe core`). The web server is a new extra.
- Keys are never logged or sent to the page; `config.toml` and pi's
  `models.json` stay where they are.
- The checkout's `.venv` is shared with running pi sessions.

## How it works today, and what changes

```
today:    terminal ─ pi (TUI) ─ figo extension ─┬─ figo (child, JSON lines)
                                               └─ the agent's tools

web:      browser ─ figo web server ─ pi (--mode rpc) ─ figo extension ─┬─ figo
            (HTTP + SSE)     (JSON lines on pi's stdin/stdout)          └─ tools
```

The pi extension starts figo as its child and runs every rule on pi's events
(`docs/pi.md`). In RPC mode pi does all of this unchanged; it only swaps the
terminal for a JSON-lines stream on its own stdin and stdout. The e2e tests
already drive pi this way from Python (`tests/e2e_tests/test_pi_extension.py`).

What an RPC client receives:

- the session's events: assistant messages as they stream, `tool_execution_*`
  with the tool's name, arguments, result and error, turn and agent
  boundaries, queue and compaction events (`json.md`);
- the extension's entries, among them every figo note (`customType:
  "figo-note"`, with title, tone, Markdown, facts and image paths) and the
  gate's messages;
- `extension_ui_request` records: the dialogs `select`, `confirm`, `input`,
  `editor`, which block until the client answers with an
  `extension_ui_response`, and the fire-and-forget `notify`, `setStatus`,
  `setWidget`, `setTitle` (`rpc-extension-ui.md`).

What it can send: `prompt` (a message or a slash command such as
`/figo-paper <input>`), `steer`, `follow_up`, `abort`, `get_state`,
`get_messages`, `get_session_stats`, `switch_session`, and the answers to
dialogs (`rpc-commands.md`).

## Approaches

| | Approach | Trade-off |
|---|---|---|
| **A (chosen)** | A local web server drives one `pi --mode rpc` with the figo extension, and relays between it and the browser | Every rule, resume, and the stage chain come with pi unchanged; the page can only do what pi's RPC exposes, and TUI-only pieces (the picture picker, the footer, shortcuts) are drawn again in HTML |
| B | The server runs figo itself and plays the extension's role, with its own model loop | No pi process and full control, but phase isolation, the hooks on pi's file tools, context trimming and resume would be re-implemented in a second place and kept in step: the second backend the project removed on 2026-11-20 |
| C | pi's own web UI with a figo plugin | pi has no browser UI (its docs list TUI, RPC, JSON and an SDK), so this means building one for pi in general |

The user chose A.

## What the user sees

`figo web` prints a URL like `http://127.0.0.1:3090/?token=…` and opens it.

```
┌─ Figo ────────────────────────────────────────────────────────────────┐
│ Projects        │  Chat with the run                   │ Sidebar ▸     │
│ ───────────     │  ──────────────────────────────────  │ [Candidates]  │
│ ▸ 4dgt          │  ◉ spec → ○ style → ○ blueprint      │  [Trajectory] │
│ ▸ a-generalist… │  ─────────────────────────────────── │  [Pack files] │
│   ▸ fig-method  │  figo · reading the paper            │  [Report]     │
│ ▸ test_5        │  ▸ read_file paper.md   0.2s   ok    │               │
│                 │  ▸ web_search "NDT2"    1.4s   ok    │ ┌──┐┌──┐┌──┐  │
│ + New figure    │  ◆ Which layout should it take?      │ │c1││c2││c3│  │
│                 │    ( ) two rows  (•) main flow …     │ └──┘└──┘└──┘  │
│                 │    [Answer]  [Take recommendation]   │ (full size on │
│                 │  ↳ main flow with an inset           │  click)       │
│                 │  ─────────────────────────────────── │               │
│ manual ⇄ auto   │  [ Type to the agent… ]   [Stop]     │ $0.42 · 6:12  │
└────────────────────────────────────────────────────────────────────────┘
```

**Left: projects.** Every project and figure pack under `packs/paper/`, with
its state (running, waiting for you, paused, blueprint ready, failed). A
running or waiting pack is marked. "New figure" opens a form: drop a PDF,
type an arXiv ID or URL, give a path to a LaTeX folder, or type an idea; the
optional fields `figo new` already takes (aspect, sketch, reference images,
style note) are folded under "More". Clicking a paused pack resumes it, which
sends `/figo-paper <pack>` exactly as the terminal does, so it also switches
back to the pack's own pi session.

**Middle: the run as a chat.**
- The stage chain on top, drawn from figo's `plan` and `stage` events, with
  the same marks as the terminal strip (`◉` working, `◆` waiting for you,
  `■` stopping, `○` ahead).
- The agent's replies as they stream.
- Each tool call as one collapsed line: name, a short summary of the
  arguments, time, ok or error. It opens to the full arguments and result.
- figo's notes in their tone, with their facts as a label/value list and
  their pictures as images.
- A question as a form: its text, the why, the options (the recommended one
  marked), a text box when the question takes text, "Take the
  recommendation" for the rest. The answer leaves a `↳` line, as in the
  terminal.
- The input box types to the agent while it works (pi's `steer`), or between
  turns (`prompt`). Stop asks first, then ends the run as `/figo-stop` does.

**Right: the sidebar, with tabs.**
- **Candidates**: the current pack's blueprint candidates and each
  direction's reference set, at full size on click, each with its model, its
  prompt file, and its OCR screening. When figo asks for a pick, the
  question is answered here, by clicking a picture.
- **Trajectory**: every session of the pack (`.figo/runs/<stamp>-<phase>/`):
  its system and user prompts, its tools, and its transcript as a list of
  calls filterable by tool and by error.
- **Pack files**: the pack's tree; text files shown, images previewed,
  anything else offered as a download.
- **Report**: the pack's `report.md`, rendered.

**Bottom left:** manual/auto mode (the same switch as `/figo-mode`), the
run's cost, its elapsed time.

**Commands.** A command menu lists the groups `figo commands` returns, as
the extension's `/figo-<group>` does, with the same arguments, choices and
confirmations.

## How it is built

### Process and lifecycle

- `figo web [--port N] [--no-open] [--host 127.0.0.1]` starts the server, then
  one `pi --mode rpc` with the figo extension (`-e pi/`), in the checkout, as
  the server's child. When pi exits, the server restarts it once and tells
  the page; when the server exits, pi is stopped.
- One pi, one run at a time, as in the terminal. "New figure" while a run is
  going is refused with the reason, the way the extension's `BUSY` notice is.
- The server holds the relay's state only: the open dialog (if any), the
  last few hundred events for a page that reconnects, and the pi process. The
  pack on disk stays the record of the run.

### Server

- A Python module `figo/web/` with one job per file: `server.py` (routes),
  `pi.py` (the pi RPC process: send a command, read events, answer a
  dialog), and the page's static files in `figo/web/static/`, shipped as
  package data.
- Routes:
  - `GET /` the page; `GET /events` one Server-Sent Events stream of pi's
    events, extension entries and UI requests, as they come;
  - `POST /prompt`, `/steer`, `/abort`, `/answer` (a dialog's response),
    `/mode`;
  - `GET /packs` the project list (`figo choices pack`, or reading `packs/`
    with figo's own `Pack`), `GET /packs/<id>/runs` and `/runs/<run>` the
    trajectory, `GET /packs/<id>/files/<path>` a file of the pack;
  - `POST /upload` saves a PDF or images into a temporary input folder for
    "New figure".
- Files are served only from inside the packs folder and the upload folder,
  resolved and checked against those roots, so `..` and symlinks cannot leave
  them.
- Every request carries the session token (the URL's `token`, then a
  cookie); the server binds `127.0.0.1` unless `--host` says otherwise.

### Page

- Plain HTML, CSS and JavaScript in `figo/web/static/`, with no build step,
  following RPent's dashboard (FastAPI, SSE, plain JS). Markdown is rendered
  by one small vendored library listed in `NOTICE`.
- The page keeps no state of its own that the server does not have: on
  reload it reads `/packs`, the open dialog, and the recent events, then
  follows `/events`.

### Dialogs, and the one change to the extension

pi forwards `select`, `confirm`, `input` and `editor` to the client. A plain
select loses what the page needs to draw a figo question well: the images,
the why, the recommended option, whether text is allowed. Those are already
in the figo note the extension writes before the dialog (`ui.ts`, `dialog`):
in RPC mode a question with pictures writes a "Candidates" note with their
paths, and the question's body goes into a note too.

So the page draws a question from the note that precedes its dialog, and
answers the dialog with the option's text, which is what `select` expects.
The extension needs one small change so the page does not have to guess
which note belongs to which dialog: the question note carries the question's
`id`, `options`, `recommended`, `images`, `why` and `reply`, and the dialog's
title starts with the same `id`. This is a protocol addition on the
extension side; the extension's own tests and `docs/pi.md` change with it.

### What stays the same

figo, the extension's rules, resume, the stage chain, the gate, and every
file in a pack. The terminal flow is unaffected.

## Dependencies

A new extra, `web = ["fastapi", "uvicorn"]`, included in `all`. FastAPI and
uvicorn are MIT and BSD-3-Clause. The vendored Markdown renderer is listed in
`NOTICE`.

## Testing

- Unit: the relay against a fake pi (a script that speaks pi's RPC records):
  events reach `/events`, a dialog is answered, a file request outside the
  packs folder is refused, a request without the token is refused.
- e2e: the real pi in RPC mode with the scripted model
  (`tests/fixtures/pi_scripted_model.ts`), through the server: start a
  figure, answer a question, see the notes and the stage chain.
- The page: a Playwright test that opens it against the fake pi, answers a
  picture question by clicking, and checks the `↳` line.

## Docs

`docs/design.md` §14 and §19 (both languages) record the decision reversed:
the web front end returns as a second front end that drives pi, not as a
second runtime. A new `docs/web.md` (and `.zh-CN.md`) describes the page;
the READMEs gain `figo web` in Quick start.

## Later

- `/figo-edit` and `/figo-poster` in the page, once the paper flow works.
- Comparing two packs' candidates side by side.

## Left to the builder

- The exact SSE event shapes and the page's internal structure.
- How tool-call arguments are summarized on the collapsed line.
- The port default (3090 suggested, to sit beside dsh's 3080).
- Styling, within: one light and one dark theme, readable at a laptop width,
  pictures never cropped.
