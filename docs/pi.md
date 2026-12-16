# Using figo from pi

figo's terminal interface is built on [pi](https://pi.dev) (`@earendil-works/pi-coding-agent`): type `/figo-paper <paper>` in pi and it runs in the current session up to the chosen blueprint; afterwards `/figo-edit <project>` rebuilds that blueprint as editable SVG. You answer the clarifying questions here, look at the blueprint candidates and pick one, and can interject at any point. The command-line subcommands such as `figo new` keep working as usual (though `figo new`, `figo resume`, `figo edit`, `figo poster new` and `figo poster resume` can only be started by the extension; run directly in an ordinary terminal they are refused).

The requirements were settled on 2026-11-19:
- the name is figo, and the extension's command is `/figo-paper`;
- each phase gets fresh context but stays in the same window;
- you can interject at any time;
- the model pi currently has selected is the one used;
- the interface is in English;
- showing images in VS Code's terminal takes two steps: turn on `terminal.integrated.enableImages` in the settings, then set the environment variable `PI_IMAGE_PROTOCOL=iterm2` (pi does not show images in VS Code by default; this is the official switch it leaves for it). When an image cannot be displayed, the chat gives its full path, which you can click open;
- the dashboard was deleted on 2026-11-20, so pi is the only entry point (see [design.md](design.md) §19).

## Installation

The pi extension lives in this repository's `pi/` directory and is not published to npm. The full steps for someone who has just got the code:

```bash
git clone <repo> && cd <repo>
python -m venv .venv && source .venv/bin/activate
pip install -e ".[render,pdf,latex,blueprint,library]"
playwright install chromium
cp figo/config.example.toml config.toml    # fill in your own keys
pi install ./pi                           # register the extension with pi: a local path, nothing is copied
figo doctor                               # check item by item; what is missing comes with the command that fixes it
```

- `pi install ./pi` records the local path in `~/.pi/agent/settings.json`. pi loads the extension straight from this directory, so after changing code, type `/reload` in pi and the change takes effect.
- The extension finds the repository from its own location: if the environment variable `FIGO_BIN` is set it uses that (the Docker image sets it to `/opt/venv/bin/figo`, because a mounted checkout may carry the host's `.venv`, whose scripts hard-code the host's Python path); otherwise it uses `.venv/bin/figo` if that exists, and failing that the `figo` on `PATH` (a conda environment, say). The extension and Python come from the same checkout, so their versions cannot drift apart.
- `figo doctor` checks these items: `config.toml`, the image models, the judge model (whose key must differ from the image model's), the browser, pi's version (pinned to 1.10.0; a mismatch is an error), and whether the extension is registered.
- **pi is pinned to 1.10.0** (2026-12-14; 1.6.0 before, 1.5.2 before that): the events the extension depends on (`agent_before_settle`, `tool_call` and the rest) change between pi versions, so only the tested version is used. Both `devDependencies` and `peerDependencies` in `pi/package.json` hard-code 1.10.0, `docker/pi/` holds the lock files of pi's installer for that release (copied from `~/.pi/agent/install/releases/1.10.0/`), and `figo doctor` compares against it. To upgrade: read pi's changelog for breaking changes to the events, the UI calls, and `FooterComponent`'s reads (`pi/figo/footer.ts`); install the new version's types in `pi/` and run `tsc` and the tests; run `pi update` (the managed install keeps the previous release under `~/.pi/agent/install/releases/`, and `install/current-version` names the one in use, so going back is one line); run the e2e tests; then change the pin and copy the release's `package.json` and `package-lock.json` into `docker/pi/`.

## Usage

| Command | Purpose |
|---|---|
Every command starts with `/figo-` (since 2026-11-21; the old `/paper`, `/ask` and `/stop` were renamed), and typing `/figo-` lists them all.

| Command | Purpose |
|---|---|
| `/figo-paper` | With no argument, asks you to choose: continue an unfinished pack, or enter a paper or an idea |
| `/figo-paper 2401.12345` | Start a new task. Arguments as for `figo new`: a PDF, an arXiv ID, a LaTeX project, an idea (`.md`), optionally followed by `figo new`'s options such as `--aspect 16:9` and `--no-ask` |
| `/figo-paper packs/paper/<project> --figure "name"` | Add a figure to an existing project: reuses the paper and `extracted/` at the project root instead of acquiring or extracting again, creates `figures/fig-<slug>/` and makes it the current figure. Without `--figure` it prints the usage |
| `/figo-paper packs/paper/<project>/figures/<figure>` | Resume from where it stopped, the same as `figo resume`. It first switches back to the pi session this task originally ran in, where the earlier questions and blueprint work are still there; if that session cannot be found it runs in the current one and starts with a progress summary (time per phase, the brief, the blueprint, the next step) |
| `/figo-edit <image \| edit pack \| paper project \| figure pack>` | Edit an image (M10, [edit.md](edit.md)): it first asks whether to revise the image only, only convert it to SVG, or revise and then convert. Given a paper project or a figure pack it takes the chosen blueprint itself and copies the spec, brief and method excerpt into `context/`, then goes straight to reconstructing, with no need for `--svg-only` or `--context`. For a revision it asks what should change, and in the `plan` phase the agent turns that into a plan (asking you when something is unclear, and showing you a restatement and a numbered region image to confirm); the image model draws one image from the plan (redrawn automatically when it fails the checks) and you decide whether to keep or discard it. You can go round after round, and undo the previous one. For an SVG conversion the agent recreates the image in the `reconstruct` phase, fully automatically, with the result in the edit pack's `svg/v<N>/`. A standalone edit pack lives in `packs/edit/<date>-edit-<name>/` and each revision builds on the latest version |
| `/figo-poster <paper \| poster pack>` | Make a poster for a paper (M11, design §21.3): the paper can be a PDF, an arXiv ID, a LaTeX project, or a paper project already under `packs/paper/` (whose extraction and method figure are reused); the poster pack is created in `packs/poster/<name>/`. In the `brief` phase the agent asks you about the canvas (portrait A0 or landscape), which figure fills the method cell (when the project has a Figo method figure) and the links the paper does not contain, and freezes the spec once you confirm the outline; next, in the `style` phase, it takes a set of real conference posters from the poster library (`library/poster/`) for each layout direction of that orientation and induces their shared style, and you pick one reference poster for each direction; it then shows you, in an image picker, four template previews whose parts are picked to follow that style—pick one, or choose `Show another set` for another set; finally the `fill` phase fills every card automatically, passes the gate and prints the PDF. Given a poster pack it resumes from the step where it stopped, first switching back to its original pi session; when the poster library is empty the style step is skipped. It can be followed by `--no-ask` (take the recommended answers and template) |
| `/figo-ask <question>` | A side question: by default answered at once with pi's current model, from the task state, the brief and the session's most recent messages; the answer is only recorded in the chat, never enters the agent's context, and does not interrupt it. For a faster model, set `FIGO_SIDE_MODEL=provider/model` (a bare model id works too); when it cannot be found it falls back to the current model and the note says `fallback` |
| `/figo-mode [auto\|manual]` | How figo's questions get answered: `auto` takes the recommended answer directly and leaves one quiet line in the chat, `↳ auto: <answer> (<question>)`; `manual` (the default) waits for you. The footer always shows the mode: `manual` in gray is `⏸ manual mode · f2 to switch`, `auto` in yellow is `⏵⏵ auto mode · f2 to switch`; `f2` switches. `f2` was chosen because pi does not use it, it travels over SSH, and on macOS it is not turned into a character the way Option combinations are (`shift+tab` already belongs to thinking level). `auto` does not run decide or archive or `/figo-stop` by itself, and does not bypass the gate |
| `/figo-status [pack]` | Where the task stands: while it runs, the phase, elapsed time, agent cost, gate, the last 3 events, the question waiting for you, the next step and the path; with no pack given it goes current run → the pack paused by this session → a chooser. A paused or finished pack is read through `figo status --json`; read-only, no agent, no image generation |
| `/figo-view [pack]` | Renders the current `figure.svg` to PNG and posts it into the chat; read-only, starts no agent, draws nothing. With no argument the choice order is the same as `/figo-status`. `/figo-pack view` goes through the same read-only command |
| `/figo-export [pack]` | Rewrites the PDF, PNG and draw.io of a delivered figure; the same as `/figo-pack export`. A pack with no delivered figure is an error |
| `/figo-revise [pack]` | Opens the pack's `figure_spec.json` for editing; before saving it backs the old spec up to `.figo/figure_spec.before-revise.json`, then asks whether to rerun at once. The rerun validates the spec and throws away the old blueprint and drawing; a delivered pack cannot be changed. You can also just save and run `/figo-paper <pack>` later |
| `/figo-history` | Lists unarchived packs with their status and path; for detail use `/figo-status` |
| `/figo-notify [on\|off]` | Turns desktop notifications on or off (on by default, per session). They fire only when a question waits for you, on failure and on completion; questions `auto` answered and runs you stopped yourself send nothing. WSL goes through a Windows toast, Kitty through OSC 99, anything else through OSC 777, and a bell when unsupported |
| `/figo-stop` | Stops what is running: a drawing task, a background command; when several are running it asks you to choose. The pack can be resumed |
| `/figo-pack` | One pack: `check` (judge again with the gate), `decide` (adopt or not), `favorite` (favorite the figure) |
| `/figo-Editer` | The image models (gpt-image or Gemini) the revise stage uses (`[[edit.models]]`): `show`, `use`, the same as `/figo-Imager` |
| `/figo-Imager` | The image models: `show` (which are configured in `config.toml`, which are drawing, whether the configuration works—keys are never shown), `use` (choose which models draw blueprint candidates and set the rest to `enabled = false`, asking you first) |
| `/figo-icons` | Icons: `search` (search the curated set, with a numbered montage), `build` (build the whole catalog, in the background), `curate` (generate the curated set from the checklist) |
| `/figo-library` | The exemplar library: `list`, `label`, `analyze` (background), `import`, `prune`; the poster library: `poster-list`, `poster-label` (background), `poster-analyze` (background), `poster-import` |
| `/figo-doctor` | Check the environment |
| Enter (while the agent works) | Interject: the current reply and its tool calls finish, then it goes to the next turn. A phase's prompt requires the agent to answer you in a sentence or two first, then carry on with the task |
| Alt+Enter | Leave a note: delivered to the agent when the whole phase is done |
| Esc | In a figo question dialog: asks `Cancel the whole run?` first; `Keep waiting` returns to the same question, and only `Cancel run` stops the run—Esc is never taken as the recommended answer. Everywhere else it is pi's own behavior: it interrupts what the agent is doing, and the task lives on |

The commands from `/figo-pack` to `/figo-doctor` (`pi/figo/commands.ts`):

- **Commands are generated from figo's own catalog**: `figo commands` lists each group's actions, arguments, where the choices come from, its level and whether it runs in the background (`figo/cli/catalog.py`; each group's definition sits with its command line, under `figo/cli/groups/`). The extension reads it once at startup and registers it by group as `/figo-<group>`; add an action to the command line and pi has it automatically.
- **Arguments**: typed after the command the way you would on the command line; Tab completes action names and choices (packs, image models, candidates …, listed by `figo choices <source>`). A required one that is missing opens a dialog: where choices exist you pick them (multi-select picks them one at a time, or you type them all at once), and where there are none you type the value.
- **Level**: read-only ones run straight away; ones that cost money, take time or change data open a confirmation first, spelling out the consequences and the full command, and are not run if you decline.
- **How they run**: figo runs as `figo --json ...` and prints one JSON object (Markdown, data, image paths), which is written into the chat as one record. Only one background command runs at a time, and the footer carries its log's last line; `/figo-stop` stops it.
- **The model can use them too**: the `figo_command` tool lets the chat model call the same commands (when you say "how many has the exemplar library labelled", say), with the same confirmation rules. A drawing phase exposes only its own tools, not this one.

A task shows you these:
- footer: the mode alone, `⏸ manual mode · f2 to switch`, yellow in auto; a background command appends its log's last line; the terminal title shows the phase and the elapsed time as well;
- the run strip: while a task runs, two lines above the input box carry the pack (project and figure), the elapsed time and the agent's cost, the run's chain of stages, and the candidates being drawn. Each pipeline first emits a `plan` event with `{stages, done}`, and the strip draws those stages as nodes joined by a line: the stages already done, and the segment into the current one, are green; the current stage is `◉` working, `◆` waiting for you or `■` stopping; the later stages are hollow `○`. Stage names sit under the nodes and the current step under the current stage, and a stage event whose name is not in the plan counts as a step inside the current stage (the edit's rounds work this way). With no plan, or when the chain does not fit the terminal's width, the strip falls back to the one-line `✓`/`●`/`○` trail;
- long-run notifications: one when a question waits for you, one on failure and one on completion; `/figo-notify off` turns them off;
- clarifying questions: a selection dialog pops up; Esc first asks whether to cancel the whole run; you can also type an answer yourself, or pick Done to take the recommended answer for everything that remains;
- drawing progress: while candidates are drawn each one is listed live above the input box, ticked when it finishes, with the reason written out on failure (HTTP 429, say); the run strip shows `blueprint 2/4`, and a summary is recorded in the chat afterwards;
- blueprint candidates: an image picker in the TUI; `↑↓` move, `1-9` picks directly, the selected candidate previews alongside; `t` types a change note (such as `c2: move the encoder to the left`), `d` takes the recommendation for the rest, Esc cancels. RPC and questions without images still use the ordinary selection dialog;
- the gate's verdict after each phase; `/figo-paper` ends with the chosen blueprint, the report and the next step, and `/figo-edit` shows the PNG and file paths on delivery.

## Models

The models pi uses are configured in `~/.pi/agent/models.json`, not in the repository. Settled on 2026-11-19: at first configure only Claude Opus, Sonnet and Haiku 5.5 on the `commonstack` relay, over the `anthropic-messages` protocol; Opus 5.5 is the default, switched with `/model` in pi. Other vendors' models on the relay go through the OpenAI-compatible interface, and since each vendor formats its thinking parameters differently, they are added one at a time after testing. The image models are unchanged and still come from `[[image.models]]` in `config.toml`.

## Architecture

Python is still the pipeline's driver; pi is only its front end. The extension starts figo as a child process: `figo new|resume …`. The two sides talk over the child's stdin and stdout, one JSON object per line, and either side can send requests and notifications.

```
pi (TUI, pi/figo/index.ts)                 figo (Python child process)
  /figo-paper → start the child process  ──▶   pipeline.run(...) (unchanged)
  ask → open a selection dialog          ──◀   BridgeAsker (an Asker)
  session → run an agent phase           ──◀   PiPlanner (a planner backend)
  tool call → call_tool                  ──▶   toolkit.execute_tool
  read/write/edit → guard, after_edit    ──▶   path rules, record a version
  agent wants to stop → before_stop      ──▶   gate
  status line, images, plan              ──◀   events (status, images, progress, plan)
```

- **The Python side** (`figo/planner/pi.py`) is only a new implementation of the existing interfaces: `PiPlanner` is the default planner (the other is the offline replay `scripted`), and `BridgeAsker` is one implementation of asking (`--no-ask` uses `DefaultAsker`). The pipeline, resuming, the gate and the run record are unchanged.
- **The protocol owns stdout**: when the channel is set up, figo duplicates file descriptor 1 for the protocol and points fd 1 at stderr. That way any `print` or third-party library output only reaches the log and can never corrupt the protocol.
- **Tools**: the extension registers figo's tools as pi's native tools with `pi.registerTool`, using the JSON Schema figo gives directly. These tools are off by default and only switched on inside a figo phase. figo's own tools do not go through MCP; the spec and style phases additionally open the user's configured MCP search servers (`mcp__*`) without touching the user's pi configuration.
- **One task, one pi session**: changing pi's session unloads and reloads the extension, which kills the child process. So instead of opening a new session per phase:
  - the `context` hook keeps only the messages from after this phase started;
  - `before_agent_start` swaps in this phase's system prompt as a whole-block replacement, so the user's own AGENTS.md and skills cannot leak in;
  - `setActiveTools` exposes only this phase's tools plus pi's own `read`, `ls`, `find`, `grep`, `write`, `edit`. The spec and style phases additionally open figo's `web_search`/`web_fetch` (downloads land in `notes/web/`, `web-research` skill) and the user's configured MCP search tools (`mcp__*`); the spec phase also opens `bash` by default (since 2026-11-29, `AgentOptions.planner_for`). `bash` does not go through `guard`; the frozen spec is covered by its hash instead. Other phases still need `--allow-bash`.
  - the session request carries `python_bin`, the folder of the Python running figo; for the length of the phase the extension puts it first on pi's `PATH` (`pi/figo/python-path.ts`), so the agent's `python` is figo's, with figo's libraries, whatever the user's own Python is.
- **Three enforced rules**, see [agents.md](agents.md):

| Rule | pi event | figo |
|---|---|---|
| Only the allowed paths may be read and written | `tool_call`: first turns a relative path into an absolute one inside the pack, then asks `guard`, blocking anything out of bounds | `Toolkit.guard_read`, `guard_edit` |
| Collect automatically after an edit | `tool_result`: after a successful `write` or `edit`, calls `after_edit` and appends its feedback to the result | `Toolkit.after_edit` |
| Send back when the gate fails | `agent_before_settle`: calls `before_stop`; with findings, sends them back as a message and continues | `Toolkit.before_stop` |

- **When a phase ends**: once the gate lets it through, pi reaches `agent_settled` and this time was not interrupted by the user's Esc. An Esc interruption does not count as the end; it waits for you to interject or tell it to go on.
- **Session and pack remember each other**: `/figo-paper` names the pi session `figo · <pack>`, so it is easy to spot in the `/resume` list; figo records the session file's path in `pack.json`'s `pi_session` and switches back to it when resuming.
- **Quitting pi takes the task with it** (2026-11-20): figo is pi's child process, so quitting pi, `/new` or `/reload` ends a running task. Reopening that session (`pi --continue`, `/resume`) does not restart it; you have to type `/figo-paper packs/paper/<project>/figures/<figure>`. So that neither you nor the model mistakes the task for still running:
  - the extension records a `figo-task` entry in the session (the pack path and whether it is running): "running" when the task starts, "stopped" when figo exits normally. It cannot be written when pi is closed, so if the last entry you see is "running" when you reopen the session, you know the task was interrupted. The session then opens with "Figure task paused" and the resume command, and the model's system prompt says figo's tools are unavailable and asks the user to type `/figo-paper`.
  - while no phase is running, pi's own `write` and `edit` cannot write into any pack (found by walking up to the directory that holds a `pack.json`). The frozen spec therefore cannot be changed outside a task.
  - when figo exits unexpectedly in the middle of a phase, the extension also interrupts the agent's current turn, so it does not go on calling tools that have been removed.
- **Run record**: `result.json` is written as usual, with the planner recorded as `pi`. `planner_stats` holds the model (`provider/id`), the number of turns, token usage, cost and the pi session file. The full conversation lives in pi's own session file.
- **Outside a phase**: with no agent phase running, pi is ordinary pi. If a task is still going, the end of the system prompt carries the task state (the pack, the current step, drawing progress, the questions waiting for you), so asking it "what is it doing now" gets an honest answer.
- **Footer, strip and title**: the extension replaces pi's footer with `ctx.ui.setFooter`, keeping the pwd/session, token/context and model/thinking lines and dropping the git branch; figo's line in it carries only the mode, plus a background command's last line. The running state lives in a two-line strip above the editor instead: the pack (project and figure), time and cost, the stage chain drawn from the `plan` event (`◉` working, `◆` waiting for you, `■` stopping, hollow `○` ahead; the `✓`/`●`/`○` one-line trail when there is no plan or the chain is too wide) and the candidates being drawn. The terminal title shows `figo · phase · elapsed time` while running, has a title of its own for waiting, paused and error, and returns to pi's title when idle. RPC mode has no footer or title and keeps using `setStatus`, which the e2e tests rely on; instead of the strip it sends the figure task's progress as one JSON snapshot in the widget `figo-progress` (`progress.ts`: stages and their times, the live line, clock and cost, every candidate's state, references, the chosen blueprint), at most every 250 ms and cleared when the task ends, which `figo web` draws as its drafting table (`docs/web.md`).
- **Questions with images**: in the TUI, and when a question carries an image, `ui.ts` uses `PicturePicker` (`picker.ts`), previewing only the selected candidate; RPC, `reply=text` and questions without images keep using `select`/`input`, so the e2e tests are unaffected.
- **Notes**: every line figo writes into the chat — an answer, a verdict, the run summary — is a note with a left rule in its outcome's color and its facts as aligned label/value rows; the run summary takes its outcome as its title and has kind `summary`. Each answer leaves a `↳ ...` line.
- **Tool lines**: figo's tools and `figo_command` both have `renderCall`/`renderResult`, so the chat shows the action and the first line of the result ("figo is reading a skill", "figo is confirming the brief") rather than the raw argument JSON. The note of `/figo-ask` names the model that actually answered on its first line; when `FIGO_SIDE_MODEL` is set but unavailable it is marked `fallback`.
- **Delivery commands** (D): `figo view` renders the current `figure.svg` to `.figo/view.png` read-only; `/figo-view` posts that image into the chat. `/figo-export` calls the existing `figo export` to rewrite the delivered files. `/figo-revise` opens `figure_spec.json` in pi's editor and asks whether to rerun once it is saved; the rerun still goes through `pipeline.adopt_user_spec`, failing with an error when validation fails and discarding the old blueprint and drawing when it passes. `/figo-history` lists unarchived packs only, with details through `/figo-status`.
- **Notifications**: the extension raises terminal notifications in the TUI, only when a question waits for you (manual), on failure and on completion; questions `auto` answered and runs you stopped yourself send none. `/figo-notify off` turns them off; RPC mode sends none, to keep the JSON stdout clean.
- **`/figo-status`**: while running it reads the extension's memory directly (phase, elapsed time, agent cost, the last 3 events, the waiting question); a paused or finished pack calls the read-only `figo --json status <pack>` (`figo/cli/groups/figure.py`). Cost counts the planner/agent only, not the image models.
- **Vision consultations go through pi**: `PiPlanner.consultant` sends a `consult` request over the channel, and the extension answers with pi's current model looking at the image: the revise stage's vision check in `/figo-edit` and the poster's faithfulness review both use it. The cost counts in `/figo-status` and the closing summary. Only pi provides it. (Since 2026-11-19 it was also used for the method figure's visual review; that review was deleted on 2026-12-14.)

## Voice dictation (pi-voice)

`pi/voice/` is a second extension in the same pi package, unrelated to figo: you speak, and the transcribed text is inserted at the cursor in pi's input box; it is not sent automatically, so you check and edit it and press Enter yourself. It is a port of the Claude Code plugin [cc-voice](https://github.com/jzx05/cc-voice): `audio.ts`, `recorder.ts` and `text.ts` are copied verbatim, `service.ts` and `i18n.ts` are modified (their file headers name the source commit), and a change on one side should be mirrored on the other.

- **Usage**: press `alt+w` to start recording and again to stop and transcribe; `/dictate` does the same. While recording, the input box shows the duration and a hint above it. `/dictate cancel` discards the recording, `/dictate retry` transcribes the last one again, `/dictate test` records 3 seconds and reports the recording device, the volume and the transcription, and `/dictate config` shows the current configuration and where the key came from. Recording stops by itself at `max_seconds`.
- **Configuration**: `~/.pi/agent/pi-voice.json` (or in the directory `PI_CODING_AGENT_DIR` names, when it is set); every field is optional, and the names and defaults are the same as cc-voice's plugin options: `shortcut` (default `alt+w`), `asr_base_url`, `asr_model`, `language`, `hotwords` (a string or an array), `device`, `max_seconds`, `fix_enabled`, `fix_base_url`, `fix_model`, `fix_extra_body`. `/reload` applies a change.
- **Keys**: the transcription service's key comes in this order from `PI_VOICE_API_KEY`, `CC_VOICE_API_KEY` and `asr_api_key` in the JSON; the correction step's from `PI_VOICE_FIX_API_KEY`, `CC_VOICE_FIX_API_KEY`, `CC_TRANSLATE_API_KEY` and `fix_api_key`. Prefer environment variables, and keep keys out of the file.
- **Dependencies**: on Linux, `parecord` (pulseaudio-utils; PipeWire works too) or `arecord` (alsa-utils). A container has no recording device, so the key press only reports that no recorder was found.
- **Differences from cc-voice**: pi's extensions run in Node, so the WAV is written straight to a file and uploaded with `fetch`, with no `base64` or curl; the shortcut is registered by the extension itself, so there is no `/dictate setup`. pi does not tell the extension where the cursor is, so "put a space between two Latin words" is decided on the assumption that the cursor is at the end; when the result is longer than 10 lines or 1000 characters, pi folds it into a paste marker.
- **Interface language**: when `language` is `auto` or `zh…` the hints are in Chinese, otherwise in English. This is an exception to "product text in English", because this is a personal dictation tool.

## Tests

- `tests/unit_tests/figo/planner/test_pi.py`: a thread plays the extension over a pair of pipes and checks requests and notifications, failure after a disconnect, answers to questions, and the tool calls, `guard`, `after_edit` and `before_stop` inside one phase.
- `tests/e2e_tests/test_pi_extension.py`: the real pi (RPC mode), the real extension, a figo child process. The model is a fake that replies from a script in `tests/fixtures/pi_scripted_model.ts`, with no network and no cost. It checks figo's tools, path blocking, the gate, the run record, Esc confirmation, the status command and the notification switch. It is skipped automatically when pi is not installed on the machine.
- `tests/e2e_tests/test_pi_tui.py`: starts the real TUI under a pty and, in a temporary git repository, checks that the footer has no branch, that F2 cycles the mode, that the mode hint fits in 80 columns, that `figo ·` appears in the footer once a run starts, and that tool lines show the action in plain words. Skipped without pty/pi/git.
- `tests/unit_tests/figo/cli/test_pack_view.py`: a fake renderer tests `figo view` writing the PNG and the image path without starting a browser; `test_status.py` covers status and non-ASCII paths.
- the pi e2e `history`/`view`/`revise` cases: look at the pack list, the current image, and revise's edit–save–no-rerun path in real pi with a real browser.
- run `npm install && npm run check` in `pi/` for TypeScript type checking. `node_modules` is not in git.
- run `npm test` in `pi/`: unit tests (`node:test`, offline) for the extension's state, footer, title and notifications, and for pi-voice. Real shortcuts and recording have to be verified by hand in pi.

## Next steps

- **A (long-run companionship)**: footer, terminal title, notifications, `/figo-status`, Esc confirmation and the TUI smoke test.
- **B (native image picking)**: the TUI candidate picker with number keys, preview, `t` for typing and `d` for the recommendation; already in `picker.ts`.
- **C (native pi integration)**: plain-word rendering of tool lines, `FIGO_SIDE_MODEL`, and the actual-model label on `/figo-ask`.
- **D (closing the delivery loop)**: `/figo-view`, `/figo-export`, `/figo-revise`, `/figo-history`.
- Not done yet: image-model unit prices and a budget cap (Q4.C only displays them, no confirmation); add them once there are reliable prices.
