# Fonts and formulas

A figure's text and its formulas share one family. Labels are drawn by the
browser from the canvas root's `font-family`; formulas are compiled by
XeLaTeX and turned into SVG paths by dvisvgm, so they do not depend on
whether the viewing machine has the font installed.

## The default face

The method figure's default is `tex-gyre-termes` (a Times-like serif):
labels and formulas are both set in TeX Gyre Termes (decided 2026-11-17,
replacing Liberation Sans). A blueprint still uses the image model's own
font; only the SVG switches to Termes.

- **It travels with the pack.** The canvas root's font stack is
  `PH Termes, TeX Gyre Termes, Times New Roman, serif`, and the
  `@font-face` rule in `<defs><style>` points `PH Termes` at the pack's
  `assets/fonts/`, so a figure does not depend on what the viewing machine
  has installed. The files ship in the package under `figo/fonts/data/`
  (GUST Font License, redistribution allowed) and are copied into the pack
  when drawing starts (`figo/fonts/faces.py`); a run needs neither TeX nor
  the network.
- **Converted to TrueType.** Termes ships as CFF-outline OpenType, and
  Chromium stores that as a Type 3 font when printing a PDF, which the gate
  rejects (conference PDF checkers such as IEEE PDF eXpress reject it too).
  The package therefore carries a version converted to TrueType quadratic
  outlines with fontTools (error under 1/1000 em; `figo/fonts/data/README.md`
  says how), which Chromium embeds as a subset TrueType font, so the text
  stays selectable.
- **Size.** The compiler measures the blueprint's font size and converts it
  by cap height: `× 0.716 / 0.662`, so capitals of both faces end up the
  same height.
- **Weight follows the blueprint.** Weight is measured from the ink (the
  median length of horizontal ink runs ÷ font size): a regular face sits
  around 0.09–0.11 em, bold at 0.15 and above; a text block over 0.13 is
  written `font-weight="bold"`, the rest regular.
- Text ink is near-black (RGB about 4, 9, 14), as measured; a slate gray like
  `#2d3748` makes the same strokes read thinner.

## Choosing the label face (reconstruction)

A method figure's labels are always Termes. A reconstruction
(`/figo-edit <image> --svg-only`) picks one of six label faces to match the
original's text and writes it to `layout.json`'s `font`; the chosen face is
copied into the pack's `assets/fonts/` and embedded with `@font-face`, so the
viewing machine does not need it.

| id | Face | Style | Files |
|---|---|---|---|
| `serif` (default/Roman) | TeX Gyre Termes (Times-like) | serif | `texgyretermes-*.ttf` |
| `latin-modern` | Latin Modern Roman (Computer Modern) | serif | `latinmodern-*.ttf` |
| `sans` | Arimo (Arial-like) | sans | `Arimo-*.ttf` |
| `dejavu-sans` | DejaVu Sans (matplotlib's default) | sans | `DejaVuSans*.ttf` |
| `carlito` | Carlito (Calibri-like) | sans | `Carlito-*.ttf` |
| `sans-modern` | Inter | sans, geometric | `Inter-*.ttf` |

The files live in the package under `figo/fonts/data/`, each with its
license; `serif` and `latin-modern` are Roman (serif) faces. Formulas are
still decided by the `--font` set, separately from the label face; when the
chosen label face has no matching math face, formulas stay Termes Math.

## Font sets

| Name | Style | Text face | Math face |
|---|---|---|---|
| `liberation-sans` | sans | Liberation Sans | Latin Modern Math, with letters and digits in Liberation Sans (upright, italic) |
| `stix-two` | serif | STIX Two Text | STIX Two Math |
| `latin-modern` | serif | Latin Modern Roman | Latin Modern Math |
| `new-computer-modern` | serif | New Computer Modern | New Computer Modern Math |
| `tex-gyre-termes` (default) | serif | TeX Gyre Termes | TeX Gyre Termes Math |
| `libertinus` | serif | Libertinus Serif | Libertinus Math |

Choosing a set:

```bash
figo new paper.pdf --font latin-modern
```

```toml
# config.toml
[font]
set = "tex-gyre-termes"
```

A wrong name fails on the command line before anything is paid for (exit
code 2). The chosen name is kept in `pack.json`'s `options.font`; it changes
only the formulas' font. A method figure's labels stay Termes; a
reconstruction's labels are chosen from the six by `layout.json`'s `font`
(see above). So with any other set, formulas and labels may differ; only the
default set makes them one family.

## How faces are loaded

A font set stores a name, not a path. `fontspec` accepts two kinds of name:
a family name fontconfig knows (`Liberation Sans`, `Latin Modern Math`), or
a file name TeX Live can find itself (`STIXTwoMath-Regular.otf`). Which one
works depends on how the distribution installed it.
`tests/unit_tests/figo/fonts` compiles one formula per set, so a set this
machine cannot load fails there instead of inside a paid drawing session.

`liberation-sans`'s math part: Latin Modern Math first (symbols, operators,
`\mathcal`, `\mathbb`), then `\mathup` and `\mathit` Latin letters, Greek
letters and digits are switched to Liberation Sans, so a variable such as
`\hat{y}_t`, Greek letters and `\text{...}` match the labels. Symbols still
come from Latin Modern Math and are slightly thinner than the letters.

## The flow

1. The spec session writes `$...$` into labels, e.g.
   `"Output $\hat{y}_t$"`, which goes into the image prompt. Without XeLaTeX
   on the machine, the spec session is not told to write formulas, and
   `submit_spec` rejects a spec that has them.
2. After the reconstruction session has written the shapes and text, one
   `place_formulas` call places the formulas that were in the original:
   each item gives `latex`, `into` (the id of the node it belongs to),
   `font_size` (the size of the text beside it), and `x`, `y`. The tool
   writes a nested `<svg>` scaled to that size into the right element of
   `figure.svg`; the agent never copies a fragment by hand. Placing the same
   formula into the same element again replaces it, which is how it is
   moved. Strokes scale with the letters, so a formula is as heavy as its
   labels.
   Why the agent does not paste them (changed 2026-11-17): one formula
   fragment is a few KB up to 27 KB; in one real run, 22 fragments came to
   179 KB, and the agent had to rewrite them along with the whole figure in
   one reply — the reply ran for 15 minutes, was cut off by the relay three
   times, and the session ended because of it.
3. Compiling: XeLaTeX produces an `.xdv`, dvisvgm turns it into an SVG of
   paths only (`--no-fonts --exact-bbox`), and the result is cached. Every id
   in the fragment is prefixed `ph-f<key>-`, so several formulas can share
   one SVG.

The cache is `<pack>/assets/tex/<hash>.svg`, where the hash is the first 16
hex digits of the sha256 of the formula (whitespace collapsed) plus the font
preset; it is also the fragments' id prefix. A changed preset changes the
hash, so a result compiled with an old font is never read back.

## System requirements

Formulas are optional. Without TeX Live a figure simply has none and
everything else runs; `place_formulas` returns `place_failed`.

```bash
sudo apt install texlive-xetex dvisvgm fonts-liberation tex-gyre fonts-texgyre fonts-texgyre-math
docker/formula-fonts.sh ~/texmf     # STIX Two, New Computer Modern, Libertinus
```

The apt packages cover the Liberation Sans, Latin Modern, and TeX Gyre Termes
sets. The other three sets' fonts come from `docker/formula-fonts.tsv`, a
manifest of TeX Live 2024 archives pinned by SHA-256;
`docker/formula-fonts.sh` downloads each, checks it, and copies only the
listed fonts into a TEXMF tree (`~/texmf` for one user; the full Docker image
uses `/usr/local/share/texmf`). This replaces `texlive-fonts-extra`, which
installs 1.7 GB for these 15 files. `tests/unit_tests/figo/fonts/test_formula_fonts.py`
checks that every face a set names is installed by apt or the manifest.

The `blueprint` Docker image has no TeX: a spec with formulas there is asked
to write those labels as plain text, and the reason names the missing
XeLaTeX. The `full` image has everything above.

## The gate

Formulas are not gated (since 2026-12-14): previously, when a figure was
drawn from a spec, the gate required every formula in the spec to be placed
with `place_formulas`; a reconstruction has no spec, the original's formulas
are laid out by the agent in its image's likeness, and text recall only
checks ordinary text lines.

Symbols in labels that have no `$`, such as `score < τ` on an arrow, are
written as text as usual.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `xelatex not found`, `dvisvgm not found` | install the packages above |
| `fontspec Error: The font "..." cannot be found` | a missing face: `fonts-liberation`, or run `docker/formula-fonts.sh ~/texmf` (the faces it installs are listed in `docker/formula-fonts.tsv`) |
| `XeLaTeX failed: ! Undefined control sequence. l.9 $\unknown` | the formula is wrong. The error reports only TeX's first error and the line it points at; fontspec's font-feature warnings are dropped |

## Limits

- Only inline math `$...$` is supported; `$$...$$` is not.
- Custom packages and preambles are not supported; do not write
  `\usepackage` inside a formula.
- With a non-default font set, label text is still sans.
