"""Harness profiles: which feedback and operations a session exposes to the agent.

Profiles form the ablation ladder for phase-1 experiments. The environment's
own verdict (deterministic checks on the final artifact) is computed the same
way under every profile; only what the agent sees and can call changes.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class HarnessProfile:
    """Feedback channels and operations available to the agent."""

    name: str
    #: Return the rendered PNG after each render.
    render_image: bool
    #: Return the scene summary and deterministic check findings.
    structured_report: bool
    #: Return a second image with object IDs and boxes drawn on the render.
    overlay: bool
    #: Register semantic edit operations on stable object IDs.
    semantic_ops: bool
    #: Refuse ``finish(status="success")`` while checks report errors.
    strict_finish: bool
    #: Report how full each poster panel and column is (``measure_fill``).
    #: Posters only; figures have no panels and ignore it.
    fill_report: bool = False
    #: Let the agent write files directly (native write tools, ``write_text_file``).
    #: Without it, semantic operations are the only way to change the source.
    direct_writes: bool = True
    summary: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable copy."""
        return asdict(self)


PROFILES: dict[str, HarnessProfile] = {
    profile.name: profile
    for profile in (
        HarnessProfile(
            name="code",
            render_image=False,
            structured_report=False,
            overlay=False,
            semantic_ops=False,
            strict_finish=False,
            summary="Write code; render reports only parse and render errors.",
        ),
        HarnessProfile(
            name="render",
            render_image=True,
            structured_report=False,
            overlay=False,
            semantic_ops=False,
            strict_finish=False,
            summary="Adds the rendered image after each render.",
        ),
        HarnessProfile(
            name="inspect",
            render_image=True,
            structured_report=True,
            overlay=True,
            semantic_ops=False,
            strict_finish=True,
            summary="Adds the object scene, check findings, an ID overlay, and a finish guard.",
        ),
        HarnessProfile(
            name="fill",
            render_image=True,
            structured_report=True,
            overlay=True,
            semantic_ops=False,
            strict_finish=True,
            fill_report=True,
            summary="Posters only: adds how full each panel and column is, with exact source to edit.",
        ),
        HarnessProfile(
            name="ops",
            render_image=True,
            structured_report=True,
            overlay=True,
            semantic_ops=True,
            strict_finish=True,
            fill_report=True,
            summary="Adds semantic edit operations addressed by stable object IDs.",
        ),
        HarnessProfile(
            name="ops_only",
            render_image=True,
            structured_report=True,
            overlay=True,
            semantic_ops=True,
            strict_finish=True,
            fill_report=True,
            direct_writes=False,
            summary="Semantic operations are the only way to change the source.",
        ),
    )
}


def get_profile(name: str) -> HarnessProfile:
    """Return a named profile."""
    try:
        return PROFILES[name]
    except KeyError:
        known = ", ".join(PROFILES)
        raise ValueError(
            f"unknown harness profile {name!r}; choose from {known}"
        ) from None
