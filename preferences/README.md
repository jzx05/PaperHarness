# Favorites

Figures you like, as `*.png`: every run sends them to the image models as
style references (`figo/figure/style.py`). `/figo-pack favorite <pack>` adds a
pack's figure here.

Standing preferences in words come from two files, joined by
`style.preferences_text()` and carried by every image request:

- `preferences.md`, **generated**: the liked pictures' shared look. The first
  line is a hash of the pictures it came from; add, remove, or replace a
  picture and the next run writes it again. Edit `liked/`, not this file.
- `note.md`, **written by hand and never rewritten**: your own rules for the
  image models, like "neighboring modules take different hues". Reword it
  whenever you like; the next run picks it up.

`liked/` holds figures you like (PNG or JPG, the figure only). They are
never sent to the image models (only `*.png` directly in this folder are) and
not used to rank the style session's search (`docs/retrieval.md`). At the
start of a run, `figo/figure/preferences.py` shows the newest 12 to the
agent's model and writes what they share to `preferences.md`.
