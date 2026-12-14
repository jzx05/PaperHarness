"""Residual rounds: once the gate passes, the regions where the render still
looks unlike the original go back to the agent, until none remain, the
rounds run out, a round stops paying, or the agent stops unchanged."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from figo.edit.reconstruct.feedback import MAX_RESIDUAL_ROUNDS, Residual

#: Five dark boxes, far enough apart to be five regions.
BOXES = [(60 + 180 * i, 160, 160 + 180 * i, 260) for i in range(5)]


def png(drawn: int) -> bytes:
    """A 960 x 480 picture with the first ``drawn`` of :data:`BOXES`."""
    image = Image.new("RGB", (960, 480), "white")
    pen = ImageDraw.Draw(image)
    for box in BOXES[:drawn]:
        pen.rectangle(box, fill=(40, 60, 140))
    out = io.BytesIO()
    image.save(out, format="PNG")
    return out.getvalue()


class FakePack:
    """The two things the critic reads and writes: the original and pack.json."""

    def __init__(self, root: Path) -> None:
        self.blueprint_path = root / "blueprint.png"
        self.blueprint_path.write_bytes(png(len(BOXES)))
        self.meta: dict[str, Any] = {}

    def update(self, **fields: Any) -> None:
        self.meta.update(fields)


def critic(tmp_path: Path) -> tuple[Residual, FakePack]:
    pack = FakePack(tmp_path)
    return Residual(pack, (1200, 600)), pack  # type: ignore[arg-type]


def test_a_faithful_render_stops_at_once(tmp_path) -> None:
    residual, pack = critic(tmp_path)
    assert residual(png(len(BOXES)), 3) is None
    (entry,) = pack.meta["residual_rounds"]
    assert entry == {"revision": 3, "share": 0.0, "regions": [], "stop": "clean"}


def test_regions_go_back_with_how_to_work_them(tmp_path) -> None:
    residual, pack = critic(tmp_path)
    message = residual(png(0), 3)
    assert message is not None
    assert "Residual round 1 of 3" in message and "compare_region" in message
    assert "blueprint [" in message
    (entry,) = pack.meta["residual_rounds"]
    assert entry["revision"] == 3 and entry["share"] > 0
    assert len(entry["regions"]) == 3 and "stop" not in entry
    # Stopping again on the same revision: the agent judged them noise.
    assert residual(png(0), 3) is None
    assert len(pack.meta["residual_rounds"]) == 1


def test_a_round_that_does_not_pay_ends_them(tmp_path) -> None:
    residual, pack = critic(tmp_path)
    assert residual(png(0), 3) is not None
    assert residual(png(0), 4) is None
    assert pack.meta["residual_rounds"][-1]["stop"] == "no_progress"


def test_the_rounds_run_out(tmp_path) -> None:
    residual, pack = critic(tmp_path)
    for drawn in range(MAX_RESIDUAL_ROUNDS):
        assert residual(png(drawn), drawn + 1) is not None
    assert residual(png(MAX_RESIDUAL_ROUNDS), 10) is None
    rounds = pack.meta["residual_rounds"]
    assert [bool(r["regions"]) for r in rounds] == [True] * MAX_RESIDUAL_ROUNDS + [
        False
    ]
    assert rounds[-1]["stop"] == "rounds"
    shares = [r["share"] for r in rounds]
    assert shares == sorted(shares, reverse=True)
