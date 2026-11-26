"""Visual review: a fresh reviewer looks at the rendered figure before the agent stops.

When the draw session's figure passes the gate and the agent wants to stop
(``finish`` or the end of its turn), :meth:`FigureToolkit.critique` asks a
:data:`Reviewer` about the latest render and the spec (``docs/design.md``
§11). The reviewer sees no blueprint, no history, and no SVG: only what a
reader would see, and what the figure must show.

Each point is major or minor. Only major points (the figure misstates the
method, or a reader cannot follow or read it) go back to the agent, which
answers each with ``answer_review`` (fixed, or declined with a reason: the
reviewer cannot see the blueprint the user chose) and stops again, which asks
for the next round. Minor points (polish) go to the report for the user: on
the runs of 2026-11-19 every round raised polish points, so no review ever
ended on its own and it took over a third of the draw time. After
:data:`MAX_REVIEW_ROUNDS` rounds, a round without major points, or a reviewer
that fails, the agent may stop. The review never decides success; the gate
does.

Rounds land in ``pack.json`` (``review``: ``points`` are the major ones the
agent answers, ``notes`` the minor ones) and the report.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from figo.figure.pack import Pack
from figo.figure.spec import FigureSpec, spec_markdown
from figo.planner.base import Consult
from figo.tools.base import ToolResult, tool, tool_error
from figo.utils.logging import get_logger

logger = get_logger("review")

#: Review rounds per figure. PaperBanana's scores kept rising to three (§11);
#: five leaves room to clear major points without turning review into a loop.
MAX_REVIEW_ROUNDS = 5
#: Points one round may raise: the few that matter most.
MAX_POINTS = 6


@dataclass(frozen=True)
class Point:
    """One point of a review: what to change, and whether it blocks stopping."""

    text: str
    #: Major points go back to the agent; minor ones only to the report.
    major: bool


#: Reviews a render (PNG bytes) against the spec; returns its points, the most
#: important first. Raising means no review this time.
Reviewer = Callable[[bytes, FigureSpec], list[Point]]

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

Rate each point:
- "major": the figure misstates the method (a missing or wrong component,
  arrow, or label; an arrow pointing the wrong way), or a reader cannot
  follow the flow or read a label;
- "minor": the figure is correct and readable, and the point would polish
  it (spacing, balance, colors, consistent sizes or strokes).

Answer with a JSON array of objects and nothing else, e.g.
[{{"severity": "major", "point": "The arrow from the encoder points back into it; point it at the decoder."}},
 {{"severity": "minor", "point": "The encoder's fill is darker than its neighbors; lighten it."}}]
"""


class ReviewAnswer(BaseModel):
    """How the drawing agent dealt with one point of the review."""

    model_config = ConfigDict(extra="forbid")

    point: int = Field(ge=1, description="The point's number, as the review gave it.")
    action: Literal["fixed", "declined"]
    reason: str = Field(
        "", description="What you changed, or why not (required when declined)."
    )


def parse_points(text: str) -> list[Point]:
    """The points of a reviewer's answer: the last JSON array of points in it.

    A point is ``{"severity": ..., "point": ...}``; a bare string, or a
    severity other than ``minor``, counts as major, so a point never slips
    past the agent because the reviewer misspelled its rating.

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
        if isinstance(value, list) and all(map(_is_point, value)):
            points = [_point(item) for item in value]
            # A reviewer that ignores the limit is cut to its first points,
            # which it was asked to rank first.
            return [point for point in points if point.text][:MAX_POINTS]
    raise ValueError(f"the review holds no JSON array of points: {text[:200]!r}")


def _is_point(item: Any) -> bool:
    return isinstance(item, str) or (
        isinstance(item, dict) and isinstance(item.get("point"), str)
    )


def _point(item: str | dict[str, Any]) -> Point:
    if isinstance(item, str):
        return Point(item.strip(), major=True)
    return Point(item["point"].strip(), major=item.get("severity") != "minor")


def review_message(points: list[str], round_index: int, notes: int) -> str:
    """What the drawing agent is told about one round of review."""
    listed = "\n".join(f"{index}. {point}" for index, point in enumerate(points, 1))
    noted = (
        f" ({notes} minor point(s) went to the report for the user; leave them.)"
        if notes
        else ""
    )
    return (
        f"Visual review, round {round_index} of {MAX_REVIEW_ROUNDS}. A reviewer who "
        "sees only the render and the spec (not the blueprint) found these major "
        f"problems:{noted}\n{listed}\n"
        "Fix them with small edits; keep the gate passing. Then answer every point "
        "with `answer_review` (fixed, or declined with the reason, e.g. that the "
        "blueprint the user chose has it so) and stop again."
    )


class ConsultReviewer:
    """A :data:`Reviewer` that asks an agent's fresh session
    (:meth:`~figo.planner.base.Planner.consultant`)."""

    def __init__(self, consult: Consult) -> None:
        self._consult = consult

    def __call__(self, render: bytes, spec: FigureSpec) -> list[Point]:
        files = {"render.png": render, "spec.md": spec_markdown(spec).encode("utf-8")}
        return parse_points(
            self._consult(REVIEW_PROMPT.format(max_points=MAX_POINTS), files)
        )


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
        rounds = self._pack.review_rounds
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
        entry: dict[str, Any] = {
            "revision": revision,
            "points": [],
            "notes": [],
            "answers": [],
        }
        try:
            points = self._reviewer(render, spec)
        except Exception as exc:  # the review is advice: a failure lets the agent stop
            logger.warning("visual review failed: %s", exc, exc_info=True)
            entry["error"] = f"{type(exc).__name__}: {exc}"
        else:
            entry["points"] = [point.text for point in points if point.major]
            entry["notes"] = [point.text for point in points if not point.major]
        rounds.append(entry)
        self._save(rounds)
        if not entry["points"]:
            return None
        return review_message(entry["points"], len(rounds), len(entry["notes"]))

    # Readonly: it leaves the figure as it is, so it needs no render; the
    # review rounds in pack.json are written only by the stopping agent.
    @tool(readonly=True)
    def answer_review(self, answers: list[ReviewAnswer]) -> ToolResult:
        """Answer points of the latest visual review: fixed, or declined with the reason. Answer every point, then stop again.

        Args:
            answers: One per point you dealt with.
        """
        rounds = self._pack.review_rounds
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
        self._save(rounds)
        return ToolResult(data={"unanswered": _unanswered(latest)})

    def _save(self, rounds: list[dict[str, Any]]) -> None:
        self._pack.update(review={"rounds": rounds})


def _unanswered(entry: dict[str, Any]) -> list[int]:
    answered = {answer["point"] for answer in entry.get("answers", [])}
    return [n for n in range(1, len(entry.get("points", [])) + 1) if n not in answered]
