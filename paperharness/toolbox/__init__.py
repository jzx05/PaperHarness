"""Docker toolbox for XeLaTeX + dvisvgm + fonts.

The toolbox image packages TeX Live 2025 with XeLaTeX, dvisvgm, and the font
families PaperHarness figures use. :func:`ensure_toolbox` builds the image if
missing and starts Docker Desktop if stopped. :func:`run_container` drives
the container with volume mounts.
"""

from paperharness.toolbox.docker import ensure_toolbox, run_container

__all__ = ["ensure_toolbox", "run_container"]
