# Favorites

Figures you like, as `*.png`: every run sends them to the image models as
style references (`figo/figure/style.py`). `/figo-pack favorite <pack>` adds a
pack's figure here. Standing preferences in words go in `preferences.md`.

`liked/` holds figures you like (PNG or JPG, the figure only). They are
never sent to the image models (only `*.png` directly in this folder are), but
two things read them:

- the style session's search moves library figures colored like them up
  (`docs/retrieval.md`);
- at the start of a run, `figo/figure/liked.py` shows the newest 12 to the
  agent's model and writes what they share in a few sentences to
  `preferences.md`, which every image request carries. The first line of that
  file is a hash of the pictures it came from: add, remove, or replace a
  picture and the next run writes it again. The file is generated, so edit
  `liked/`, not the text. Without a pi consultant (the `scripted` planner) it
  is left as it is.
