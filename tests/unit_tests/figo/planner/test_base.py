"""The planner seam: pi is the only backend."""

from __future__ import annotations

from pathlib import Path

from figo.planner.base import build_planner
from figo.planner.pi import PiPlanner


def test_the_planner_is_pi(tmp_path: Path) -> None:
    planner = build_planner(cwd=tmp_path, run_dir=tmp_path, phase="spec")
    assert isinstance(planner, PiPlanner)
    assert planner._phase == "spec"
    assert planner._transcript_path == tmp_path / "transcript.jsonl"


