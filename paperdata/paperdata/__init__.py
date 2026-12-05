"""Collect conference papers and their method figures into a reviewable dataset.

The stages are separate commands, each writing its result to disk, so a long
collection can stop and resume: ``roster`` (the official paper list),
``match`` (each paper's arXiv id), ``fetch`` (the LaTeX source), ``extract``
(sections, figures, captions), ``render`` (one PNG per figure), ``sample``
(the whole chain for a small set), ``gallery`` (the reviewer's page) and
``export`` (the figure task's ``test_meta.json`` shape).
"""
