"""The edit flow announces its long steps before they run."""

from __future__ import annotations

from types import SimpleNamespace

from figo.edit import pipeline as edit_flow
from figo.session.events import enter, leave


def test_reconstruct_announces_its_stage(monkeypatch, tmp_path) -> None:
    seen: list[tuple[str, dict]] = []

    def reconstruct(pack, events):
        enter(events, "reconstruct")
        leave(events, "reconstruct")
        return {}

    monkeypatch.setattr(edit_flow, "_reconstruct", reconstruct)
    edit_flow.run(
        SimpleNamespace(root=tmp_path),
        asker=None,
        svg_only=True,
        events=lambda kind, data: seen.append((kind, data)),
    )

    assert ("stage", {"stage": "reconstruct"}) in seen
    assert ("stage", {"stage": "reconstruct", "done": True}) in seen


def test_revise_announces_its_stage(monkeypatch, tmp_path) -> None:
    seen: list[tuple[str, dict]] = []

    def revise(pack, asker, events, request):
        enter(events, "edit")
        leave(events, "edit")
        return {}

    monkeypatch.setattr(edit_flow, "_revise", revise)
    edit_flow.run(
        SimpleNamespace(root=tmp_path),
        asker=None,
        events=lambda kind, data: seen.append((kind, data)),
    )

    assert ("stage", {"stage": "edit"}) in seen
    assert ("stage", {"stage": "edit", "done": True}) in seen
