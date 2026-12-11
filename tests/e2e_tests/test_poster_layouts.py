"""Every composed layout renders at its declared size, every card measured.

The parts come from Reel's paper2poster (see ``templates/README.md``); this
holds the port to figo's measure contract: one measurable card per slot, the
canvas the page declares, and no part that fails to load.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest

pytest.importorskip("playwright")

from figo.canvas.render import Renderer  # noqa: E402
from figo.fonts.faces import FONTS_DIR  # noqa: E402
from figo.poster import templates  # noqa: E402
from figo.poster.compile import card_ids, compose  # noqa: E402
from figo.poster.gate import lint_poster  # noqa: E402
from figo.poster.measure import canvas_px, render_poster  # noqa: E402

#: One small valid PNG: the Method figure these layouts pin in their markup.
PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d49484452000000010000000108020000009077"
    "53de0000000c4944415408d763f8cfc0000003010100 18dd8db0".replace(" ", "")
)


@pytest.mark.parametrize("layout", list(templates.LAYOUTS))
def test_every_layout_renders_with_one_measurable_card_per_slot(
    tmp_path: Path, layout: str
) -> None:
    orientation = templates.orientation_of(layout)
    page = templates.page(
        layout=layout,
        style="solid",
        titlebar=templates.TITLEBARS[orientation][0],
        theme="slate",
        scan="aside" if orientation == "landscape" else None,
    )
    (tmp_path / "figures").mkdir()
    (tmp_path / "figures" / "method.png").write_bytes(PNG)
    header = {
        key: (
            "figures/method.png"
            if "FIGURE" in key or "LOGO" in key or key.startswith("QR_")
            else key.title()
        )
        for key in re.findall(r"\{\{([A-Z_][A-Z0-9_]*)\}\}", page)
    }
    template = re.sub(r"\{\{([A-Z_][A-Z0-9_]*)\}\}", lambda m: header[m.group(1)], page)
    cards = card_ids(template)
    fragments = {
        card: "<p>One sentence of card text, long enough to occupy a line.</p>"
        for card in cards
    }
    filled, rejected = compose(template, fragments, {}, tmp_path / "figures")
    assert not rejected
    shutil.copytree(FONTS_DIR, tmp_path / "assets" / "fonts")
    path = tmp_path / "poster.html"
    path.write_text(filled, encoding="utf-8")

    with Renderer() as renderer:
        shot = render_poster(renderer, path)

    assert lint_poster(path) == []
    assert shot.size == canvas_px(filled)
    assert [card.id for card in shot.cards] == cards
    assert all(card.card.w > 0 and card.card.h > 0 for card in shot.cards)
