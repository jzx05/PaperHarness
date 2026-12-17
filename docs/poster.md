# Making a poster

`/figo-poster` turns a paper into a one-page conference poster, printed to
`poster.pdf`. You settle what the poster says and pick its look; an agent
fills the cards while the browser measures them; a hard gate on the printed
poster decides when it is done. The design behind each step, and the
thresholds, are in [design.md §18](design.md#18-paper2poster).

## Start one

In pi:

```text
/figo-poster 2302.03004                      # an arXiv ID, a PDF, or a LaTeX project
/figo-poster packs/paper/<project>           # a paper you already drew a figure for
/figo-poster packs/poster/<name>             # go on with a poster pack
/figo-poster                                 # list the unfinished poster packs
```

In `figo web`, choose **New figure → Poster**, give the paper, and start.
The poster pack then appears under *Poster packs* on the left, and the board
shows each stage's pictures.

The paper must have a PDF: a poster's figures are cut from its pages, so an
idea alone is refused. Starting from a paper project reuses its extraction,
and lets you put Figo's method figure in the method cell.

Add `--no-ask` to take the recommended answers and template without being
asked.

## What happens

| Stage | You | Figo |
|---|---|---|
| **Brief** | Answer a few questions: portrait A0 or landscape, which figure fills the method cell, links the paper lacks. Confirm the outline | Reads the paper, writes what each card will say, and freezes it as the poster spec |
| **Style** | Pick one reference poster per layout direction, or none | Finds real conference posters of each layout in the poster library and writes the style they share |
| **Template** | Pick one of four previews, or ask for another set | Combines layout, card style, header bar, and palette into previews of your claims, measuring how much each card holds |
| **Fill** | Nothing, unless you step in or stop it | Writes each card, measures it in the browser, adjusts, and checks every sentence against the paper, until the gate passes; then prints `poster.pdf` and shows the last screenshot |

The style stage is skipped when the poster library is empty (run
`figo library pull` to fill it).

## The gate

The poster passes only when the printed page passes every check:
nothing outside the canvas or overlapping, every card filled to its bottom
without spilling, no text below the minimum size, every figure large enough
in its card, nothing clipped, no large gaps inside a card, every claim and
required figure of the spec present, no placeholder or LaTeX left, and one
page of the declared size. A failed check names the card and the amount, for
example how many pixels a card falls short.

If the fill runs out of rounds first, `poster.pdf` is still printed, but
the pack is marked `needs_decision` with what fell short;
`/figo-poster packs/poster/<name>` fills again from the current cards.

## What a poster pack holds

`packs/poster/<name>/`:

| File | What it is |
|---|---|
| `poster.pdf` | The poster |
| `poster.html`, `cards/` | The assembled page and each card's content |
| `poster_spec.json`, `header.json` | The frozen spec: each card's claims and numbers, the title, authors, links, and method figure |
| `notes/brief.md` | The outline you confirmed |
| `style.json`, `style/` | The induced style and the reference posters |
| `previews/` | Each round of template previews |
| `revisions/` | Each fill round's measurements, and the last screenshot |
| `faithfulness.json` | The check of every sentence against the paper |
| `sessions/` | Each agent session's record |
