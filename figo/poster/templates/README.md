# Poster templates

Each folder holds one frozen poster layout, `template.html`, which
`figo.poster.create.create_run` copies into a run with its header filled.

A template's contract with the fill loop (design §21.7):

- `@page { size: <w>px <h>px }`: the canvas the page is measured and printed at.
- `data-measure-role="poster"`, `"column"`, and `"card"` on those elements;
  each card carries `data-section="<id>"` and a `{{CARD:<id>}}` slot where its
  body goes.
- Header placeholders `{{NAME}}` (upper case), filled at run creation; one whose
  value starts with `figures/` names a cropped figure of the paper.
- Fonts only from `url('assets/fonts/<file>')`, a file in the checkout's
  `fonts/`; no network.

## portrait

Reel's paper2poster page (`reference/reel/paper2poster`; pv1 header, full
layout, solid style, slate theme, A0 portrait at 3178 x 4494 px; its
composition record stays in the page), with these changes:

- `@page` in px: Reel's 46.8 in is 4492.8 px, shorter than its 4494-px poster.
- No narration, keyboard, debug, QR, or logo chrome.
- Text in TeX Gyre Termes (the method figure's serif face) from `fonts/`,
  bundled instead of Reel's system Arial, which on Linux resolves to
  whatever stands in for it; KaTeX removed (fragments carry no math).
- Reel's `fit()` floored a card figure's height budget before taking the
  caption out of it, so a captioned wide figure came out narrower than the
  card; the image itself is floored at 91% of the card's width.
- `.stat-mini` tiles grow instead of clipping their labels.
- The measurement roles and one slot per card: problem, motivation,
  method-text, key-result, ablation-study, headline-numbers, takeaway.

It was generated once from Reel's composed page by a one-off script; edit it
directly from now on.
