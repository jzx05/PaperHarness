# Exemplar retrieval

To add your own figures and posters to the libraries, see
[library-contributing.md](library-contributing.md).

The style session uses `find_exemplars` to pick a set of figures for each direction from the exemplar library ([design.md](design.md) §9). This document records what retrieval aims at and the approaches it does not use, with the reasons.

## Goals

Retrieval results are ranked by these priorities:

1. **Same layout**: `structure` matches the direction's layout.
2. **Well drawn**: refined, rich, little text.
3. **Consistent style**: the colours and drawing approach are close to what the agent is after, and the figures in a set are close to each other.
4. **Same topic**: ideally it also covers a similar method, but only as a reference.

Topic comes last because the style session borrows the drawing approach, not the content (PaperBanana found the same: matching on layout is more useful than matching on topic). FigureForge's retrieval is topic-first (CLIP and BM25 matching paper titles and abstracts), a different goal from ours, so it was not copied.

## Not used: scoring by a vision model

A vision model could give each figure a fixed "how well drawn" score (1 to 5 each for refinement, richness and legibility) to add during retrieval. Retrieval does not do this because the score cannot tell the figures apart: everything in the library is a good figure someone kept by hand, so they differ little in "how well drawn", and the scores crowd into the same one or two bands. What you judge by is whether the style fits this particular query, and a fixed score that never looks at the query cannot capture that.

## Not used: matching palettes to the figures you liked

- **Approach tried**: compare the palette (12 hues × light and vivid, 24 shares in all) of a liked figure against every figure's palette in the library, then fuse with the text ranking via RRF (weight 0.5). The palette barely distinguishes "do you like it"; lightness, whitespace, ink, edge density and stroke width distinguish even less.
- **Why it is not used**: the liked figures come from the exemplar library in the first place, so their distance to their own palette is 0 and they are always ranked first. Each direction's set then picks up the liked originals and the directions' styles converge.
- **What retrieval does**: `find_exemplars` ranks on text and layout only (`search()` has no `liked` argument). `preferences/preferences.md` is written by the user by hand. `figo library index` and the library's `palette` field exist, and nothing ranks by them.
