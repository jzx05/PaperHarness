"""Shared fixtures for the unit tests: offline, no network, no model.

Measurement needs a browser, as it does in the product; the session-scoped
``renderer`` fixture lives in ``tests/conftest.py``.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest

from paperharness.figure.pipeline import create_pack
from paperharness.figure.spec import FigureSpec
from paperharness.figure.toolkit import FigureToolkit
from paperharness.pack import FigureOptions, Pack
from tests.unit_tests.helpers import TOY_PAPER, spec_data


@pytest.fixture(autouse=True)
def isolated_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Keep packs and config out of the user's ``~/PaperHarness``, and keys out of reach."""
    home = tmp_path / "home"
    monkeypatch.setenv("PAPERHARNESS_HOME", str(home))
    monkeypatch.delenv("PAPERHARNESS_IMAGE_API_KEY", raising=False)
    return home


@pytest.fixture
def make_pack(tmp_path: Path) -> Callable[..., Pack]:
    """Create a pack from the toy idea; ``spec`` (a dict) is written and frozen."""
    counter = iter(range(1000))

    def build(spec: dict[str, Any] | None = None, **options: Any) -> Pack:
        root = tmp_path / f"pack{next(counter)}"
        pack = create_pack(
            TOY_PAPER, options=FigureOptions(**{"draft": False, **options}), root=root
        )
        if spec is not None:
            pack.spec_path.write_text(json.dumps(spec), encoding="utf-8")
            pack.freeze_spec(by="user")
        return pack

    return build


@pytest.fixture
def figure_toolkit(make_pack, renderer) -> Iterator[Callable[..., FigureToolkit]]:
    """Build a figure toolkit on a fresh pack holding ``svg``.

    ``spec=True`` freezes the spec that ``helpers.GOOD`` covers; a dict
    freezes that spec. Uses the session's browser unless ``renderer`` is given.
    """
    created = []
    shared_renderer = renderer

    def build(
        svg: str | None = None,
        *,
        spec: bool | dict[str, Any] = False,
        renderer: object | None = None,
        pack: Pack | None = None,
    ) -> FigureToolkit:
        data = spec_data() if spec is True else (spec or None)
        pack = pack or make_pack(data)
        if svg is not None:
            pack.write_source(svg)
        toolkit = FigureToolkit(
            pack=pack,
            renderer=renderer or shared_renderer,
            spec=FigureSpec.model_validate(data) if data else None,
            paper=pack.paper(),
            print_width_pt=pack.options.print_width_pt,
            trace_path=pack.state_dir / "trace.jsonl",
        )
        created.append(toolkit)
        return toolkit

    yield build
    for toolkit in created:
        toolkit.close()


@pytest.fixture
def measure(renderer, tmp_path: Path) -> Callable[[str], object]:
    """Measure SVG source in the browser and return its scene."""
    from paperharness.canvas.svg import annotate_indices, parse_svg

    def run(svg: str):
        output = renderer.render_svg(
            annotate_indices(svg), base_dir=tmp_path, rasterize=False
        )
        assert output.error is None, output.error
        return parse_svg(svg, output.measured)

    return run
