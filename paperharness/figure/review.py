"""Visual review: a fresh reviewer looks at the rendered figure before the agent stops.

When the draw session's figure passes the gate and the agent wants to stop
(``finish`` or the end of its turn), :meth:`FigureToolkit.critique` asks a
:data:`Reviewer` about the latest render and the spec (``docs/design.md``
§11). The reviewer sees no blueprint, no history, and no SVG: only what a
reader would see, and what the figure must show. Its points go back to the
agent, which answers each with ``answer_review`` (fixed, or declined with a
reason: the reviewer cannot see the blueprint the user chose) and stops again,
which asks for the next round. After :data:`MAX_REVIEW_ROUNDS` rounds, a round
without points, or a reviewer that fails, the agent may stop. The review never
decides success; the gate does.

Rounds land in ``pack.json`` (``review``) and the report.
"""

from __future__ import annotations

import asyncio
import json
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from paperharness.figure.spec import FigureSpec, spec_markdown
from paperharness.pack import Pack
from paperharness.tools.base import ToolResult, tool, tool_error
from paperharness.utils.logging import get_logger

logger = get_logger("review")

#: Review rounds per figure; PaperBanana's scores rose up to three (§11).
MAX_REVIEW_ROUNDS = 3
#: Points one round may raise: the few that matter most.
MAX_POINTS = 6

#: Reviews a render (PNG bytes) against the spec; returns its points, the most
#: important first. Raising means no review this time.
Reviewer = Callable[[bytes, FigureSpec], list[str]]

REVIEW_PROMPT = """\
You review the method figure of a machine-learning paper before it is
published. Open `render.png` (the figure as a reader sees it) and `spec.md`
(what it must show). Judge only what a careful reader would notice:

- meaning: a component, arrow, or label that misstates the spec, an arrow
  pointing the wrong way, a flow that is hard to follow;
- clarity: what the eye should find first, crowded or cramped regions,
  labels hard to read, a reading direction that breaks;
- beauty: unbalanced spacing, clashing or meaningless colors, inconsistent
  sizes, outlines, or corner radii.

Overlaps, text inside frames, and arrow endpoints are checked by machine;
leave them out. Give at most {max_points} points, the most important first,
each one sentence that names the object and what to change. If nothing
matters, give none.

Answer with a JSON array of strings and nothing else, e.g.
["The encoder's label is hard to read on its dark fill; lighten the fill."]
"""


class ReviewAnswer(BaseModel):
    """How the drawing agent dealt with one point of the review."""

    model_config = ConfigDict(extra="forbid")

    point: int = Field(ge=1, description="The point's number, as the review gave it.")
    action: Literal["fixed", "declined"]
    reason: str = Field(
        "", description="What you changed, or why not (required when declined)."
    )


def parse_points(text: str) -> list[str]:
    """The points of a reviewer's answer: the last JSON array of strings in it.

    Raises:
        ValueError: If the answer holds no such array.
    """
    # Try every "[" from the last: a bracket inside a point ("U(I)[S_K]")
    # does not decode, and the array around it does.
    decoder = json.JSONDecoder()
    starts = [index for index, char in enumerate(text) if char == "["]
    for start in reversed(starts):
        try:
            value, _ = decoder.raw_decode(text, start)
        except json.JSONDecodeError:
            continue
        if isinstance(value, list) and all(isinstance(item, str) for item in value):
            return [item.strip() for item in value if item.strip()][:MAX_POINTS]
    raise ValueError(f"the review holds no JSON array of points: {text[:200]!r}")


def review_message(points: list[str], round_index: int) -> str:
    """What the drawing agent is told about one round of review."""
    listed = "\n".join(f"{index}. {point}" for index, point in enumerate(points, 1))
    return (
        f"Visual review, round {round_index} of {MAX_REVIEW_ROUNDS}. A reviewer who "
        "sees only the render and the spec (not the blueprint) raised these points:\n"
        f"{listed}\n"
        "Fix the ones that make the figure better; keep the gate passing. Then "
        "answer every point with `answer_review` (fixed, or declined with the "
        "reason, e.g. that the blueprint the user chose has it so) and stop again."
    )


class ClaudeReviewer:
    """A :data:`Reviewer` that asks a fresh Claude Code session with one tool, Read.

    It uses the same relay as the drawing agent (``settings.json``), so it
    needs no key of its own.
    """

    def __init__(self, *, model: str | None = None, effort: str = "low") -> None:
        self._model = model
        self._effort = effort

    def __call__(self, render: bytes, spec: FigureSpec) -> list[str]:
        with tempfile.TemporaryDirectory(prefix="paperharness-review-") as scratch:
            folder = Path(scratch)
            (folder / "render.png").write_bytes(render)
            (folder / "spec.md").write_text(spec_markdown(spec), encoding="utf-8")
            return parse_points(asyncio.run(self._ask(folder)))

    async def _ask(self, folder: Path) -> str:
        import claude_agent_sdk as sdk

        from paperharness.planner.claude_code import session_environment

        options = sdk.ClaudeAgentOptions(
            cwd=str(folder),
            model=self._model,
            tools=["Read"],
            allowed_tools=["Read"],
            setting_sources=[],
            env=session_environment(self._effort),
        )
        texts: list[str] = []
        prompt = REVIEW_PROMPT.format(max_points=MAX_POINTS)
        async for message in sdk.query(prompt=prompt, options=options):
            texts += [
                str(getattr(block, "text", ""))
                for block in getattr(message, "content", None) or []
                if type(block).__name__ == "TextBlock"
            ]
            if (result := getattr(message, "result", None)) and isinstance(result, str):
                texts.append(result)
        return "\n".join(texts)


def rounds_of(meta: dict[str, Any]) -> list[dict[str, Any]]:
    """The review rounds recorded in ``pack.json``."""
    return list((meta.get("review") or {}).get("rounds") or [])


class Review:
    """The review rounds of one pack, and the drawing agent's tool to answer them."""

    def __init__(self, pack: Pack, reviewer: Reviewer | None) -> None:
        self._pack = pack
        self._reviewer = reviewer

    def critique(
        self, render: bytes | None, spec: FigureSpec | None, revision: int
    ) -> str | None:
        """The next round's message to the agent, or ``None`` to let it stop."""
        if self._reviewer is None or render is None or spec is None:
            return None
        rounds = rounds_of(self._pack.meta)
        if rounds and (open_points := _unanswered(rounds[-1])):
            return (
                f"Answer point(s) {', '.join(map(str, open_points))} of the visual "
                "review with `answer_review` first, then stop again."
            )
        # A revision reviewed already, or the rounds used up: nothing more to ask.
        if len(rounds) >= MAX_REVIEW_ROUNDS or (
            rounds and rounds[-1]["revision"] == revision
        ):
            return None
        entry: dict[str, Any] = {"revision": revision, "points": [], "answers": []}
        try:
            entry["points"] = self._reviewer(render, spec)
        except Exception as exc:  # the review is advice: a failure lets the agent stop
            logger.warning("visual review failed: %s", exc, exc_info=True)
            entry["error"] = f"{type(exc).__name__}: {exc}"
        rounds.append(entry)
        self._pack.update(review={"rounds": rounds})
        if not entry["points"]:
            return None
        return review_message(entry["points"], len(rounds))

    @tool(readonly=True)
    def answer_review(self, answers: list[ReviewAnswer]) -> ToolResult:
        """Answer points of the latest visual review: fixed, or declined with the reason. Answer every point, then stop again.

        Args:
            answers: One per point you dealt with.
        """
        rounds = rounds_of(self._pack.meta)
        if not rounds or not rounds[-1]["points"]:
            return tool_error("no_review", "There is no review to answer.")
        latest = rounds[-1]
        count = len(latest["points"])
        problems = [
            f"point {a.point}: the review has {count} point(s)"
            for a in answers
            if a.point > count
        ] + [
            f"point {a.point}: say why you declined it"
            for a in answers
            if a.action == "declined" and not a.reason.strip()
        ]
        if problems:
            return tool_error("invalid_answer", "; ".join(problems))
        given = {entry["point"]: entry for entry in latest["answers"]}
        given.update({a.point: a.model_dump() for a in answers})
        latest["answers"] = [given[point] for point in sorted(given)]
        self._pack.update(review={"rounds": rounds})
        return ToolResult(data={"unanswered": _unanswered(latest)})


def _unanswered(entry: dict[str, Any]) -> list[int]:
    answered = {answer["point"] for answer in entry.get("answers", [])}
    return [n for n in range(1, len(entry.get("points", [])) + 1) if n not in answered]
