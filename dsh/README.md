# dsh-figo

Figo in [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) (DSH):
`/figo-paper`, `/figo-edit`, `/figo-poster`, figo's other commands, and the
`figo_command` tool, as a DSH plugin bundle.

The plugin lives in the Figo checkout under `dsh/` and imports no Figo module:
it talks to the `figo` command line over figo's existing JSON-lines bridge
(`figo/planner/pi.py`), the same protocol the pi extension speaks. Tested
against DSH `0.3.0-rc.4`.

## Install

The plugin needs the `figo` CLI; a checkout's `.venv/bin/figo` is found
automatically, so after the usual Figo setup (`uv sync --frozen --all-extras`)
nothing else has to be configured.

From the repository root:

```sh
./dsh/install.sh
```

The script installs the bundle into the `web` profile with
`dsh plugin --profile web add ./dsh` (set `DSH_PROFILE` for another profile),
enabling pnpm through `corepack` when pnpm is missing. Then start DSH with
`dsh web`.

On Windows (PowerShell), or without the script:

```powershell
npm install -g pnpm                  # if pnpm is not installed
dsh plugin --profile web add ./dsh
```

The plugin is plain ESM and runs on Windows too: it finds
`.venv\Scripts\figo.exe`, runs `.cmd` launchers through `cmd.exe`, and
allows DSH's PowerShell tool (`pwsh`) during phases that may run shell
commands.

Or as a `--patch` overlay while developing:

```sh
cat > figo.patch.yml <<'EOF'
- insert:
    - id: figo
      name: '/absolute/path/to/PaperHarness/dsh/index.js'
EOF
dsh web --patch ./figo.patch.yml
```

### Configuration

| Where | Name | Default |
|---|---|---|
| `cordis.patch.yml` row `figo` | `figoBin` | `""` |
| environment | `FIGO_BIN` | unset |
| — | the checkout's `.venv/bin/figo` | found automatically |
| — | `figo` on `PATH` | last resort |

The first non-empty value wins. To point the installed bundle at a specific
figo, add to the profile's `cordis.patch.yml`
(`~/.dsh/profiles/web/cordis.patch.yml`):

```yaml
- id: figo
  config:
    figoBin: /path/to/figo
```

## Commands

Every command starts with `/figo-`; typing `/figo` in the composer lists them.

| Command | Purpose |
|---|---|
| `/figo-paper <arXiv ID \| PDF \| LaTeX project \| idea.md \| project folder>` | Draw a method figure, or continue an existing pack (Resume / Start new / Archive). `--figure NAME` and the other `figo new` options pass through. |
| `/figo-edit <image \| edit pack>` | Edit an image with an image model, or continue an edit pack. |
| `/figo-poster <PDF \| arXiv ID \| LaTeX project \| folder \| poster pack>` | Make a poster, or continue a poster pack. |
| `/figo-mode [auto\|manual]` | Auto answers figo's questions with its recommendation; manual waits for you. |
| `/figo-ask <question>` | A side model answers from the task state, the brief, and the session's latest messages, without interrupting the agent. Set `FIGO_SIDE_MODEL` (`provider/model`) to pick the side model. |
| `/figo-stop` | Stop the figure task or a background figo command. |
| `/figo-<group> [action] [args]` | One command per group of `figo commands` (pack, imager, editer, icons, library, doctor). Missing required arguments are asked for, with a picker when figo lists choices; `confirm`-level actions ask first; heavy ones run in the background, one at a time. |
| `/figo-status [pack]` | Where a task or pack stands. |
| `/figo-view [pack]` | Render the current `figure.svg` and show it. |
| `/figo-export [pack]` | Rewrite the delivered figure's PDF, PNG, and draw.io. |
| `/figo-revise [pack]` | Edit a pack's `figure_spec.json` and resume from it. |
| `/figo-history` | List figure packs and their status. |
| `/figo-notify [on\|off]` | Stored; DSH web has no desktop notification channel yet. |

The chat model gets `figo_command` (`{command, args}`) for the same catalog
actions, with the same confirmations.

## How a task runs in the session

- figo runs as a child process. Its `pack` request names the pack (the session
  is renamed `figo · <pack>` and its id is recorded in `pack.json`), and its
  `session` request runs one agent phase in the open DSH session.
- During a phase the agent gets figo's tools (through the bridge), DSH's file
  tools (`read`, `read_image`, `glob`, `grep`, `write`, `edit`, `apply_patch`,
  and `bash` only when figo allows it), a complete system prompt from figo,
  and a working directory set to the pack. Between phases the chat is plain
  DSH, with the task state appended to the system prompt.
- DSH's file tools pass figo's `guard`; relative paths resolve against the
  pack. Each edit sends `after_edit` and appends what figo reports. Outside a
  phase a pack is read-only.
- The agent may stop only when figo's `before_stop` returns no reason; a reason
  is steered back into the same turn as a `figo-gate` message.
- figo's `ask` requests open DSH's question card (auto mode takes the
  recommendation); `consult` calls the session's model through `ctx.llm`.
- figo's events and `summary` become notes: the command's returned text while
  the command is running, or a log-only `command/run` + `command/done` pair on
  the session afterwards, so they show in the chat without entering model
  history.

## Differences from the pi extension

- DSH has no per-phase context filter hook, so a phase's model sees the
  session's earlier history; the phase prompt and tools are still its own.
- DSH's token usage carries no cost, so `agent cost` stays `$0.00`.
- Notes are command cards rather than pi's custom transcript entries; pictures
  are shown as file paths, and tool results with images return DSH image blocks.
- `/figo-revise` cannot open an editor: it prints the spec path, backs up the
  old spec, and asks you to edit the file before confirming.
- There is no session switching: continuing a pack runs in the current session.
- Desktop notifications are not sent (DSH web has no such channel).

## Development

No build step and no runtime dependencies; Node 20 or newer.

```sh
cd dsh
npm run check     # node --check on every module and test
npm test          # node --test
```

The tests drive the plugin against a minimal fake DSH host and a fake `figo`
that speaks the bridge protocol: the full phase lifecycle (tools, guard,
after_edit, questions, gate, summary), auto mode, the pickers, catalog
commands and `figo_command`, pack commands, and a missing `figo` binary.
`test/fake-figo.js` is also usable to try the plugin in DSH without a model
run.

`poe dsh` (or `poe check`) runs the same checks, and CI has a `dsh` job.

## License

Apache-2.0, the same as Figo. See [LICENSE](LICENSE).
