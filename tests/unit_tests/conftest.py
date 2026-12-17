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

from figo.canvas.checks import SCENE_CHECKS
from figo.canvas.render import Renderer
from figo.figure.pack import FigureOptions, Pack
from figo.figure.pipeline import create_pack
from figo.vector.gate import FigureContext
from figo.vector.toolkit import FigureToolkit
from tests.unit_tests.fake_planner import FakeBridge, FakePlanner
from tests.unit_tests.helpers import DEMO_DIR, TOY_PAPER, spec_data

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
def no_pi_connection(monkeypatch: pytest.MonkeyPatch) -> None:
    """A command that runs in pi gets a quiet fake bridge, never the real one.

    ``figo new|resume|edit`` and ``figo poster new|resume`` connect before
    their handler runs. The real :func:`figo.planner.pi.connect` points fd 1
    at stderr for the whole worker and reads pytest's captured stdin on a
    thread, which fails there. Tests that need their own bridge still set
    ``pi._bridge`` or replace ``pi.connect``.
    """
    from figo.planner import pi

    monkeypatch.setattr(pi, "_bridge", FakeBridge())


@pytest.fixture(autouse=True)
def fake_image_model(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    """Every candidate is the demo's blueprint; the calls are recorded, nothing is sent."""
    from figo.figure import candidates
    from figo.imagegen import ImageResult
    from figo.vector import asset_tools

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

    monkeypatch.setattr(candidates, "generate_image", generate)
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
    """Build a figure toolkit on a fresh pack holding ``svg``, judged by the
    scene checks and the region warning.

    ``spec=True`` freezes, in the pack, the spec that ``helpers.GOOD`` was drawn
    from (a paper pack has one; the gate checks only that it stays frozen); a
    dict freezes that spec. Uses the session's browser unless ``renderer`` is given.
    """
    created = []
    shared_renderer = renderer

    def build(
        svg: str | None = None,
        *,
        spec: bool | dict[str, Any] = False,
        renderer: Renderer | None = None,
        pack: Pack | None = None,
        **assets: Any,
    ) -> FigureToolkit:
        data = spec_data() if spec is True else (spec or None)
        pack = pack or make_pack(data)
        if svg is not None:
            pack.write_source(svg)
        toolkit = FigureToolkit(
            pack=pack,
            renderer=renderer or shared_renderer,
            paper=pack.paper(),
            checks=(*SCENE_CHECKS, "blueprint_regions"),
            check_context=FigureContext(base_dir=pack.root),
            trace_path=pack.state_dir / "trace.jsonl",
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


@pytest.fixture
def offline(monkeypatch: pytest.MonkeyPatch) -> Callable[..., FakeBridge]:
    """Drive agent phases from a tool-call script, with a fake pi bridge.

    ``offline(script)`` makes every planner a :class:`FakePlanner` replaying
    ``script`` (a JSON file) and every bridge :class:`FakeBridge`; the bridge
    answers questions with their recommended option unless
    ``offline(script, answers={...})`` says otherwise. A replay has nobody to
    ask, so the figure task runs without ``ask_user``, as a purely scripted run would
    (the question flow has its own tests).
    """
    import figo.figure.session as figure_session
    from figo.planner import base, pi

    def use(script: Path, answers: dict | None = None) -> FakeBridge:
        path = Path(script)
        bridge = FakeBridge(answers)

        def build(
            *,
            cwd: Path,
            run_dir: Path,
            phase: str,
            allow_bash: bool = False,
            allow_web: bool = False,
        ):
            return FakePlanner(
                path, phase=phase, transcript_path=run_dir / "transcript.jsonl"
            )

        monkeypatch.setattr(pi, "connect", lambda: bridge)
        monkeypatch.setattr(base, "build_planner", build)
        monkeypatch.setattr(figure_session, "build_planner", build)
        return bridge

    return use


@pytest.fixture
def quiet_asker(monkeypatch: pytest.MonkeyPatch) -> None:
    """A replayed figure run asks nobody: no asker, no ``ask_user`` tool."""
    import figo.cli.groups.figure as figure_cli

    monkeypatch.setattr(figure_cli, "_asker", lambda args, no_ask: None)
