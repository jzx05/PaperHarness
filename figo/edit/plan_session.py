"""The plan session of one edit round (``docs/edit.md``).

The agent reads the image and the user's request, asks what it cannot settle
(:meth:`PlanToolkit.ask_user`), writes ``rounds/N/plan.json``
(:mod:`figo.edit.plan`), checks its regions on the image
(:meth:`PlanToolkit.preview_regions`), and has the user confirm it
(:meth:`PlanToolkit.confirm_plan`). The gate (:meth:`PlanToolkit.verdict`)
holds the session until the user confirmed the plan, unchanged since, or
cancelled.

The agent writes only ``plan.json`` and ``questions.json``; the answers and
the confirmations go to the round's ``round.json``
(:class:`~figo.edit.pack.RoundRecord`), figo's own.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from figo.edit import SKILLS_DIR, Emit, pixels
from figo.edit.pack import EditPack, RoundRecord
from figo.edit.plan import Change, Plan, load_plan, not_english, plan_problems
from figo.figure.intent import Asker, Brief, Question, load_questions
from figo.ocr import TextBox
from figo.session.history import sha256
from figo.skills import SkillTools, catalog, phase_skills
from figo.tools.base import ToolResult, iter_tools, tool, tool_error
from figo.tools.common import FileAccess
from figo.tools.toolkit import Toolkit, Verdict
from figo.utils.images import image_size, open_rgb
from figo.utils.io import write_bytes_atomic, write_json_atomic

PHASE = "plan"
YES, CANCEL = "Yes, draw it", "Cancel this edit"


class PlanToolkit(Toolkit):
    """The plan session's tools and gate, for one round of one edit pack."""

    def __init__(
        self,
        *,
        root: Path,
        round_dir: Path,
        image: Path,
        request: str,
        lines: Sequence[TextBox],
        asker: Asker,
        trace_path: Path | None = None,
        events: Emit | None = None,
    ) -> None:
        self.root = root.resolve()
        self.round_dir = round_dir.resolve()
        self.plan_path = self.round_dir / "plan.json"
        self.questions_path = self.round_dir / "questions.json"
        self.regions_path = self.round_dir / "regions.png"
        access = FileAccess(
            base_dir=self.root,
            read_roots=(self.root,),
            write_roots=(self.plan_path, self.questions_path),
        )
        super().__init__(access=access, trace_path=trace_path, events=events)
        self.image = image
        self.size = image_size(image)
        self.request = request
        self.lines = list(lines)
        self.asker = asker
        self.record = RoundRecord(self.round_dir)
        if not self.plan_path.is_file():
            write_json_atomic(self.plan_path, Plan(request=request).model_dump())
        self.add_tools(iter_tools(SkillTools(phase_skills(SKILLS_DIR, PHASE))))
        self.add_tool(self.ask_user)
        self.add_tool(self.preview_regions)
        self.add_tool(self.confirm_plan)

    @property
    def last_confirmation(self) -> dict[str, Any]:
        """The user's last answer to the plan: ``yes`` (with the plan's hash),
        ``cancel``, or a correction; empty before the first."""
        confirmations = self.record.data["confirmations"]
        return confirmations[-1] if confirmations else {}

    @property
    def cancelled(self) -> bool:
        return self.last_confirmation.get("answer") == "cancel"

    def problems(self, plan: Plan) -> list[str]:
        return plan_problems(plan, self.request, self.size, self.lines)

    @tool
    def ask_user(self, question_id: str) -> ToolResult:
        """Ask the user one question from the round's questions.json and record the answer. Ask when you cannot tell what they mean, or a detail they left open would change the result: offer concrete options.

        Args:
            question_id: Id of a question in questions.json, written before the first ask.
        """
        try:
            questions = load_questions(self.questions_path)
        except ValueError as exc:
            return tool_error("bad_questions", str(exc))
        question = questions.get(question_id)
        if question is None:
            return tool_error(
                "unknown_question",
                f"no question {question_id!r} in questions.json",
                known=[q.id for q in questions.questions],
            )
        if foreign := not_english({
            "question": question.question, "why": question.why,
            **{f"options[{n}]": o for n, o in enumerate(question.options)},
        }):  # fmt: skip
            return tool_error("not_english", "\n".join(foreign))
        if (previous := self.record.data["answers"].get(question_id)) is not None:
            return ToolResult(data={"answer": previous, "note": "Already answered."})
        # A question may show pictures of this pack, e.g. regions.png from preview_regions.
        shown = []
        for name in question.images:
            path = (self.root / name).resolve()
            if not path.is_relative_to(self.root) or not path.is_file():
                return tool_error(
                    "bad_image", f"{name!r} is not a picture of this pack"
                )
            shown.append(str(path))
        answer = self.asker.ask(
            question.model_copy(update={"images": shown}), accepted=Brief()
        )
        self.record.answer(question_id, answer.answer)
        return ToolResult(data={"question_id": question_id, "answer": answer.answer})

    @tool
    def preview_regions(self) -> ToolResult:
        """Draw the regions of plan.json on the image, numbered by change, and list what keeps the plan from being drawn. Look at it before confirm_plan: each region holds its element whole and nothing beside it."""
        try:
            plan = load_plan(self.plan_path)
        except ValueError as exc:
            return tool_error("invalid_plan", str(exc))
        return ToolResult(
            data={"image": self.regions_path.relative_to(self.root).as_posix(),
                  "size": list(self.size), "problems": self.problems(plan)},
            images=[self._draw_regions(plan)],
        )  # fmt: skip

    @tool
    def confirm_plan(self) -> ToolResult:
        """Show the user your summary and the regions, and record their confirmation, correction, or cancellation. After a correction, update plan.json and call it again."""
        try:
            plan = load_plan(self.plan_path)
        except ValueError as exc:
            return tool_error("invalid_plan", str(exc))
        if problems := self.problems(plan):
            return tool_error("invalid_plan", "\n".join(problems))
        self._draw_regions(plan)
        answer = self.asker.ask(
            Question(
                id=f"q-plan-{len(self.record.data['confirmations']) + 1}",
                # The dialog holds the first paragraph: the regions' path, to open
                # them; the summary follows in the transcript.
                question=f"Is this the edit you want? Regions: {self.regions_path}\n\n"
                + plan.summary.strip(),
                why="Type what to change if not; the image model draws from this plan.",
                options=[YES, CANCEL],
                images=[str(self.regions_path)],
                reply="options_or_text",
            ),
            accepted=Brief(),
        )
        if answer.option == 0:
            digest = sha256(self.plan_path.read_bytes())
            self.record.add("confirmations", {"answer": "yes", "plan_sha256": digest})
            return ToolResult(data={"confirmed": True, "note": "Done: call finish."})
        if answer.option == 1:
            self.record.add("confirmations", {"answer": "cancel"})
            return ToolResult(
                data={"cancelled": True, "note": "The user cancelled: call finish."}
            )
        self.record.add("confirmations", {"answer": answer.answer})
        return ToolResult(data={
            "confirmed": False, "correction": answer.answer,
            "note": "Update plan.json with this correction and call confirm_plan again.",
        })  # fmt: skip

    def _draw_regions(self, plan: Plan) -> bytes:
        image = open_rgb(self.image.read_bytes())
        png = pixels.marked(image, plan.regions, plan.labels)
        write_bytes_atomic(self.regions_path, png)
        return png

    def verdict(self) -> Verdict:
        """Passes once the user confirmed plan.json, unchanged since, or cancelled."""
        findings = [] if self.cancelled else self._findings()
        return Verdict(
            passed=not findings,
            counts={"error": len(findings), "warning": 0, "info": 0},
            findings=findings,
        )

    def _findings(self) -> list[dict[str, Any]]:
        def error(check: str, message: str) -> dict[str, Any]:
            return {"check": check, "severity": "error", "message": message}

        try:
            plan = load_plan(self.plan_path)
        except ValueError as exc:
            return [error("plan", f"plan.json is invalid:\n{exc}")]
        found = [error("plan", p) for p in self.problems(plan)]
        confirmation = self.last_confirmation
        if confirmation.get("answer") != "yes":
            found.append(
                error("confirm", "Have the user confirm the plan with confirm_plan.")
            )
        elif sha256(self.plan_path.read_bytes()) != confirmation["plan_sha256"]:
            found.append(
                error(
                    "confirm",
                    "plan.json changed after the user confirmed it; call confirm_plan again.",
                )
            )
        return found


SYSTEM_PROMPT = """\
You plan one edit of a figure image with its user. The image model will
repaint only the regions you plan, from your words, so the plan must say
exactly what the user wants, including what they find hard to put into words.

Your files, in {round}:
- `plan.json`: the harness wrote `request` (the user's words; keep it). Fill
  `summary`, `style`, and `changes`, all in English whatever the request's
  language; the changes' fields:
{schema}
- `questions.json`, in English: `{{"questions": [...]}}` before your first `ask_user`;
  each question has `id` (`q-...`), `question`, `why`, 2-4 `options` (the one
  you recommend first, `recommended: 0`), and optionally `images`, paths of
  this pack such as `{round}/regions.png`.

Tools: `ask_user` puts one question to the user; `preview_regions` draws your
regions on the image and lists what keeps the plan from being drawn;
`confirm_plan` shows the user your summary and the regions, and records yes,
a correction, or cancel. You may not stop until the user confirmed the plan,
unchanged since, or cancelled. Then call `finish`.
"""

USER_PROMPT = """\
The image: `{image}` ({width} x {height} px). Look at it before planning.

Its text, as OCR reads it, with boxes [x, y, w, h] in pixels:
{lines}
{history}
The user's request:

{request}
"""


def prompts(
    *,
    round_dir: str,
    image: str,
    size: tuple[int, int],
    request: str,
    lines: Sequence[TextBox],
    history: Sequence[str],
) -> tuple[str, str]:
    """The plan session's system prompt (with its skills) and user message."""
    schema = "\n".join(
        f"  - `{name}`: {field.description}"
        for name, field in Change.model_fields.items()
    )
    system = "\n\n".join(filter(None, [
        SYSTEM_PROMPT.format(round=round_dir, schema=schema),
        catalog(phase_skills(SKILLS_DIR, PHASE)),
    ]))  # fmt: skip
    earlier = (
        "\nEdits kept so far, oldest first (the image already shows them):\n"
        + "".join(f"- {line}\n" for line in history)
        if history
        else ""
    )
    text = "\n".join(
        json.dumps({"text": line.text, "box": line.box.to_list(0)}, ensure_ascii=False)
        for line in lines
    )
    user = USER_PROMPT.format(
        image=image, width=size[0], height=size[1], lines=text or "(none)",
        history=earlier, request=request,
    )  # fmt: skip
    return system, user


#: Plans one round: ``(round folder, request, kept edits' summaries)`` to the
#: confirmed plan, or ``None`` when the user cancelled or none was confirmed.
Planner = Callable[[Path, str, Sequence[str]], Plan | None]


def plan_session(
    pack: EditPack, asker: Asker, *, planner: str = "pi", script: Path | None = None,
    events: Emit | None = None,
) -> Planner:  # fmt: skip
    """A :data:`Planner` that runs the plan as an agent session of ``planner``
    (``script`` is the ``scripted`` planner's tool calls, for offline runs)."""

    def plan(round_dir: Path, request: str, history: Sequence[str]) -> Plan | None:
        from figo.ocr import read_text
        from figo.planner.base import build_planner
        from figo.session.runner import run_session

        image = pack.current
        lines = read_text(image.read_bytes())
        run_dir = pack.state_dir / "runs" / f"round{round_dir.name}-plan"
        run_dir.mkdir(parents=True, exist_ok=True)
        toolkit = PlanToolkit(
            root=pack.root, round_dir=round_dir, image=image, request=request,
            lines=lines, asker=asker, trace_path=run_dir / "trace.jsonl", events=events,
        )  # fmt: skip
        system, user = prompts(
            round_dir=pack.relative(round_dir), image=pack.relative(image),
            size=toolkit.size, request=request, lines=lines, history=history,
        )  # fmt: skip
        record = run_session(
            phase=PHASE, workdir=pack.root, history=pack.history, run_dir=run_dir,
            toolkit=toolkit,
            planner=build_planner(
                planner, cwd=pack.root, run_dir=run_dir, phase=PHASE, script=script
            ),
            system_prompt=system, user_message=user, events=events,
        )  # fmt: skip
        passed = record.verdict is not None and record.verdict["passed"]
        if not passed or toolkit.cancelled:
            return None
        return load_plan(toolkit.plan_path)

    return plan
