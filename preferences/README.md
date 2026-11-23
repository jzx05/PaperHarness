# Favorites

Figures you like, as `*.png`: every run sends them to the image models as
style references (`figo/figure/style.py`). `/figo-pack favorite <pack>` adds a
pack's figure here. Standing preferences in words go in `preferences.md`.

`liked/` holds figures whose colors you like (PNG or JPG, the figure only):
the style session's search moves library figures colored like them up
(`docs/retrieval.md`). They are never sent to the image models (only `*.png`
directly in this folder are). The serif labels and thick outlines of
`preferences.md` came from blueprint `c1` of the 2302.03004 comparison
(`evaluations/exemplar-ab/`).
