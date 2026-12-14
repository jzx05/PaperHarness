# Exemplar retrieval

The style session uses `find_exemplars` to pick a set of figures for each direction from the exemplar library ([design.md](design.md) §9). This document records what retrieval aims at, the approaches that were tried, and the plans for improving it.

## Goals

Retrieval results are ranked by these priorities:

1. **Same layout**: `structure` matches the direction's layout.
2. **Well drawn**: refined, rich, little text.
3. **Consistent style**: the colours and drawing approach are close to what the agent is after, and the figures in a set are close to each other.
4. **Same topic**: ideally it also covers a similar method, but only as a reference.

Topic comes last because the style session borrows the drawing approach, not the content (PaperBanana found the same: matching on layout is more useful than matching on topic). FigureForge's retrieval is topic-first (CLIP and BM25 matching paper titles and abstracts), a different goal from ours, so it was not copied.

## Tried and dropped: scoring by a vision model (2026-11-23)

The idea was to have a vision model give each figure a fixed "how well drawn" score (1 to 5 each for refinement, richness and legibility) to add during retrieval. It was dropped because the score cannot tell the figures apart: everything in the library is a good figure someone kept by hand, so they differ little in "how well drawn", and the scores crowd into the same one or two bands; what you judge by is whether the style fits this particular query, and a fixed score that never looks at the query cannot capture that. Both the code and the scores were deleted.

## Tried and dropped: matching palettes to the figures you liked (added 2026-11-23, deleted 2026-11-24)

- **Approach**: figures you liked in `preferences/liked/` were compared by palette (12 hues × light and vivid, 24 shares in all) against every figure's palette in the library, then fused with the text ranking via RRF (weight 0.5). The palette barely distinguishes "do you like it"; lightness, whitespace, ink, edge density and stroke width were tried too and were even weaker.
- **Why it was deleted**: the liked figures come from the exemplar library in the first place, so their distance to their own palette is 0 and they were reliably ranked first. In two recent real runs, each direction's set picked up the original figures from `liked/` (such as `2406.04339` and `ref_13`), and the directions' styles converged.
- **Now**: `find_exemplars` ranks on text and layout only (`search()` has no `liked` argument). `liked/` has been deleted; `preferences/preferences.md` is written by the user by hand. `figo library index` and the library's `palette` field remain, and nothing ranks by them.

## Possible later

Each later layer needs a clear reason before it is added:

1. **Suggested set**: in the style session, offer a set of figures close to one another by palette.
2. **Two-way BM25**: retrieve content (captions, method paragraphs) and drawing approach (the analysis) separately, then fuse with RRF.
3. **Image vectors**: add ONNX image vectors (onnxruntime is already installed) only once the palette alone is not enough.
