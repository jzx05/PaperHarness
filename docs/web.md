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

- **Left: figures.** Every project and figure pack under `packs/paper/`,
  newest first, with its state. *New figure* takes a dropped PDF or LaTeX
  archive, an arXiv ID, URL or path, or an idea typed into the box (saved as
  `idea.md` in a folder named after its first words, which names the pack),
  plus the aspect and a style line. It sends
  `/figo-paper <input> [--aspect ...] [--style ...]`. While a task runs a new
  one is refused. *Continue this figure* sends `/figo-paper <figure folder>`,
  and the extension asks whether to continue the pack.
- **Middle: the run.** The agent's replies as they stream, each tool call as
  one line (name, arguments, time, ok or error) that opens to the full
  arguments and result, and figo's notes in their tone. A question is a form
  above the input box. A question with pictures shows them as large sheets,
  and clicking one answers with that candidate (right-click opens it full
  size); the extension's own options ("Type an answer…", "Done: take the
  recommendations…") are buttons, and *Skip* cancels. The input box steers
  the agent while it works and prompts it between turns. *Stop* asks first,
  then sends `/figo-stop`; the pack is kept.
- **Right: the selected figure.** *Candidates*: the blueprint candidates and
  each direction's reference set, the chosen ones marked, full size on click.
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
  models (`get_available_models`) and switches with `set_model`.

## How it is built

| Part | File |
| --- | --- |
| Where the checkout, packs, uploads and pi's sessions are | `figo/web/settings.py` |
| pi as a child: the argv, JSONL in and out (split only on `\n`) | `figo/web/rpc.py` |
| The relay: the open dialog, pairing a question's notes with its dialog, the history, fan-out | `figo/web/relay.py` |
| Reading packs: projects, candidates, runs, files, report | `figo/web/packs.py` |
| The routes, the token, the event stream | `figo/web/server.py` |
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
- **Files.** Pack files are served only from inside the figure's pack, and a
  note's pictures only from `packs/` or the uploads, after resolving the path;
  symlinks are refused. Uploads keep a cleaned copy of their name (figo names
  the pack after it) in a folder of their own under `cache/web-uploads/`.

## Not yet

- **The stage chain.** The extension draws its chain (`◉` working, `◆`
  waiting, `○` ahead) only on pi's terminal strip; in RPC mode it sends
  just the status line. The page already draws a `figo` widget's lines, so
  the chain appears there once the extension sends its strip with
  `setWidget("figo", lines)` in RPC mode.
- **The command menu.** The other `/figo-<group>` commands work when typed
  into the input box; there is no menu built from `figo commands` yet.
- **Edit and poster.** The page starts and continues `/figo-paper` figures;
  `/figo-edit` and `/figo-poster` can be typed, but their packs are not listed.
