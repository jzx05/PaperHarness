# draw.io viewer

`viewer-static.min.js` is draw.io's viewer, the script diagrams.net embeds
diagrams with. figo draws its draw.io exports with it in Chromium and compares
them with the figure (`figo/figure/drawio_check.py`), and runs draw.io's
graph engine from it to hang edge labels on their edges
(`figo/figure/drawio_engine.py`, `docs/drawio.md`). It is
kept here because diagrams.net serves only its current viewer, at an address
without a version: a copy in the checkout lets every clone check offline, at
the same version.

| | |
|---|---|
| Version | 32.7.5 (`EditorUi.VERSION` in the file) |
| Source | https://viewer.diagrams.net/js/viewer-static.min.js, fetched 2026-11-23 |
| SHA-256 | `e6223a15cdd7df2012b618102456360747844c6c7e8f2c7be692bb4b4eea541f` (pinned in `drawio_engine.py`) |
| License | Apache License 2.0 (`LICENSE`), © JGraph Ltd; components it bundles keep the notices inside the file |

To move to a newer viewer: download it from the source above, replace the
file, put its version and SHA-256 here and in `VIEWER` in `drawio_engine.py`,
then export a passed pack (`figo export <pack>`) and look at it.
