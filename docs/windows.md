# Running Figo on Windows

Figo runs on Windows inside **WSL2** (Windows Subsystem for Linux): a real
Linux system that Windows runs beside itself. Everything Figo needs, from
pi to the browser that measures figures, runs there as it does on Linux,
and you open `figo web` in your Windows browser. Figo does not run as a
native Windows program.

You need Windows 10 version 2004 or later, or Windows 11, and about 10 GB
of free disk for Linux, Figo, and the libraries.

## 1. Install WSL2 and Ubuntu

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
Ubuntu, or `wsl` in PowerShell), not in PowerShell.

## 2. Keep your work in Linux

Clone Figo into your Linux home, `~`, not under `/mnt/c/...`. Files on the
Windows drive are reached through a bridge that is many times slower and
does not watch for changes, so packs, the libraries, and the browser's
measuring all slow down there.

```bash
cd ~
```

To see your Linux files from Windows, open `\\wsl$\Ubuntu-24.04\home\<you>`
in Explorer, or run `explorer.exe .` in the Ubuntu terminal. Paths with
non-ASCII characters, such as `科研项目`, work.

## 3. Choose how to run Figo

Both ways from the [README's quick start](../README.md#quick-start) work
inside Ubuntu.

### Without Docker

Install the tools the quick start expects, then follow its steps
"1. Without Docker" in the Ubuntu terminal:

```bash
sudo apt update && sudo apt install -y git curl build-essential
curl -LsSf https://astral.sh/uv/install.sh | sh                  # uv, then open a new terminal
curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash -  # Node.js 22 for pi
sudo apt install -y nodejs
npm install -g --ignore-scripts @earendil-works/pi-coding-agent@1.10.0   # the pi version Figo is tested with
```

Chromium needs a few Linux libraries that a fresh Ubuntu lacks; install them
once after `uv sync`:

```bash
sudo .venv/bin/playwright install-deps chromium
```

### With Docker

Install [Docker Desktop](https://www.docker.com/products/docker-desktop/)
on Windows, and in its settings turn on **Use the WSL 2 based engine** and,
under **Resources → WSL integration**, your Ubuntu distribution. `docker`
then works in the Ubuntu terminal, and you follow "2. With Docker" there.
The `docker/figo-docker` script is a Linux shell script: run it from Ubuntu,
not from PowerShell.

## 4. Open figo web in your Windows browser

`figo web` prints a URL such as `http://127.0.0.1:3090/?token=...`. WSL2
forwards `127.0.0.1` from Windows into Linux, so open that URL in Edge or
Chrome on Windows as it is.

If the page does not load, WSL's networking may be set to not forward
`localhost`. Find Linux's address with `hostname -I` and start the server on
it, `figo web --host 0.0.0.0`, then open
`http://<that address>:3090/?token=...`. Anyone on your network who has the
token could then reach the page; prefer the forwarded `127.0.0.1`.

When pi runs in Windows Terminal, figo's notifications ("your turn", "run
finished") appear as Windows toasts.

## Troubleshooting

| What you see | What to do |
|---|---|
| `wsl --install` says the feature is unavailable | Turn on virtualization in the BIOS/UEFI, then **Virtual Machine Platform** and **Windows Subsystem for Linux** in *Turn Windows features on or off* |
| `figo doctor` says the browser is missing or will not start | `sudo .venv/bin/playwright install-deps chromium`, then `.venv/bin/playwright install chromium` |
| Everything is very slow | The checkout is under `/mnt/c/`; clone it again under `~` |
| WSL uses too much memory | Limit it in `%UserProfile%\.wslconfig` (`[wsl2]` then `memory=8GB`) and run `wsl --shutdown` |
| `docker` is not found in Ubuntu | Turn on WSL integration for your distribution in Docker Desktop |
| Voice dictation (`alt+w` in pi) finds no recorder | `sudo apt install pulseaudio-utils`: Windows 11's WSL passes the microphone to `parecord`. Where it does not, type instead |
