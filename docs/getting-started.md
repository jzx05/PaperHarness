# Getting started

This guide takes you from a fresh clone to a first figure on **Linux** or
**Windows 10/11**, and shows how to drive Figo from each agent it supports:
pi (the default), DSH, Codex, and WorkBuddy. Every step gives the Linux
(bash) and Windows (PowerShell) commands. macOS follows the Linux steps; see
[macos.md](macos.md) for its differences. To run Linux inside Windows
instead, see [windows.md](windows.md#running-inside-wsl2).

## What you need

- About 3 GB of disk for Figo and its browser, plus 1.2 GB for the libraries.
- An **image model** key (Gemini, or gpt-image), written into `config.toml`:
  `/figo-paper` draws its blueprints with it. Without one, converting an
  image to SVG and making a poster still run.
- A **chat model** for the agent you pick. pi takes it from
  `~/.pi/agent/models.json`; DSH, Codex, and WorkBuddy use their own login.
  A subscription you already pay for (ChatGPT, GitHub Copilot, ...) can
  serve as the agent instead of an API key: see
  [Using a subscription](#using-a-subscription-instead-of-api-keys).

Keys stay on your machine: `config.toml` and `models.json` are outside git.
Never commit them.

## Which agent?

Figo does the measuring and judging; an agent does the drawing work. Pick one
to start with; you can add the others later.

| Agent | How you use it | Asks you questions | Install |
|---|---|---|---|
| **pi** (default) | Type `/figo-paper` in the pi terminal, or use `figo web` in a browser | Yes: dialogs, blueprint picker | [§5a](#5a-pi-the-default) |
| **DSH web** | Type `/figo-paper` in DeepSeek Harness's web page | Yes: question cards | [§5b](#5b-dsh-deepseek-harness) |
| **DSH, Codex, WorkBuddy as a backend** | `figo new <paper> --agent dsh\|codex\|workbuddy --no-ask` in a terminal | No: recommended answers, recommended blueprint | [§5b](#5b-dsh-deepseek-harness), [§5c](#5c-codex), [§5d](#5d-workbuddy-codebuddy) |

With `--agent`, Figo starts the agent's command line for each session and
gives it Figo's tools over MCP. The run is unattended, so it needs `--no-ask`.

## 1. Install the base tools

You need Git, Node.js, and [uv](https://docs.astral.sh/uv/), which also
installs the Python that Figo needs. Use Node **24.22.3 or newer** (DSH
requires it; pi and Codex accept it).

**Linux** (Debian or Ubuntu):

```bash
sudo apt install -y git curl
curl -fsSL https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.3/install.sh | bash
source ~/.bashrc
nvm install 24
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Windows** (PowerShell):

```powershell
winget install --id Git.Git -e
winget install --id OpenJS.NodeJS.LTS -e
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Open a **new** terminal so that the new commands are on `PATH`, then check:

```text
git --version
node --version        # v24.22.3 or newer
uv --version
```

## 2. Get Figo

**Linux:**

```bash
git clone https://github.com/jzx05/PaperHarness.git
cd PaperHarness
uv sync --frozen --all-extras
source .venv/bin/activate                     # puts figo on PATH in this terminal
playwright install chromium                   # the browser that renders and measures
sudo .venv/bin/playwright install-deps chromium   # Chromium's system libraries
```

**Windows:**

```powershell
git clone https://github.com/jzx05/PaperHarness.git
cd PaperHarness
uv sync --frozen --all-extras
.venv\Scripts\Activate.ps1                    # puts figo on PATH in this terminal
playwright install chromium                   # the browser that renders and measures
```

If PowerShell refuses to run `Activate.ps1`, allow local scripts once with
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, or skip activation and
call `.venv\Scripts\figo` by its path.

Every later command assumes the virtual environment is active (run the
activate line again in each new terminal) and that you are in the
`PaperHarness` folder.

## 3. Add your keys

Copy the template; you fill in one line of it:

```bash
cp figo/config.example.toml config.toml       # Linux
```

```powershell
copy figo\config.example.toml config.toml     # Windows
```

Open `config.toml` in an editor and put your Gemini key into `api_key`:

```toml
[[image.models]]
model = "gemini-nano-banana-3"
api_key = "your key"
# base_url = "https://your-relay.example/v1beta"   # only through a relay
```

Through a relay, also uncomment `base_url` and set the relay's address.
Everything else in the file is optional and works as it is. No image key?
Skip this step: see
[Using a subscription](#using-a-subscription-instead-of-api-keys) for what
runs without one.

## 4. Check the install and fetch the libraries

```text
figo doctor          # every prerequisite, with the command that fixes what is missing
figo library pull    # the exemplar libraries and the devset, about 1.2 GB
```

`figo doctor` reports pi as missing until §5a; that is expected if you use
another agent. If a hub rate-limits `library pull`, set
`MODELSCOPE_API_TOKEN` (or `HF_TOKEN` with `--hub huggingface`).

## 5. Set up an agent

### 5a. pi (the default)

pi is pinned to **1.10.0**; another version is refused by `figo doctor`.

```text
npm install -g --ignore-scripts @earendil-works/pi-coding-agent@1.10.0
pi install ./pi
```

Give pi a chat model. With a subscription, start `pi`, run `/login`, sign
in, and pick a model with `/model` (see
[Using a subscription](#using-a-subscription-instead-of-api-keys)). With an
API key, copy the template and put your key in it:

```bash
mkdir -p ~/.pi/agent && cp pi/models.example.json ~/.pi/agent/models.json     # Linux
```

```powershell
mkdir -Force $HOME\.pi\agent; copy pi\models.example.json $HOME\.pi\agent\models.json   # Windows
```

Run it:

```text
pi                       # then type: /figo-paper 2605.11987
figo web                 # or the same tasks in your browser
```

`/figo-paper` asks its clarifying questions in dialogs and shows the
blueprint candidates for you to pick. `/figo-edit <project>` then turns the
blueprint into editable SVG. All commands: [pi.md](pi.md); the browser:
[web.md](web.md).

On Windows, pi's shell tool is PowerShell.

### 5b. DSH (DeepSeek Harness)

Install DSH and give it your DeepSeek key through the environment:

```bash
npm install -g @deepseek-ai/dsh@latest                     # Linux
echo 'export DEEPSEEK_API_KEY="<your key>"' >> ~/.bashrc && source ~/.bashrc
```

```powershell
npm install -g @deepseek-ai/dsh@latest                     # Windows
setx DEEPSEEK_API_KEY "<your key>"                         # then open a new terminal
```

Check that it answers: `dsh --profile headless "Reply with exactly: ok"`.

**In DSH web** (interactive, like pi). Install Figo's plugin bundle from
`dsh/` once, then start DSH web and type `/figo-paper 2605.11987`:

```bash
./dsh/install.sh                       # Linux: enables pnpm if needed, then adds the plugin
dsh web
```

```powershell
npm install -g pnpm                    # Windows: DSH installs plugins with pnpm
dsh plugin --profile web add ./dsh
dsh web
```

The plugin finds this checkout's `figo` by itself. Its commands and how it
differs from pi: [dsh/README.md](../dsh/README.md).

**As a backend** (unattended):

```text
figo new 2605.11987 --agent dsh --no-ask
```

### 5c. Codex

```text
npm install -g @openai/codex
codex login                                  # sign in once (ChatGPT plan or API key)
codex exec "Reply with exactly: ok"          # check that it answers
figo new 2605.11987 --agent codex --no-ask
```

Codex's model and login come from `~/.codex/config.toml`. Figo adds only its
MCP server and a read-only sandbox for the run (`--allow-bash` widens it to
the pack). On Windows Figo runs the `codex.exe` inside the npm package
directly, so nothing else needs configuring.

### 5d. WorkBuddy (CodeBuddy)

```text
npm install -g @tencent-ai/codebuddy-code
codebuddy                                    # once: type /login, sign in, then exit
codebuddy -p "Reply with exactly: ok"        # check that it answers
figo new 2605.11987 --agent workbuddy --no-ask
```

WorkBuddy's model and login come from your CodeBuddy setup.

### Make one agent the default

Instead of `--agent` on every command, set it in `config.toml`:

```toml
[agent]
backend = "codex"        # "pi", "codex", "dsh", or "workbuddy"
```

or for one terminal: `export FIGO_AGENT=codex` (Linux),
`$env:FIGO_AGENT = "codex"` (Windows). To use a CLI that is not on `PATH`,
point `FIGO_CODEX`, `FIGO_DSH`, or `FIGO_WORKBUDDY` at it.

## 6. Your first figure

The input can be an arXiv ID, a PDF, a LaTeX project (folder, `.zip`, or
`.tex`), or an idea written in a `.md` file.

| Step | pi or DSH web | With `--agent` |
|---|---|---|
| Spec and blueprint | `/figo-paper 2605.11987` | `figo new 2605.11987 --agent codex --no-ask` |
| Editable SVG | `/figo-edit packs/paper/<project>` | `figo edit packs/paper/<project> --svg-only --agent codex` |
| Where it stands | `/figo-status` | `figo status packs/paper/<project>/figures/<figure>` |

Everything a run writes is in its pack under `packs/`: the spec, the
blueprint candidates and the one chosen, and, after the SVG stage,
`figure.svg` with its PDF, PNG, and draw.io exports, and `report.md`.

A run that stopped (closed terminal, failed model call) continues where it
left off: `/figo-paper <figure pack>` in pi, or
`figo resume <figure pack> --agent codex --no-ask`.

## Using a subscription instead of API keys

The **agent** can run on a plan you already pay for; the **image models**
cannot, because Figo calls them through their APIs.

| Agent | Subscription | How |
|---|---|---|
| pi | ChatGPT plan, GitHub Copilot, Google AI Ultra, Kimi Code, Z.AI GLM Coding Plan, Qwen Token Plan, and others | In pi, `/login`, **Sign in with an account** (or the plan's own key), then `/model`. No `models.json` is needed. pi's [subscriptions page](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/subscriptions.md) lists every plan |
| Codex | ChatGPT plan | `codex login`, **Sign in with ChatGPT**; then `--agent codex` |
| WorkBuddy | CodeBuddy account | `codebuddy`, `/login`; then `--agent workbuddy` |
| DSH | none | DeepSeek's API key, paid per use |

Usage counts against the plan's limits, and each provider decides which
models the plan includes.

What each task needs besides the agent:

| Task | Also needs | With a subscription only |
|---|---|---|
| `/figo-edit <image>`, choosing **convert to SVG only** | nothing | Works |
| `/figo-poster <paper>` | the poster library (`figo library pull`) | Works |
| `/figo-paper <paper>` | an image model key in `[[image.models]]`: it draws the blueprint candidates | Does not run |
| `/figo-edit <image>` revision rounds | an edit model key in `[[edit.models]]` | Does not run |
| `figo library label` / `analyze` | a judge key in `[[judges]]` | Does not run (only for growing the libraries) |

So with a subscription and no image API key, draw the figure in the
subscription's own app (ChatGPT or Gemini), save it as PNG, and let Figo turn
it into editable SVG:

```text
pi                                    # then: /figo-edit figure.png, and choose "convert to SVG only"
figo edit figure.png --svg-only --agent codex     # the same, unattended, with Codex
```

The result is an edit pack under `packs/edit/` with `figure.svg` and its PDF,
PNG, and draw.io exports.

## Optional: formulas

Formulas in the SVG are typeset with XeLaTeX and dvisvgm. Without them a
figure writes formulas as plain text and the report says so.

```bash
sudo apt install texlive-xetex dvisvgm fonts-liberation tex-gyre fonts-texgyre fonts-texgyre-math   # Linux
```

On Windows, install [TeX Live](https://tug.org/texlive/); Figo finds it on
`PATH`.

## Troubleshooting

| What you see | What to do |
|---|---|
| `figo` or `pi` is not recognized | Open a new terminal; activate `.venv` again; check `pi --version` |
| `new runs inside pi: type /figo-paper ... there` | The default agent is pi: run it inside pi, or add `--agent <name> --no-ask` |
| `new with an external agent asks no questions: pass --no-ask` | Add `--no-ask` (for `figo edit`, `--svg-only`) |
| `figo doctor` says the browser is missing | `playwright install chromium` (Linux: also `sudo .venv/bin/playwright install-deps chromium`) |
| `figo doctor` says pi's version does not match | `npm install -g --ignore-scripts @earendil-works/pi-coding-agent@1.10.0` |
| `npm warn EBADENGINE` while installing DSH | Node is older than DSH wants; install Node 24.22.3 or newer |
| `dsh web`: `EADDRINUSE ... 127.0.0.1:3080` | Another DSH web holds the port (on Windows, possibly one inside WSL, forwarded by `wslrelay.exe`). Stop it, or run `dsh web --port 3090` |
| `dsh plugin ... add` fails on pnpm | `npm install -g pnpm`. (`corepack enable pnpm` needs administrator rights on Windows, where Node is under `Program Files`) |
| DSH web has no `/figo-` commands | The plugin is installed per profile: run the plugin step in §5b for the profile you start |
| `no image model configured` with a subscription | `/figo-paper` needs an image model's API key; see [Using a subscription](#using-a-subscription-instead-of-api-keys) for what runs without one |
| CodeBuddy prints `Authentication required` | Run `codebuddy`, type `/login`, and sign in |
| `Activate.ps1 cannot be loaded` | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, or call `.venv\Scripts\figo` directly |
| `figo library pull` is rate-limited | Set `MODELSCOPE_API_TOKEN`, or `HF_TOKEN` with `--hub huggingface` |
