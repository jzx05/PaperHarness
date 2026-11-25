"""One edit round's drawing: gpt-image repaints the plan's regions, the edit
is pasted back and checked.

:func:`draw` draws one edit and, while it fails the checks, draws it again
from the same plan, up to :data:`RETRIES` more times, the enabled models in
turn. Everything is kept in the round's folder, failures too::

    request/prompt.txt                         what every attempt sends, with
    request/canvas.png                         the image, if it was scaled or padded
    <n>-raw.png                                attempt n's answer, as the model gave it
    <n>.png                                    attempt n pasted back into the image

and every attempt (model, time, shift, findings) goes to the round's record
(``round.json``, :class:`~figo.edit.pack.RoundRecord`).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import httpx

from figo.edit import checks, pixels
from figo.edit.checks import Finding
from figo.edit.pack import RoundRecord
from figo.edit.plan import Plan
from figo.imagegen import ImageModel, generate_image
from figo.ocr import read_text
from figo.planner.base import Consult
from figo.utils.images import encode_png, open_rgb
from figo.utils.io import write_bytes_atomic, write_text_atomic
from figo.utils.logging import get_logger

logger = get_logger("edit")

#: Redraws of an edit that fails the checks.
RETRIES = 2

Emit = Callable[[str, Any], None]


def compose_prompt(plan: Plan) -> str:
    """The image model's prompt: the plan's changes, in its words, and its style."""
    changes = "\n".join(
        f"{n}. {c.target}: {c.edit}" for n, c in enumerate(plan.changes, 1)
    )
    keep = sorted({t for c in plan.changes for t in c.keep})
    style = plan.style.strip().rstrip(".。")
    lines = [
        "Edit this figure. Change only what is listed below, and keep everything "
        "else exactly as it is: the layout, the other elements, the text, the lines.",
        f"The figure's style: {style}. Whatever you add or change must match it."
        if style
        else "",
        f"Changes:\n{changes}",
        "Keep these texts exactly as written: " + ", ".join(f"'{t}'" for t in keep)
        if keep
        else "",
    ]
    return "\n\n".join(filter(None, lines)) + "\n"


@dataclass
class Edit:
    """A round's edit, as it stands after its last attempt."""

    #: The last attempt pasted back into the image; ``None`` if it drew nothing.
    image: Path | None = None
    findings: list[Finding] = field(default_factory=list)
    attempts: int = 0

    @property
    def passed(self) -> bool:
        return self.image is not None and not self.findings


def draw(
    image: Any,
    plan: Plan,
    models: Sequence[ImageModel],
    consult: Consult,
    folder: Path,
    *,
    events: Emit | None = None,
    transport: httpx.BaseTransport | None = None,
) -> Edit:
    """Draw and check the edit ``plan`` asks for; files go to ``folder``."""
    canvas = pixels.canvas_for(image.width, image.height)
    regions = [c.box for c in plan.changes]
    canvas_png = encode_png(pixels.on_canvas(image, canvas))
    prompt = compose_prompt(plan)
    sent = folder / "request"
    # The canvas is the version's own image unless it had to be scaled or padded.
    if (canvas.width, canvas.height) != image.size:
        write_bytes_atomic(sent / "canvas.png", canvas_png)
    write_text_atomic(sent / "prompt.txt", prompt)
    record = RoundRecord(folder)
    # The same events as the blueprint's candidates, so pi shows the same live
    # line: ✓ once the edit passed, ✗ with why an attempt failed.
    emit = events or (lambda kind, data: None)
    emit("drawing", {"total": 1, "what": "edit", "models": [m.model for m in models]})
    edit = Edit()
    for attempt in range(1, 2 + RETRIES):
        model = models[(attempt - 1) % len(models)]
        result = generate_image(
            prompt, aspect_ratio=canvas.width / canvas.height, model=model,
            images=[("figure.png", canvas_png)],
            canvas=(canvas.width, canvas.height), transport=transport,
        )  # fmt: skip
        edit.attempts = attempt
        entry: dict[str, Any] = {
            "attempt": attempt, "model": model.model,
            "seconds": result.provenance.get("elapsed_s"),
        }  # fmt: skip
        if result.png is None:
            edit.image, edit.findings = (
                None,
                [Finding("model", f"no image: {result.error}")],
            )
        else:
            entry["raw"] = write_bytes_atomic(
                folder / f"{attempt}-raw.png", result.png
            ).name
            edited = pixels.from_canvas(open_rgb(result.png), canvas, image.size)
            dx, dy = pixels.shift(image, edited, regions)
            entry["shift"] = [round(dx, 2), round(dy, 2)]
            # Undo the model's small move, so the pasted region meets its surroundings.
            pasted = pixels.paste(image, pixels.align(edited, dx, dy), regions)
            edit.image = write_bytes_atomic(
                folder / f"{attempt}.png", encode_png(pasted)
            )
            entry["image"] = edit.image.name
            edit.findings = _rules(image, pasted, plan, regions, (dx, dy))
            # The judge only sees what the rules let through.
            if not edit.findings:
                edit.findings = _judged(consult, plan, image, regions, edit.image)
        entry["findings"] = [f.message for f in edit.findings]
        record.add("attempts", entry)
        if edit.passed:
            emit("candidate", {"name": "edit", "image": str(edit.image)})
            break
        emit(
            "candidate",
            {"name": "edit", "attempt": attempt, "error": edit.findings[0].message},
        )
        logger.info("edit try %d: %s", attempt, "; ".join(entry["findings"]))
    emit("candidates", {})
    return edit


def _rules(
    image: Any, pasted: Any, plan: Plan, regions: list[Any], shift: tuple[float, float]
) -> list[Finding]:
    """The rule checks of one pasted edit."""
    findings = checks.shift_findings(*shift, image.size)
    for change in plan.changes:
        findings += checks.text_findings(
            change,
            read_text(pixels.crop(image, change.box)),
            read_text(pixels.crop(pasted, change.box)),
        )
    return findings


def _judged(
    consult: Consult, plan: Plan, image: Any, regions: list[Any], edited: Path
) -> list[Finding]:
    """The judge's findings; a judge that gives no verdict fails the edit."""
    labels = [c.id for c in plan.changes]
    before = pixels.marked(image, regions, labels)
    after = pixels.marked(open_rgb(edited.read_bytes()), regions, labels)
    try:
        return checks.judge(consult, plan, before, after)
    except Exception as exc:  # noqa: BLE001 — the bridge or the answer; either fails closed
        return [Finding("judge", f"the judge gave no verdict: {exc}")]
