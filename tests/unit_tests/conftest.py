"""Shared fixtures for offline unit tests (no browser, no network, no model)."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from paperharness.canvas.render import NullRenderer
from paperharness.session.runner import prepare_workspace
from paperharness.tasks import RunConfig, get_task_spec, get_toolkit
from paperharness.tools.profile import get_profile
from tests.unit_tests.helpers import TOY_PAPER, UnsetArgs


@pytest.fixture
def figure_toolkit(tmp_path: Path) -> Iterator[Callable[..., object]]:
    """Build a figure toolkit (null renderer) on a fresh workspace holding ``svg``."""
    created = []

    def build(
        svg: str | None = None,
        *,
        profile: str = "inspect",
        paper: bool = False,
        **options: object,
    ):
        spec = get_task_spec("figure")
        merged = spec.parse_options(UnsetArgs(), options)
        workspace, loaded = prepare_workspace(
            spec,
            tmp_path / "ws",
            options=merged,
            paper_file=TOY_PAPER if paper else None,
        )
        if svg is not None:
            workspace.write_source(svg)
        config = RunConfig(
            task="figure",
            run_tag="test",
            run_dir=tmp_path / "run",
            profile=get_profile(profile),
            options=merged,
            paper=loaded,
        )
        toolkit = get_toolkit(
            "figure",
            workspace=workspace,
            config=config,
            renderer=NullRenderer(),
            trace_path=tmp_path / "trace.jsonl",
        )
        created.append(toolkit)
        return toolkit

    yield build
    for toolkit in created:
        toolkit.close()


@pytest.fixture
def poster_toolkit(tmp_path: Path) -> Iterator[Callable[..., object]]:
    """Build a poster toolkit on a fresh workspace holding ``html``.

    Uses the null renderer unless ``renderer`` is given.
    """
    created = []

    def build(
        html: str | None = None,
        *,
        profile: str = "inspect",
        paper: bool = False,
        renderer: object | None = None,
        **options: object,
    ):
        spec = get_task_spec("poster")
        merged = spec.parse_options(UnsetArgs(), options)
        workspace, loaded = prepare_workspace(
            spec,
            tmp_path / "poster-ws",
            options=merged,
            paper_file=TOY_PAPER if paper else None,
        )
        if html is not None:
            workspace.write_source(html)
        config = RunConfig(
            task="poster",
            run_tag="test",
            run_dir=tmp_path / "run",
            profile=get_profile(profile),
            options=merged,
            paper=loaded,
        )
        toolkit = get_toolkit(
            "poster",
            workspace=workspace,
            config=config,
            renderer=renderer or NullRenderer(),
            trace_path=tmp_path / "poster-trace.jsonl",
        )
        created.append(toolkit)
        return toolkit

    yield build
    for toolkit in created:
        toolkit.close()
