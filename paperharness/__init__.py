"""PaperHarness: turns a paper or an idea into an editable SVG method figure.

A coding agent (Claude Code by default) writes the figure spec and draws the
SVG. The harness owns everything around it: the pack of inputs and results,
revision history, rendering and measurement in the browser, deterministic
checks, and the hard gate that decides when the figure is done.
"""

__version__ = "0.0.1"
