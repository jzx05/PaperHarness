# Poster conventions for PaperHarness

The harness measures the poster in a browser: panel boxes, overflow, font
sizes, and broken images. These conventions keep that measurement meaningful
and keep the HTML editable.

## Page

- The page is the element with `data-ph-canvas` (the template's
  `<main class="poster">`). Its CSS size is the printed page; do not change it.
- Everything must fit inside the page. Overflow is clipped in print and is
  reported as an error.

## Objects

| Role | Markup | Notes |
| --- | --- | --- |
| title | `<header id="title" data-ph-role="title">` | Title, authors, affiliations, optional logos. |
| panel | `<section id="panel-x" data-ph-role="panel">` | One message per panel, with an `<h2>` heading. Content must not overflow. |
| figure | `<figure id="figure-x" data-ph-role="figure">` | `<img src="assets/...">` plus `<figcaption>`. |

- IDs are stable and descriptive (`panel-method`, `figure-overview`); keep them when editing.
- `data-ph-source="s4"` cites the paper section (ID from `paper_outline`) a panel summarizes.

## Content

- Lead with the key message; aim for roughly 500 to 800 words in total.
- Prefer bullet lists and figures over paragraphs. Every number must appear in the paper.
- Reuse paper figures. `import_figure` copies a PaperHarness figure workspace
  into `assets/` and records its provenance; images the user placed in
  `assets/` may be used directly.

## Layout

- The template uses three columns of panels; change the column count or spans
  when the content calls for it, but keep the grid.
- Balance column heights; leave consistent gaps; align figure widths to columns.
- Keep panels as direct children of their column element. The harness measures
  fill per panel (content height over the height the layout gives it) and per
  column (how far down the last panel reaches); an empty column bottom or a
  stretched, half-empty panel counts as under-filled. The target is 90-100%.
- Body text 24 to 30 px, headings 36 to 44 px, title 56 to 72 px at the default
  page size (1684 px wide, printed A0).
