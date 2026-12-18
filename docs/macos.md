# Running Figo on macOS

Figo runs on macOS natively, on Apple silicon and Intel Macs, as it does on
Linux. Homebrew and uv install the tools it needs, and you open `figo web`
in your Mac's browser.

You need a recent macOS and about 10 GB of free disk for Figo, the browser,
TeX, and the libraries.

## 1. Install the tools

Install [Homebrew](https://brew.sh) if you do not have it, then in a
terminal:

```bash
xcode-select --install      # git and the command-line tools; skip if already installed
brew install uv node        # uv, and Node.js 22 or newer for pi
npm install -g --ignore-scripts @earendil-works/pi-coding-agent@1.10.0   # the pi version Figo is tested with
```

## 2. Set up Figo

Follow the [README's quick start](../README.md#quick-start), "1. Without
Docker":

```bash
git clone https://github.com/jzx05/PaperHarness.git && cd PaperHarness
uv sync --frozen --all-extras
.venv/bin/playwright install chromium       # the browser that renders and measures
cp figo/config.example.toml config.toml     # your image-model and vision-model keys
.venv/bin/figo doctor                       # checks every prerequisite and prints fixes
.venv/bin/figo library pull                 # the libraries and the devset, about 1.2 GB
pi install ./pi                             # register the pi extension
```

Chromium needs no extra libraries on macOS, so the `playwright install-deps`
step does not apply. Paths with non-ASCII characters, such as `科研项目`,
work.

## 3. Formulas (optional): TeX

Formulas in the SVG need XeLaTeX and dvisvgm, which MacTeX installs:

```bash
brew install --cask mactex-no-gui           # TeX Live, about 5 GB
docker/formula-fonts.sh ~/texmf             # STIX Two, New Computer Modern, Libertinus
```

Open a new terminal afterwards (MacTeX adds `/Library/TeX/texbin` to `PATH`),
or run `export PATH="/Library/TeX/texbin:$PATH"`. The default font set,
TeX Gyre Termes, and the sets `formula-fonts.sh` installs are found by TeX
file name, so they need no system font installation. The `liberation-sans`
set also needs Liberation Sans: `brew install --cask font-liberation`.
Without TeX, a figure simply writes formulas as plain text.

## 4. With Docker

[Docker Desktop for Mac](https://www.docker.com/products/docker-desktop/)
works with the README's "2. With Docker". `docker/figo-docker` asks Docker
for host networking (`--network host`), which Docker Desktop provides only
when **Enable host networking** is turned on under **Settings → Resources →
Network**; without it, `figo web` inside the container is not reachable from
the Mac's browser.

## 5. Open figo web

`figo web` prints a URL such as `http://127.0.0.1:3090/?token=...`; open it
in Safari or Chrome as it is. pi's notifications ("your turn", "run
finished") ring the terminal's bell in Terminal.app and VS Code's terminal,
and appear as notifications in terminals that understand OSC 777, such as
iTerm2 with notifications turned on.

## Troubleshooting

| What you see | What to do |
|---|---|
| `xelatex not found` or `dvisvgm not found` | `brew install --cask mactex-no-gui`, then open a new terminal or add `/Library/TeX/texbin` to `PATH` |
| `fontspec Error: The font "Liberation Sans" cannot be found` | `brew install --cask font-liberation`, or keep the default `tex-gyre-termes` set |
| `figo doctor` says the browser is missing or will not start | `.venv/bin/playwright install chromium`; the first launch may ask for permission in *System Settings → Privacy & Security* |
| `figo web` inside the container is not reachable | Turn on **Enable host networking** in Docker Desktop's settings, or run without Docker |
| `pi: command not found` after `npm install -g` | Check `npm config get prefix`; with `brew install node` the `bin` directory is `/opt/homebrew/bin`, already on `PATH` |
| Voice dictation (`alt+w` in pi) does nothing | It records through Linux's recorders and is not available on macOS; type instead |
