# Running Figo on Windows

Figo runs natively on Windows 10 (version 2004 or later) and Windows 11:
Python, the browser that measures figures, pi, DSH, Codex, and WorkBuddy all
run there. Paths with non-ASCII characters, such as `科研项目`, work.

**Setting up a new machine:** follow [getting-started.md](getting-started.md),
which gives every step in PowerShell and sets up each agent. This page holds
what is particular to Windows, and the WSL2 alternative.

## What differs on Windows

- Figo's commands are in `.venv\Scripts\` (`figo.exe`, `playwright.exe`);
  activate the environment with `.venv\Scripts\Activate.ps1`.
- In pi, and in DSH phases that allow a shell, the agent's shell is
  PowerShell.
- External agents' MCP bridge uses a loopback TCP port (`127.0.0.1`, guarded
  by a per-run token) instead of a unix socket.
- npm installs CLIs as `.cmd` launchers. Figo finds them on `PATH`; for Codex
  it runs the `codex.exe` inside the npm package directly, because `cmd.exe`
  would strip the quotes from Figo's MCP settings.
- DSH installs plugins with pnpm. Install it with `npm install -g pnpm`:
  `corepack enable pnpm` needs administrator rights when Node is under
  `Program Files`.
- `pi install ./pi` records the checkout in
  `%USERPROFILE%\.pi\agent\settings.json`; the DSH plugin finds
  `.venv\Scripts\figo.exe` by itself (`FIGO_BIN` overrides it).

## Formulas and the exemplar library

- **Formulas** are typeset with XeLaTeX and dvisvgm. Install
  [TeX Live](https://tug.org/texlive/) for Windows and figo finds them on
  `PATH`; without them formulas are skipped and the report says so.
- **The exemplar library** is not in the repository: `figo library pull`
  fetches it. If a hub rate-limits anonymous downloads, set
  `MODELSCOPE_API_TOKEN` (or `HF_TOKEN` with `--hub huggingface`).

## Running inside WSL2

Figo also runs inside **WSL2** (Windows Subsystem for Linux): a real Linux
system that Windows runs beside itself. You need Windows 10 version 2004 or
later, or Windows 11, and about 10 GB of free disk for Linux, Figo, and the
libraries.

In **PowerShell, run as administrator**:

```powershell
wsl --install -d Ubuntu-24.04
```

Restart when it asks. Ubuntu then opens and asks for a Linux user name and
password; these are your own, separate from Windows. Check that it runs on
WSL version 2:

```powershell
wsl -l -v          # the VERSION column should say 2
```

From now on, every command runs in the **Ubuntu terminal** (Start menu →
Ubuntu, or `wsl` in PowerShell), not in PowerShell. Clone Figo into your
Linux home, `~`, not under `/mnt/c/...` (the Windows drive bridge is slow and
does not watch for changes), and follow the
[README's quick start](../README.md#quick-start) there. After `uv sync`
install Chromium's Linux libraries:

```bash
sudo .venv/bin/playwright install-deps chromium
```

WSL2 forwards `127.0.0.1` into Windows, so a `figo web` URL opens in Edge or
Chrome on Windows as it is. If not, start it with `--host 0.0.0.0` and use
the address from `hostname -I`. The Docker way (`docker/figo-docker`) is a
Linux shell script: run it from Ubuntu, not PowerShell.

## Troubleshooting

| What you see | What to do |
|---|---|
| `pi` is not recognized in PowerShell | Open a new terminal after `npm install -g`; check `pi --version` |
| `figo doctor` says pi is not installed | Install pi as above, or set `FIGO_PI` to the `pi.cmd` path |
| `figo doctor` says the browser is missing or will not start | `.venv\Scripts\playwright install chromium`, then run doctor again |
| `dsh web`: `EADDRINUSE ... 127.0.0.1:3080` | A DSH web inside WSL holds the port through `wslrelay.exe`; stop it, or run `dsh web --port 3090` |
| `corepack enable pnpm` fails with `EPERM` | Use `npm install -g pnpm` instead |
| Everything is very slow (WSL) | The checkout is under `/mnt/c/`; clone it again under `~` |
| WSL uses too much memory | Limit it in `%UserProfile%\.wslconfig` (`[wsl2]` then `memory=8GB`) and run `wsl --shutdown` |
| `docker` is not found in Ubuntu | Turn on WSL integration for your distribution in Docker Desktop |
