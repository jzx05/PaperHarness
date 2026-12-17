"""The README's showcase: one real run's facts and pictures, committed under
``docs/assets/showcase/`` by ``examples/scripts/readme_replay/extract.py``."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

ASSETS = Path(__file__).resolve().parents[2] / "docs" / "assets" / "showcase"


def test_the_showcase_run_is_committed_as_facts_and_pictures() -> None:
    run = json.loads((ASSETS / "run.json").read_text(encoding="utf-8"))
    assert run["short"] == "CoPDT" and run["venue"] == "NeurIPS 2025"
    assert [c["name"] for c in run["candidates"]] == ["c1", "c2", "c3"]
    assert [c["chosen"] for c in run["candidates"]] == [False, False, True]
    assert sum(c["recommended"] for c in run["candidates"]) == 1
    assert run["model"] == "gemini-3-pro-image"
    for c in run["candidates"]:
        path = ASSETS / c["image"]
        assert path.stat().st_size <= 400_000
        with Image.open(path) as im:
            assert im.format == "JPEG" and im.width == 1600


def test_no_paper_text_is_committed() -> None:
    names = {p.name for p in ASSETS.iterdir()}
    pictures = {"c1.jpg", "c2.jpg", "c3.jpg", "replay.gif"}
    # The replay's edit and poster packs: an edit's two versions and a poster.
    pictures |= {"edit-before.jpg", "edit-after.jpg", "poster.jpg"}
    assert names <= {"run.json"} | pictures


def test_the_tour_s_pictures_are_small_jpegs() -> None:
    for name in ("edit-before.jpg", "edit-after.jpg", "poster.jpg"):
        path = ASSETS / name
        assert path.stat().st_size <= 400_000
        with Image.open(path) as im:
            assert im.format == "JPEG" and max(im.size) <= 1300


def test_the_replay_gif_is_sharp_small_and_moves() -> None:
    """Sharp on a retina screen: the README shows the GIF at its column's
    width (about 830 CSS px), so it needs about twice that in pixels or its
    text blurs. Small enough to load, and long enough to show the run."""
    path = ASSETS / "replay.gif"
    assert path.stat().st_size <= 5_000_000
    with Image.open(path) as im:
        assert im.format == "GIF" and im.width >= 1600
        frames = getattr(im, "n_frames", 1)
        playing = 0
        for i in range(frames):
            im.seek(i)
            playing += im.info.get("duration", 0)
    assert frames > 20 and playing >= 10_000
