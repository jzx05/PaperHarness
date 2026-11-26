"""The edit flow announces its long steps and says where it ended."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from figo.edit import pipeline as edit_flow


def _events() -> list[tuple[str, dict]]:
    return []


def test_reconstruct_announces_its_stage(monkeypatch, tmp_path) -> None:
    seen: list[tuple[str, dict]] = []

    def reconstruct(pack, events):
        return {"svg_status": "passed", "report": "r.md"}

    monkeypatch.setattr(edit_flow, "_reconstruct", reconstruct)
    summary = edit_flow.run(
        SimpleNamespace(root=tmp_path),
        asker=None,
        svg_only=True,
        events=lambda kind, data: seen.append((kind, data)),
    )

    assert seen[0] == ("stage", {"stage": "reconstruct"})
    assert seen[-1] == ("stage", {"stage": "reconstruct", "done": True})
    assert summary["status"] == "passed"


def test_revise_announces_its_stage(monkeypatch, tmp_path) -> None:
    seen: list[tuple[str, dict]] = []

    def revise(pack, asker, events, request):
        return {"kept": 1, "image": "rounds/1/1.png"}

    monkeypatch.setattr(edit_flow, "_revise", revise)
    summary = edit_flow.run(
        SimpleNamespace(root=tmp_path),
        asker=None,
        events=lambda kind, data: seen.append((kind, data)),
    )

    assert seen[0] == ("stage", {"stage": "edit"})
    assert seen[-1] == ("stage", {"stage": "edit", "done": True})
    assert summary["status"] == "edited"


def test_a_failing_stage_is_still_closed(monkeypatch, tmp_path) -> None:
    seen: list[tuple[str, dict]] = []

    def reconstruct(pack, events):
        raise RuntimeError("boom")

    monkeypatch.setattr(edit_flow, "_reconstruct", reconstruct)
    with pytest.raises(RuntimeError, match="boom"):
        edit_flow.run(
            SimpleNamespace(root=tmp_path),
            asker=None,
            svg_only=True,
            events=lambda kind, data: seen.append((kind, data)),
        )

    assert ("stage", {"stage": "reconstruct", "done": True}) in seen
