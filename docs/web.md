# Figo in the browser (`figo web`)

`figo web` runs figure tasks from a browser page instead of pi's terminal.
It is the same run: a local server starts one `pi --mode rpc` with figo's
extension and relays between it and the page, so every rule, question,
resume and stop is the extension's own. The page only draws what pi sends
and sends back what you type and pick.

## Start it

```bash
pip install 'figo[all]'      # or: uv sync --all-extras (web is in all)
figo web                     # prints the URL and opens it
figo web --port 3100 --no-open
```

It runs from a figo checkout (it needs `pi/figo/index.ts`) with pi on
`PATH`; otherwise it exits with code 2 and says which is missing. Ctrl+C
stops the server and the pi behind it.

The printed URL carries a token (`?token=...`). The first request sets it as
an HttpOnly cookie, and every route refuses a request without it. The server
binds to `127.0.0.1` unless `--host` says otherwise; with another host, anyone
who can reach the port still needs the token.

## The page

The page wears a sunrise: soft peach, coral and butter light drifts slowly
behind milky panels, and one orange accent marks what is live. Pictures
always sit on white sheets. It follows the system's light or dark setting
(dark is the same light before dawn, over deep plum), and with reduced
motion set, nothing moves. Motion is quick and shared: 150 to 300 ms on one
curve, transform and opacity only.

- **Left: figures.** Every paper project under `packs/paper/`, every edit
  pack under `packs/edit/`, and every poster pack under `packs/poster/`,
  newest first, with its state (an edit pack's last round, a poster pack's
  fill and template). *New figure* switches between three tasks. *Figure*
  takes a dropped PDF or LaTeX archive, an arXiv ID, URL or path, or an idea
  typed into the box (saved as `idea.md` in a folder named after its first
  words, which names the pack), plus the aspect and a style line, and sends
  `/figo-paper <input> [--aspect ...] [--style ...]`. *Edit* takes a PNG or
  JPEG and sends `/figo-edit <image>`; *Poster* takes a paper and sends
  `/figo-poster <paper>`. Neither shows the idea box or the figure's
  options, and the server refuses them for those tasks rather than dropping
  them. While a task runs a new one is refused. *Continue this figure* sends `/figo-paper <figure folder>`
  (or `/figo-edit` / `/figo-poster` for those packs), and the extension asks
  whether to continue the pack.
- **Middle, on top: the drafting table.** While a figure task runs, the
  run's stages on a timeline (done with their time, the current one marked
  and timed, the rest ahead; the current stage's mark says whose move it is:
  a pulsing orange dot while figo works, a violet ring with *Your turn*
  while it waits for an answer, an amber ring while the run stops), what
  happens now under the current stage, and
  the run's time and cost; beside them the newest picture of the stage as a
  sheet, with the stage's other pictures in a strip under it: the paper's
  pages, the figures the agent opened while researching and then the brief
  as it is written, each direction's exemplars, the picked references, then
  one slot per candidate (hatched while drawn, *retrying* after a failed
  try, *failed* with its error and a cross once no try is left). Hovering a
  thumbnail shows it on the sheet; clicking it makes the sheet grow out of
  the thumbnail; clicking the sheet opens it full size, growing out of the
  sheet (every picture on the page opens full size from where it was
  clicked). A question
  with pictures is asked here: clicking a thumbnail answers with it, and the
  extension's own options ("Type an answer…", "Done: take the
  recommendations…") and *Skip* are buttons under the strip. An edit's run
  shows its kept versions, each round's planned regions and pasted-back
  attempts, then each reconstruction's target, revision renders, and export;
  a poster's shows its brief, the posters it looked at, the template
  candidates, and each revision's poster render. With no run, the board is
  one line naming the figure worked on last.
- **Middle: the run.** The agent's replies as they stream, each tool call as
  one line (name, arguments, time, ok or error) that opens to the full
  arguments and result, and figo's notes in their tone. Consecutive tool
  calls fold into one line ("3 tool calls", their time, ok or error) that
  stays open while a call runs and folds when the agent next speaks;
  opening or closing it by hand keeps it that way. A question without
  pictures is a form above the input box; *Skip* cancels. Typing `/` in the
  input box (or pressing `/` anywhere outside a text field, or Ctrl+K / ⌘K)
  opens the command menu: every command pi can run (figo's commands, prompt
  templates, skills) with its description, filtered as you type. With
  nothing typed, the last three commands sent come first as *Recent*
  (remembered in this browser only). `↑`/`↓`
  move, `Tab` completes the name, `Enter` completes it or runs a command
  typed in full, `Esc` closes. A figo command sent without arguments asks
  for them in dialogs. Two of pi's own commands are there too: `/new` starts
  a new session (asking first while a figure task runs; the task stops, its
  pack is kept) and clears the transcript, and `/compact [instructions]`
  summarizes the conversation. The input box steers
  the agent while it works and prompts it between turns. *Stop* asks first,
  then sends `/figo-stop`; the pack is kept.
- **Right: the selected figure.** *Candidates*: the blueprint candidates and
  each direction's reference set (an edit pack's versions, a poster pack's
  latest template previews), the chosen ones marked, full size on click.
  *Trajectory*: each agent session in `.figo/runs/`, with its prompts, tools
  and calls, filterable by tool and by error. *Pack files*: the pack's tree;
  text is shown, pictures previewed, anything else downloaded. *Report*:
  `report.md`.
- **Top and bottom.** The run's status line (step, time, cost), the model pi
  uses, whether pi is running, and the manual/auto switch (`/figo-mode`).
  Pick the model before starting a figure: pi in RPC mode has no picker of
  its own, and when the default in pi's `settings.json` does not name one of
  its models exactly, pi falls back to a model you may have no access to
  (the run then waits on a model that keeps refusing). The menu lists pi's
  models (`get_available_models`) and switches with `set_model`. Toasts
  stack in the corner, newest in front with two more peeking out behind;
  hovering the stack fans it out and holds every toast until the pointer
  leaves.

## How it is built

| Part | File |
| --- | --- |
| Where the checkout, packs, uploads and pi's sessions are | `figo/web/settings.py` |
| pi as a child: the argv, JSONL in and out (split only on `\n`) | `figo/web/rpc.py` |
| The relay: the open dialog, pairing a question's notes with its dialog, the history, fan-out | `figo/web/relay.py` |
| Reading packs: projects, candidates, runs, files, report, a running stage's pictures | `figo/web/packs.py` |
| The routes, the token, the event stream, the commands and pi's built-ins | `figo/web/server.py` |
| The page (no build step; `marked` 12.0.2 vendored, MIT) | `figo/web/static/` |
| The command | `figo/cli/groups/web.py` |

- **pi.** `pi --mode rpc -ne -e <checkout>/pi --session-dir
  <home>/.pi-web-sessions --approve`, in the checkout. `-ne` keeps pi's own
  extension discovery out: a pi that already has figo's package installed
  would load figo twice and refuse to start. The sessions are kept apart from
  the terminal's, and pi's stderr goes to `pi-stderr.log` beside them. If pi
  exits, the relay drops the open question and restarts it once; after a
  second exit the page shows that pi stopped and commands get HTTP 503.
- **Questions.** In RPC mode the extension writes a question as notes (its
  body, then a "Candidates" or "Picture" note with the image paths) followed
  by a `select`. The relay holds the notes and attaches them to the dialog
  that follows, so a page opened mid-question still shows the pictures. A
  dialog is answered once; a second answer (a double click, another tab)
  gets HTTP 409.
- **The event stream.** `/api/events` sends the whole state first (open
  dialog, history, status lines, widgets, pi), then each new item. Streaming
  deltas, status lines and widgets are sent live but not kept in the history
  of 500 items: `message_end` and `tool_execution_end` hold the whole content,
  the state holds the latest status and widget, and the run's status line
  ticks every second, which would push the notes out of the history within
  minutes. A page that reconnects redraws from the state.
- **Progress.** In RPC mode the extension sends a figure task's progress
  as one JSON snapshot, the only line of the widget `figo-progress`
  (`pi/figo/progress.ts`; version `v: 1`), at most every 250 ms, and clears
  it when the task ends. It is a view of figo's own events: the stages and
  their times, the live line, the clock and cost, every candidate's state,
  the picked references and the chosen blueprint. The relay keeps it in the
  state like any widget and drops it if pi exits, so a page opened or
  reloaded mid-run draws the same board. The page reads no stage from the
  files; it asks `GET /api/progress/assets?pack=&stage=` for the pictures a
  stage made so far (on entering a stage, and every 3 s during `prepare`,
  `spec` and `style`), and a pack outside `packs/paper/<project>/figures/`
  (an edit or poster pack) gets an empty answer. A snapshot the page cannot
  read (not JSON, another version) leaves the board collapsed.
- **Commands.** `GET /api/commands` answers pi's `get_commands` (extension
  commands, prompt templates, skills) plus `/new` and `/compact`. pi runs
  those two in RPC mode only as the commands `new_session` and `compact`, so
  `POST /api/prompt` routes them there; sent as a prompt they would reach the
  model as plain text. After a new session the relay drops its history and
  tells the pages (`{"kind": "session"}`); a session an extension keeps
  (`cancelled`) keeps it too. pi's other built-ins (`/settings`, `/reload`,
  ...) do nothing in RPC mode and are not listed.
- **Files.** Pack files are served only from inside the figure's pack, and a
  note's pictures only from `packs/` or the uploads, after resolving the path;
  symlinks are refused. Uploads keep a cleaned copy of their name (figo names
  the pack after it) in a folder of their own under `cache/web-uploads/`.
