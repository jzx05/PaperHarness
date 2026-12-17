# Adding your own figures and posters to the libraries

Figo draws better when it can look at figures and posters it should learn
from. The **exemplar library** (`library/paper/`) holds method figures from
other papers; the style session reads them before a blueprint is drawn. The
**poster library** (`library/poster/`) holds conference posters; the poster
task reads them to pick a look. Both are filled from the public dataset by
`figo library pull`, and you can add your own on top.

Everything goes in through one folder and one command:

```bash
figo library add path/to/my-figures
```

The command checks the whole folder first and lists every problem it finds;
nothing is written until the folder is clean. A working example is in
[examples/library-contribution/](../examples/library-contribution/): try
`figo library add examples/library-contribution` and look at what it adds.

## 1. Pick the pictures

Add only pictures you would want your own figure or poster to look like:
clean, rich, readable, good colors. Everything you add comes in **kept**,
so runs use it right away.

| | Method figure | Poster |
|---|---|---|
| What | The figure that explains a paper's method (usually Figure 1 or 2) | The paper's conference poster |
| Crop | The figure alone: no caption text, page margins, or neighbouring figures | The whole poster, edge to edge |
| Size | At least 600 px wide; 1200–2400 px is best | At least 800 px on the longer side; about 2400 px is best |
| Format | PNG, JPEG, or WebP (stored as PNG) | PNG, JPEG, or WebP (stored as JPEG, longer side 2400 px) |
| License | One that lets you share it (e.g. CC-BY-4.0, CC0); you must name it | The same |

A figure rendered from the paper's PDF at 200–300 dpi is usually sharp
enough. A screenshot of a thumbnail is not.

## 2. Lay out the folder

```text
my-figures/
  library.json        the records: one per picture
  figures/            method figures
  posters/            posters
```

The subfolder names are only a convention; each record names its picture's
path inside the folder.

## 3. Write `library.json`

```json
{
  "source": "my-lab",
  "figures": [ { ... one record per figure ... } ],
  "posters": [ { ... one record per poster ... } ]
}
```

`source` names your collection: lowercase letters, digits, `-`, `.`, `_`.
Every picture gets the id `<source>/<name>`. `paperbanana-ref`,
`figurebench-dev`, and `figo-ref` are figo's own sources and cannot be used.

### What to read from a method figure

| Field | Required | What to write |
|---|---|---|
| `name` | yes | A short id for the figure, unique in the folder: `transformer-overview` |
| `image` | yes | Its path in the folder: `figures/transformer-overview.png` |
| `paper` | yes | The paper's title. A run never uses figures from its own paper, matched by this title |
| `caption` | yes | The figure's caption as the paper prints it |
| `license` | yes | The license of the picture, as an SPDX id: `CC-BY-4.0`, `CC0-1.0`, `MIT` |
| `text` | recommended | The method section the figure illustrates, a few paragraphs (kept up to 2,400 characters). Retrieval matches a new paper against this text and the caption, so a figure without it is found less often |
| `topics` | optional | 1–3 of `agent_reasoning`, `vision_perception`, `generative_learning`, `science_applications`, primary first |
| `structure` | optional | How the figure is composed, one of the ids below |
| `url`, `venue` | optional | Where the paper is (arXiv, OpenReview) and where it appeared: `ICLR 2026` |
| `analysis` | optional | How the figure is drawn, in the shape `figo library analyze` writes (below). Leave it out and let the command read it |

The structure ids, as the labeler reads them:

| `structure` | The figure looks like |
|---|---|
| `stage_panels` | side-by-side framed panels, one per stage or part, read in order |
| `stacked_rows` | horizontal bands stacked top to bottom, e.g. training above inference |
| `pipeline_with_inset` | a main flow plus a zoomed-in breakout of one module |
| `method_shaped` | drawn in the method's own shape: a loop, branches that fork or merge, a hub with spokes |
| `linear_pipeline` | one row of stages without panels or an inset |
| `comparison` | prior methods and ours, or conditions, side by side |
| `hierarchy` | levels or a tree, coarse to fine |
| `other` | none of the above |

### What to read from a poster

| Field | Required | What to write |
|---|---|---|
| `name`, `image`, `paper`, `license` | yes | As for a figure |
| `abstract` | recommended | The paper's abstract (kept up to 2,000 characters); retrieval matches against it |
| `topics` | optional | As for a figure |
| `layout` | optional | How the page is laid out, one of the ids below |
| `columns` | optional | How many main columns of cards, 1–8. A poster is filed under its layout only when both `layout` and `columns` are given |
| `url`, `venue` | optional | As for a figure |
| `analysis` | optional | How the poster is drawn; leave it out and let the command read it |

Orientation (portrait or landscape) and the original size are read from the
picture.

| `layout` | The poster looks like |
|---|---|
| `columns` | columns of about equal width, cards stacked in each, read column by column |
| `wide_center` | one column clearly wider than the others, holding the main figure |
| `hero_band` | a full-width band, usually the method figure, with columns above or below it |
| `rows` | horizontal rows of panels across the poster, read row by row |
| `other` | none of the above |

## 4. Add, then let the judge read the rest

```bash
figo library add my-figures              # checks the folder, then adds it
figo library label                       # topics and structure of figures that have none
figo library poster label                # layout, columns, and topics of posters that have none
figo library analyze                     # how each new figure is drawn, once
figo library poster analyze              # how each new poster is drawn, once
figo library list                        # what the library now holds
```

The four reading steps ask the judge model in `config.toml` (`[[judges]]`)
and cost one question per few pictures; skip a step whose fields you already
wrote. An analysis follows the `read-exemplar` skill
(`figo/figure/skills/read-exemplar/SKILL.md`) for figures and the
`read-poster` skill (`figo/poster/skills/read-poster/SKILL.md`) for
posters: composition, visual vocabulary, palette, depth and finish, text,
arrows.

Running `figo library add` on the same folder again replaces its records
and keeps the labels and analyses read since. Your additions stay in your
own `library/`; a later `figo library pull` replaces only the dataset's own
records.

## Sharing them

To have your pictures in the public dataset, open a
[library contribution](https://github.com/jzx05/PaperHarness/issues/new?template=library.yml)
issue that links your folder (or an archive of it) and names the license of
every picture. The maintainers add it with `figo library add` and publish
the next export.
