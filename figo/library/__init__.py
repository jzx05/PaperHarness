"""The exemplar library: method figures of other papers, retrieved by topic and structure.

A figure is easier to draw well when the image model sees how related
papers drew theirs: PaperBanana gives its generator ten retrieved
references, and swapping its reference pool for a larger one raised its
score from 4.62 to 7.88 (``research/paperbanana_bench_2026-11.md``). The
library (``library/paper/``) stores such figures with their caption and
method text, labeled by topic and structure (:mod:`.taxonomy`);
:mod:`.search` finds the ones
that fit a new figure, and the figure task hands them to the image model.

Independent of the figure task: an exemplar is a picture with text, a
source, and labels.

Beside it, :mod:`.posters` keeps other papers' conference posters under
``library/poster/``, labeled by orientation, layout, and topic, for the
poster task.
"""
