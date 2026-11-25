"""The poster task (M11, design §21). Ported in part from ResearchStudio-Reel's
paper2poster and paper2assets (MIT, ``reference/reel/``), held to Figo's rules:
the browser measures, findings name the card and the amount, and every
threshold lives in :mod:`figo.poster.limits`.

- :mod:`~figo.poster.crops`: a paper's figures cropped from its PDF pages.
- :mod:`~figo.poster.spec`: the frozen poster spec and its coverage check.
- :mod:`~figo.poster.pack`: a run directory and all reads and writes of its state.
- :mod:`~figo.poster.create`: a new run from a paper and a template in ``templates/``.
- :mod:`~figo.poster.compile`: the page from the template, fragments, levers.
- :mod:`~figo.poster.measure`: how full each card is, measured in the browser.
- :mod:`~figo.poster.lint`: static checks of the page.
- :mod:`~figo.poster.gate`: the findings, from measurements, lint, and spec.
- :mod:`~figo.poster.loop`: one round of the fill loop.
- :mod:`~figo.poster.feedback`: the report and pictures the agent sees.
- :mod:`~figo.poster.faithful`: the review of the cards against the paper's text.
- :mod:`~figo.poster.prompts`, :mod:`~figo.poster.toolkit`,
  :mod:`~figo.poster.session`: the fill phase's prompts, tools, and runner.
"""
