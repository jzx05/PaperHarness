"""Prompt sections shared by all tasks."""

from __future__ import annotations

from paperharness.tools.profile import HarnessProfile

OUTPUT_DISCIPLINE = [
    "Before each tool call, state in one sentence what you observed and what you will change.",
    "Do not re-read files you already read in this session unless they changed.",
    "Never edit files under `.paperharness/`; the harness owns them.",
    "Finish with `finish(status, summary)`. Do not keep talking after finishing.",
]


def feedback_section(profile: HarnessProfile) -> list[str]:
    """Describe what `render` returns under ``profile`` (must match the toolkit)."""
    lines = ["`render` records the current source as a new revision."]
    if profile.render_image:
        lines.append(
            "It returns the rendered image; look at it before deciding the next change."
        )
    else:
        lines.append(
            "It reports only whether the source parses and renders; you will not see the image."
        )
    if profile.structured_report:
        lines.append(
            "It also returns the object scene (IDs, roles, boxes) and check findings. "
            "`error` findings must be fixed; `warning` findings deserve a look."
        )
    if profile.overlay:
        lines.append("A second image overlays each object's ID and box on the render.")
    if profile.strict_finish:
        lines.append(
            "`finish` with status 'success' is refused while check errors remain."
        )
    return lines
