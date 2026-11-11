"""The spec toolkit: the environment of the spec session.

The agent reads the paper (text and page images) and the sketch, writes
``figure_spec.json``, and submits it. ``submit_spec`` validates the file
against :class:`~paperharness.figure.spec.FigureSpec` and against the run's
inputs, then freezes it: its hash goes into ``pack.json`` and the file becomes
read-only to the agent. The session's verdict passes once the spec is frozen,
so the agent cannot end the session without one (``Toolkit.stop_decision``).

When the user's sketch is a figure in the paper, the agent finds it and crops
it with ``use_paper_figure`` before submitting the spec.

With an :class:`~paperharness.figure.intent.Asker`, the session first asks the
user what only they know (:meth:`ask_user`). The questions live in
``notes/questions.json`` and every answer lands in ``input/brief.json`` at
once, so a resumed run picks up at the first unanswered question.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from paperharness.figure.intent import (
    Answer,
    Asker,
    Brief,
    load_brief,
    load_questions,
    save_brief,
)
from paperharness.figure.spec import FigureSpec, extract_spec_formulas, load_spec
from paperharness.fonts import (
    get_font_set,
    normalize_latex,
    render_formula,
    tex_available,
)
from paperharness.pack import Pack
from paperharness.session.control import RunControl
from paperharness.sources.paper import Paper, PaperTools, crop_page
from paperharness.tools.base import ToolResult, iter_tools, tool, tool_error
from paperharness.tools.common import FileAccess
from paperharness.tools.toolkit import Toolkit, Verdict

#: Allowed relative deviation of the spec's aspect ratio from the user's.
USER_ASPECT_TOLERANCE = 0.01


class SpecToolkit(Toolkit):
    """Tools and judgement for writing and freezing ``figure_spec.json``."""

    def __init__(
        self,
        *,
        pack: Pack,
        paper: Paper,
        asker: Asker | None = None,
        trace_path: Path | None = None,
        events: Callable[[str, Any], None] | None = None,
        control: RunControl | None = None,
    ) -> None:
        access = FileAccess(
            base_dir=pack.root,
            read_roots=(pack.root,),
            write_roots=(pack.root,),
            protected=pack.protected_paths,
        )
        super().__init__(
            access=access, trace_path=trace_path, events=events, control=control
        )
        self.pack = pack
        self.asker = asker
        #: Answers so far; loaded from ``input/brief.json`` on first use so a
        #: resumed session continues where the last one stopped.
        self._brief: Brief | None = None
        self.add_tools(iter_tools(PaperTools(paper)))
        self.add_tool(self.submit_spec)
        if self.sketch_hint is not None:
            self.add_tool(self.use_paper_figure)
        # Prompts name only the tools a session registers, so the clarify step
        # appears in the spec prompt exactly when the run may ask.
        if asker is not None:
            self.add_tool(self.ask_user)

    @property
    def sketch_hint(self) -> str | None:
        """Which paper figure the user named as the sketch, if the sketch is one."""
        sketch = self.pack.sketch or {}
        return sketch.get("hint") if sketch.get("kind") == "paper_figure" else None

    # Stateful: freezing changes what the agent may write.
    @tool
    def submit_spec(self) -> ToolResult:
        """Validate figure_spec.json and freeze it. Fix every reported problem and submit again; once accepted, the spec is read-only."""
        if self.pack.spec_frozen:
            return tool_error("spec_frozen", "The spec is already frozen. Call finish.")
        try:
            spec = load_spec(self.pack.spec_path)
        except ValueError as exc:
            return tool_error("invalid_spec", str(exc))
        problems = [
            *self._input_problems(spec.aspect_ratio, spec.sketch),
            *self._formula_problems(spec),
        ]
        if problems:
            return tool_error("invalid_spec", "\n".join(problems))
        digest = self.pack.freeze_spec(by="agent")
        return ToolResult(
            data={
                "frozen": True,
                "sha256": digest,
                "components": len(spec.components),
                "relations": len(spec.relations),
                "groups": len(spec.groups),
            }
        )

    @property
    def brief(self) -> Brief | None:
        """The answers so far; ``None`` when this session may not ask."""
        if self.asker is None:
            return None
        if self._brief is None:
            self._brief = load_brief(self.pack.brief_path) or Brief()
        return self._brief

    @tool
    def ask_user(self, question_id: str) -> ToolResult:
        """Ask the user one question from notes/questions.json and record the answer. Ask the questions that only the user can answer, one call each, before writing the spec.

        Args:
            question_id: Id of a question in notes/questions.json, written before the first ask.
        """
        if self.asker is None or self.brief is None:
            return tool_error("no_asker", "This run does not ask the user; use the defaults.")
        if self.pack.spec_frozen:
            return tool_error("spec_frozen", "The spec is frozen; questions are closed.")
        try:
            questions = load_questions(self.pack.questions_path)
        except ValueError as exc:
            return tool_error("bad_questions", str(exc))
        question = questions.get(question_id)
        if question is None:
            return tool_error(
                "unknown_question",
                f"no question {question_id!r} in notes/questions.json",
                known=[item.id for item in questions.questions],
            )
        if (previous := self.brief.answered(question_id)) is not None:
            # Asking again would let the model grind on one question; the
            # recorded answer is what the spec is held to.
            return ToolResult(data=_answer_payload(previous, repeated=True))
        if self.brief.finished:
            return ToolResult(
                data={"answer": None, "finished": True, "note": "The user ended the questions."}
            )
        answer = self.asker.ask(question, accepted=self.brief)
        if answer.answer == "done":
            self.brief.finished = True
            self.brief.finished_by = "user"
            save_brief(self.pack.brief_path, self.brief)
            return ToolResult(
                data={
                    "answer": None,
                    "finished": True,
                    "note": "The user has said enough; fill the rest from the paper "
                    "and your judgement, then write the spec.",
                }
            )
        self.brief.record(answer)
        save_brief(self.pack.brief_path, self.brief)
        return ToolResult(data=_answer_payload(answer, repeated=False))

    def _formula_problems(self, spec: FigureSpec) -> list[str]:
        """Formulas the drawing session could not typeset.

        The gate requires every ``$...$`` of the spec to be typeset, and the spec
        is frozen once accepted, so a formula that does not compile would leave
        the figure unable to pass. Each one is compiled now, and the result is
        cached where the drawing session finds it, so it costs nothing twice.
        On a machine without XeLaTeX no formula can pass.
        """
        formulas = extract_spec_formulas(spec)
        if not formulas:
            return []
        if not tex_available():
            return [
                f"labels of {', '.join(formulas)} have formulas ($...$), but this machine "
                "cannot typeset them (XeLaTeX or dvisvgm is missing; apt install "
                "texlive-xetex dvisvgm). Write those labels as plain text, e.g. "
                "'Latent state z_t'."
            ]
        cache_dir = self.pack.root / "assets" / "tex"
        font = get_font_set(self.pack.options.font).name
        problems, seen = [], set()
        for owner, latexes in formulas.items():
            for latex in latexes:
                latex = normalize_latex(latex)
                if latex in seen:
                    continue
                seen.add(latex)
                result = render_formula(latex, font_set=font, cache_dir=cache_dir)
                if result.error:
                    problems.append(
                        f"{owner}: the formula ${latex}$ does not compile: {result.error} "
                        "Fix the LaTeX (plain math, no packages), or write the label as plain text."
                    )
        return problems

    def _input_problems(self, aspect_ratio: float, sketch: str) -> list[str]:
        """Where the spec contradicts the run's inputs."""
        problems = []
        # Only a ratio given on thecommand line is machine-readable. One chosen in an
        # answer lives in prose; the agent copies it into the spec (the prompt
        # says so), and the report shows the answer the spec answers to.
        wanted = self.pack.options.aspect_ratio
        if (
            wanted is not None
            and abs(aspect_ratio / wanted - 1) > USER_ASPECT_TOLERANCE
        ):
            problems.append(f"aspect_ratio: the user asked for {wanted:.3g}; use it.")
        has_sketch = self.pack.sketch_path.is_file()
        if self.sketch_hint is not None and not has_sketch:
            problems.append(
                f"The sketch is {self.sketch_hint!r} in the paper: crop it with "
                "use_paper_figure before submitting."
            )
        elif has_sketch and not sketch.strip():
            problems.append("sketch: say where the sketch comes from.")
        elif not has_sketch and sketch.strip():
            problems.append(
                "sketch: there is no sketch; leave sketch and sketch_differences empty."
            )
        return problems

    @tool
    def use_paper_figure(self, page: int, box: list[float], figure: str) -> ToolResult:
        """Use a figure of the paper as the sketch: crop it from its page into input/sketch.png and show the crop. Call again to adjust the box.

        Args:
            page: Page number, from 1.
            box: [left, top, right, bottom] as fractions of the page width and height, origin at the top left.
            figure: The figure's name in the paper, e.g. 'Fig. 2'.
        """
        if self.pack.spec_frozen:
            return tool_error(
                "spec_frozen", "The spec is frozen; the sketch can no longer change."
            )
        if len(box) != 4:
            return tool_error(
                "bad_box", "box needs four numbers: left, top, right, bottom"
            )
        try:
            crop_page(
                self.pack.pdf_path, page=page, box=tuple(box), out=self.pack.sketch_path
            )
        except ValueError as exc:
            return tool_error("bad_box", str(exc))
        sketch = {
            **(self.pack.sketch or {}),
            "figure": figure,
            "page": page,
            "box": list(box),
        }
        self.pack.update(inputs={**self.pack.meta["inputs"], "sketch": sketch})
        return ToolResult(
            data={"saved": "input/sketch.png", "figure": figure, "page": page},
            images=[self.pack.sketch_path.read_bytes()],
        )

    def verdict(self) -> Verdict:
        """Passes once the sketch (if it is a paper figure) is chosen and the spec is frozen."""
        findings: list[dict[str, Any]] = []
        if self.sketch_hint is not None and not self.pack.sketch_path.is_file():
            findings.append(
                {
                    "check": "sketch",
                    "severity": "error",
                    "message": f"The user's sketch is {self.sketch_hint!r} in the paper; "
                    "find it in the page images and crop it with use_paper_figure.",
                }
            )
        if not self.pack.spec_frozen:
            findings.append(
                {
                    "check": "spec",
                    "severity": "error",
                    "message": "Write figure_spec.json and call submit_spec until it is accepted.",
                }
            )
        return Verdict(
            passed=not findings,
            counts={"error": len(findings), "warning": 0, "info": 0},
            findings=findings,
        )


def _answer_payload(answer: Answer, *, repeated: bool) -> dict[str, Any]:
    """What the agent sees after an answer: the text, and the ratio if it binds one."""
    data: dict[str, Any] = {"question_id": answer.question_id, "answer": answer.answer}
    if answer.accepted_default:
        data["accepted_default"] = True
    if repeated:
        data["note"] = "Already answered in this run; this is the recorded answer."
    return data
