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

from figo.figure.pipeline import create_pack
from figo.figure.spec import FigureSpec
from figo.figure.toolkit import FigureToolkit
from figo.pack import FigureOptions, Pack
from tests.unit_tests.helpers import DEMO_DIR, REPO_ROOT, TOY_PAPER, spec_data

#: One image model, never reached: :func:`fake_image_model` answers for it.
TEST_CONFIG = """
[image]
directions = 1

[[image.models]]
api = "openai"
base_url = "https://images.example/v1"
model = "test-image"
api_key = "sk-test"

[icons]
online = false
"""


@pytest.fixture(autouse=True)
def isolated_home(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> Path:
    """Keep packs and config out of the user's data; configure a fake image model.

    The home is its own temporary directory, so a test's ``tmp_path`` stays empty.
    """
    home = tmp_path_factory.mktemp("home")
    (home / "config.toml").write_text(TEST_CONFIG, encoding="utf-8")
    monkeypatch.setenv("FIGO_HOME", str(home))
    return home


@pytest.fixture(autouse=True)
def offline_drawio_viewer(monkeypatch: pytest.MonkeyPatch) -> None:
    """Never download draw.io's viewer: use the checkout's copy if ``figo
    export`` fetched one, else report it missing, so a delivery's draw.io
    check says it was not checked."""
    from figo.figure import drawio_check

    cached = (
        REPO_ROOT / "cache" / "drawio" / f"viewer-{drawio_check.VIEWER.version}.min.js"
    )

    def viewer_script(transport: object = None) -> Path:
        if cached.is_file():
            return cached
        raise ValueError("draw.io's viewer is not downloaded (tests stay offline)")

    monkeypatch.setattr(drawio_check, "viewer_script", viewer_script)


@pytest.fixture(autouse=True)
def fake_image_model(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    """Every candidate is the demo's blueprint; the calls are recorded, nothing is sent."""
    from figo.figure import asset_tools, blueprint
    from figo.imagegen import ImageResult

    calls: list[dict[str, Any]] = []
    png = (DEMO_DIR / "blueprint.png").read_bytes()

    def generate(prompt: str, **kwargs: Any) -> ImageResult:
        calls.append({"prompt": prompt, **kwargs})
        model = kwargs["model"]
        return ImageResult(
            png,
            {
                "api": model.api,
                "model": model.model,
                "prompt": prompt,
                "size": "2400x800",
            },
        )

    monkeypatch.setattr(blueprint, "generate_image", generate)
    monkeypatch.setattr(asset_tools, "generate_image", generate)
    return calls


@pytest.fixture
def make_pack(tmp_path: Path) -> Callable[..., Pack]:
    """Create a pack from the toy idea; ``spec`` (a dict) is written and frozen."""
    counter = iter(range(1000))

    def build(spec: dict[str, Any] | None = None, **options: Any) -> Pack:
        root = tmp_path / f"pack{next(counter)}"
        pack = create_pack(TOY_PAPER, options=FigureOptions(**options), root=root)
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
        reviewer: Any = None,
        **assets: Any,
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
            trace_path=pack.state_dir / "trace.jsonl",
            reviewer=reviewer,
            **assets,
        )
        created.append(toolkit)
        return toolkit

    yield build
    for toolkit in created:
        toolkit.close()


@pytest.fixture
def measure(renderer, tmp_path: Path) -> Callable[[str], object]:
    """Measure SVG source in the browser and return its scene."""
    from figo.canvas.svg import annotate_indices, parse_svg

    def run(svg: str):
        output = renderer.render_svg(
            annotate_indices(svg), base_dir=tmp_path, rasterize=False
        )
        assert output.error is None, output.error
        return parse_svg(svg, output.measured)

    return run
