"""Revision history persistence."""

from __future__ import annotations

from pathlib import Path

import pytest

from figo.session.history import RevisionHistory
from figo.utils.io import sha256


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


def test_delivery_keeps_the_images_of_the_revisions_worth_seeing(make_pack) -> None:
    from figo.vector.pipeline import REVISION_IMAGES, slim_revisions

    pack = make_pack()
    history = pack.history
    images = dict.fromkeys(REVISION_IMAGES, b"png")
    for action in ("baseline", "submit_layout", "edit", "edit", "edit", "edit"):
        history.record(action=action, source_name="figure.svg", source=b"<svg/>",
                       artifacts={**images, "report.json": {}})  # fmt: skip
    pack.update(residual_rounds=[{"revision": 3, "share": 0.02, "regions": []}])
    slim_revisions(pack, delivered=4)
    with_images = [r.index for r in history.all() if "render.png" in r.files]
    # start, layout, residual round, delivered, last
    assert with_images == [0, 1, 3, 4, 5]
    pruned = history.get(2)
    assert pruned.files == ["figure.svg", "report.json"]  # source and report stay
    assert not (history.directory(2) / "compare.png").exists()
    reloaded = type(history)(history.root)  # the manifest says the same
    assert reloaded.get(2).files == pruned.files
