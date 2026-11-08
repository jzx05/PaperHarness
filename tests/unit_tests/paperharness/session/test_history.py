"""Revision history persistence."""

from __future__ import annotations

from pathlib import Path

import pytest

from paperharness.session.history import RevisionHistory, sha256


def test_records_survive_reopening(tmp_path: Path) -> None:
    history = RevisionHistory(tmp_path)
    first = history.record(
        action="render",
        source_name="figure.svg",
        source=b"<svg/>",
        artifacts={
            "report.json": {"passed": True},
            "render.png": b"PNG",
            "note.txt": "hi",
        },
        summary={"passed": True},
        command={"tool": "render"},
    )
    assert first.index == 0
    assert first.source_sha256 == sha256(b"<svg/>")
    reopened = RevisionHistory(tmp_path)
    assert len(reopened) == 1
    assert reopened.read_json(0, "report.json") == {"passed": True}
    assert reopened.read_bytes(-1, "render.png") == b"PNG"
    assert reopened.read_bytes(0, "figure.svg") == b"<svg/>"


def test_missing_revisions_and_files(tmp_path: Path) -> None:
    history = RevisionHistory(tmp_path)
    with pytest.raises(LookupError):
        history.get()
    history.record(action="a", source_name="f.svg", source=b"x", artifacts={})
    with pytest.raises(LookupError):
        history.get(5)
    with pytest.raises(FileNotFoundError):
        history.path(0, "render.png")
