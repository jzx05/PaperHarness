"""A new poster run directory (figo.poster.pack's layout) from a paper and its settled content.

The caller brings what the spec phase settles (design §21.3; not built yet):
the header, the first fragments, and the frozen spec. This module crops the
paper's figures, extracts its text for the agent and the faithfulness review,
fills the chosen template's header, and copies the fonts the template names.
"""

from __future__ import annotations

import contextlib
import io
import json
import re
import shutil
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from figo.fonts.faces import FONTS_DIR
from figo.poster.compile import card_ids
from figo.poster.crops import crop_figures
from figo.poster.pack import PosterPack

TEMPLATES = Path(__file__).resolve().parent / "templates"
# Header placeholders, e.g. {{TITLE}}; card slots are {{CARD:<id>}}.
_PLACEHOLDER = re.compile(r"\{\{([A-Z_]+)\}\}")
_FONT = re.compile(r"url\('assets/fonts/([^']+)'\)")


def templates() -> list[str]:
    return sorted(p.parent.name for p in TEMPLATES.glob("*/template.html"))


def create_run(
    root: Path,
    *,
    pdf: Path,
    template: str,
    header: Mapping[str, str],
    fragments: Mapping[str, str],
    spec: Mapping[str, Any],
) -> PosterPack:
    """Make the run at ``root``, which must not exist.

    Args:
        pdf: The paper; its figures become ``figures/fig<N>.png``.
        template: A folder name under ``templates/`` (see :func:`templates`).
        header: A value for each of the template's header placeholders; an
            image placeholder names a file in ``figures/``.
        fragments: Each card's first fragment.

    Raises:
        ValueError: If ``root`` exists, or the template, header, or cards do
            not match.
    """
    root = root.resolve()
    if root.exists():
        raise ValueError(f"{root} exists")
    if template not in templates():
        raise ValueError(
            f"no template '{template}'; templates: {', '.join(templates())}"
        )
    page = (TEMPLATES / template / "template.html").read_text(encoding="utf-8")
    wanted = set(_PLACEHOLDER.findall(page))
    if missing := wanted - set(header):
        raise ValueError(f"the header lacks {', '.join(sorted(missing))}")
    if (cards := set(card_ids(page))) != set(fragments):
        raise ValueError(f"the template's cards are {', '.join(sorted(cards))}")
    figures = {f"figures/fig{c.label.split()[1]}.png": c.png for c in crop_figures(pdf)}
    for key, value in header.items():
        if value.startswith("figures/") and value not in figures:
            raise ValueError(f"{key}: {value} was not cropped from {pdf.name}; "
                             f"cropped: {', '.join(figures)}")  # fmt: skip

    (root / "cards").mkdir(parents=True)
    (root / "figures").mkdir()
    for path, png in figures.items():
        (root / path).write_bytes(png)
    (root / "paper.md").write_text(paper_text(pdf), encoding="utf-8")
    fonts = root / "assets" / "fonts"
    fonts.mkdir(parents=True)
    for name in sorted(set(_FONT.findall(page))):
        shutil.copyfile(FONTS_DIR / name, fonts / name)
    page = _PLACEHOLDER.sub(lambda m: header.get(m.group(1), m.group(0)), page)
    (root / "template.html").write_text(page, encoding="utf-8")
    for card, text in fragments.items():
        (root / "cards" / f"{card}.html").write_text(text + "\n", encoding="utf-8")
    (root / "levers.json").write_text("{}\n", encoding="utf-8")
    (root / "poster_spec.json").write_text(
        json.dumps(spec, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return PosterPack.open(root)


def paper_text(pdf: Path) -> str:
    """The paper's text as Markdown, what every statement on a card must come from."""
    import pymupdf
    import pymupdf4llm

    with pymupdf.open(pdf) as document:
        # pymupdf4llm prints parser notes to stdout, which belongs to the CLI.
        with contextlib.redirect_stdout(io.StringIO()):
            return pymupdf4llm.to_markdown(document, use_ocr=False, show_progress=False)
