"""The spec toolkit: the environment of the spec session.

The agent reads the paper (text and page images) and the sketch, writes
``figure_spec.json``, and submits it. ``submit_spec`` validates the file
against :class:`~figo.figure.spec.FigureSpec` and against the run's
inputs, then freezes it: its hash goes into ``pack.json`` and the file becomes
read-only to the agent. The session's verdict passes once the spec is frozen,
so the agent cannot end the session without one (``Toolkit.stop_decision``).

When the user's sketch is a figure in the paper, the agent finds it and crops
it with ``use_paper_figure`` before submitting the spec.

With an :class:`~figo.ask.Asker`, the session first asks the
user what only they know (:meth:`ask_user`). The questions live in
``notes/questions.json`` and every answer lands in ``input/brief.json`` at
once, so a resumed run picks up at the first unanswered question. Once the
questions are done, the agent summarizes every requirement in
``notes/brief.md`` and the user confirms it (:meth:`confirm_brief`); the spec
and its image prompts are written from that confirmed summary, so an answer
that changes the input (a ratio, a label) is not lost to the input's wording.
The brief must declare its unresolved points under ``## Assumptions``; the
user accepts them separately, and ``submit_spec`` refuses an accepted summary
whose assumptions were not accepted.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

from figo.ask import (
    Answer,
    Asker,
    Brief,
    Question,
    load_brief,
    load_questions,
    save_brief,
)
from figo.figure.pack import Pack
from figo.figure.prompts import phase_skills
from figo.figure.spec import FigureSpec, extract_spec_formulas, load_spec
from figo.figure.style import look_violations
from figo.figure.web_tools import WebTools
from figo.fonts import (
    get_font_set,
    normalize_latex,
    render_formulas,
    tex_available,
)
from figo.imagegen import ImageSettings, same_ratio
from figo.ocr import words
from figo.session.history import sha256
from figo.skills import SkillTools
from figo.sources.paper import Paper, PaperTools, crop_page
from figo.tools.base import ToolResult, iter_tools, tool, tool_error
from figo.tools.file_tools import FileAccess
from figo.tools.toolkit import Toolkit, Verdict

#: The brief section that makes an unresolved guess visible.
ASSUMPTIONS_HEADING = re.compile(r"^##\s+assumptions\b", re.IGNORECASE)
_ASSUMPTION_NONE = {"", "none", "n/a", "no assumptions", "无", "空"}
#: Words an image prompt spends per spec component, up to the cap: enough to
#: say what is drawn inside and beside each part and how large it is. Prompts
#: of 450 words for 15 components (2026-11-29, test_6) drew large, empty cards.
WORDS_PER_COMPONENT = 40
MIN_PROMPT_WORDS_CAP = 600
#: Text an image prompt asks the figure to carry: ``labelled 'X'``.
LABELLED = re.compile(
    r"\b(?:labell?ed|marked|tagged|captioned|titled)\s+"
    r"[\"'‘“]([^\"'’”]{1,80})[\"'’”]",
    re.IGNORECASE,
)
#: Letters a named text needs before it is checked; shorter ones are symbols.
MIN_TEXT_LETTERS = 3


def image_prompt_problems(spec: FigureSpec) -> list[str]:
    """Why the image prompts would draw a poor blueprint: too short to say what
    each part holds, a look the image rules exclude, or text the spec does not
    name (the image model draws every quoted label it is given)."""
    known = {
        word
        for text in [
            spec.title,
            *(c.label for c in spec.components),
            *(g.label for g in spec.groups),
            *(r.label or "" for r in spec.relations),
        ]
        for word in words(text)
    }
    need = min(WORDS_PER_COMPONENT * len(spec.components), MIN_PROMPT_WORDS_CAP)
    problems = []
    for number, prompt in enumerate(spec.image_prompts, 1):
        count = len(prompt.split())
        if count < need:
            problems.append(
                f"image prompt {number} has {count} words for "
                f"{len(spec.components)} components; write at least {need}: what "
                "is drawn inside and beside each part, and how large it is next "
                "to its neighbors"
            )
        if found := look_violations(prompt):
            problems.append(
                f"image prompt {number} asks for {', '.join(found)}; the image "
                "rules keep regions white, fills flat, corners square, and arrows "
                "straight or right-angled. Describe what each part is drawn as, "
                "not its finish"
            )
        for text in LABELLED.findall(prompt):
            said = words(text)
            if sum(len(w) for w in said if not w.isdigit()) < MIN_TEXT_LETTERS:
                continue
            if sum(1 for w in said if w in known) < len(said) / 2:
                problems.append(
                    f"image prompt {number} puts the text {text!r} in the figure, "
                    "which no component, group, or relation label of the spec "
                    "names; draw it as a picture or leave it to the caption"
                )
    return problems


def assumptions_in(text: str) -> list[str] | None:
    """The items under ``## Assumptions``, or ``None`` if the section is missing.

    ``None`` is distinct from an empty list: a brief without the section has
    not declared its assumptions, while a section saying "None" has.
    """
    lines = text.splitlines()
    start = next(
        (index for index, line in enumerate(lines) if ASSUMPTIONS_HEADING.match(line)),
        None,
    )
    if start is None:
        return None
    items = []
    for line in lines[start + 1 :]:
        if line.startswith("## "):
            break
        value = line.strip()
        if not value:
            continue
        value = re.sub(r"^(?:[-*]|\d+[.)])\s+", "", value).strip()
        if value.lower().rstrip(" .。") not in _ASSUMPTION_NONE:
            items.append(value)
    return items


class SpecTools(Toolkit):
    """Tools and judgement for writing and freezing ``figure_spec.json``."""

    def __init__(
        self,
        *,
        pack: Pack,
        paper: Paper,
        asker: Asker | None = None,
        images: ImageSettings | None = None,
        trace_path: Path | None = None,
        events: Callable[[str, Any], None] | None = None,
    ) -> None:
        access = FileAccess(
            base_dir=pack.root,
            read_roots=(pack.root, *pack.shared_dirs),
            write_roots=(pack.root,),
            protected=pack.protected_paths,
        )
        super().__init__(access=access, trace_path=trace_path, events=events)
        self.pack = pack
        self.asker = asker
        #: The image models: the spec writes one image prompt per layout
        #: direction, at an aspect ratio they can draw.
        self.images = images or ImageSettings()
        #: Answers so far; loaded from ``input/brief.json`` on first use so a
        #: resumed session continues where the last one stopped.
        self._brief: Brief | None = None
        self.add_tools(iter_tools(PaperTools(paper)))
        self.add_tools(iter_tools(WebTools(pack)))
        self.add_tools(iter_tools(SkillTools(phase_skills("spec"))))
        self.add_tool(self.submit_spec)
        if self.sketch_hint is not None:
            self.add_tool(self.use_paper_figure)
        # Prompts name only the tools a session registers, so the clarify step
        # appears in the spec prompt exactly when the run may ask.
        if asker is not None:
            self.add_tool(self.ask_user)
            self.add_tool(self.confirm_brief)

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
            *image_prompt_problems(spec),
        ]
        problems += self._aspect_question_problems()
        problems += self._summary_problems()
        if len(spec.image_prompts) != self.images.directions:
            problems.append(
                f"image_prompts has {len(spec.image_prompts)} prompt(s); write exactly "
                f"{self.images.directions}, one per layout direction"
            )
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
            self._brief = load_brief(self.pack.answers_path) or Brief()
        return self._brief

    @tool
    def ask_user(self, question_id: str) -> ToolResult:
        """Ask the user one question from notes/questions.json and record the answer. Ask the questions that only the user can answer, one call each, before writing the spec.

        Args:
            question_id: Id of a question in notes/questions.json, written before the first ask.
        """
        if self.asker is None or self.brief is None:
            return tool_error(
                "no_asker", "This run does not ask the user; use the defaults."
            )
        if self.pack.spec_frozen:
            return tool_error(
                "spec_frozen", "The spec is frozen; questions are closed."
            )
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
                data={
                    "answer": None,
                    "finished": True,
                    "note": "The user ended the questions.",
                }
            )
        answer = self.asker.ask(question, accepted=self.brief)
        if answer.answer == "done":
            self.brief.finished = True
            self.brief.finished_by = "user"
            save_brief(self.pack.answers_path, self.brief)
            return ToolResult(
                data={
                    "answer": None,
                    "finished": True,
                    "note": "The user has said enough; fill the rest from the paper "
                    "and your judgement, then write the spec.",
                }
            )
        self.brief.record(answer)
        save_brief(self.pack.answers_path, self.brief)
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
        results = render_formulas(
            (latex for latexes in formulas.values() for latex in latexes),
            font_set=get_font_set(self.pack.options.font).name,
            cache_dir=self.pack.formula_cache_dir,
        )
        # Each failing formula is reported once, under the first label holding it.
        problems = []
        for owner, latexes in formulas.items():
            for latex in dict.fromkeys(map(normalize_latex, latexes)):
                result = results.pop(latex, None)
                if result is not None and result.error:
                    problems.append(
                        f"{owner}: the formula ${latex}$ does not compile: {result.error} "
                        "Fix the LaTeX (plain math, no packages), or write the label as plain text."
                    )
        return problems

    # Stateful: it records the user's confirmation in pack.json.
    @tool
    def confirm_brief(self) -> ToolResult:
        """Show the user notes/brief.md, your summary of every requirement, and record their confirmation or correction. The brief must have an `## Assumptions` section; list unresolved points or write `- None`. If it lists assumptions, the user confirms them separately. Call it once the questions are done and before writing the spec; after a correction, update the summary and call it again."""
        if self.asker is None or self.brief is None:
            return tool_error("no_asker", "This run does not ask the user.")
        if self.pack.spec_frozen:
            return tool_error("spec_frozen", "The spec is frozen.")
        path = self.pack.summary_path
        data = path.read_bytes() if path.is_file() else b""
        text = data.decode("utf-8").strip()
        if not text:
            return tool_error("no_summary", "Write notes/brief.md first.")
        assumptions = assumptions_in(text)
        if assumptions is None:
            return tool_error(
                "no_assumptions",
                "notes/brief.md needs a '## Assumptions' section: list every "
                "point the inputs left open, or write '- None'.",
            )
        rounds = self.pack.summary.get("rounds", 0) + 1
        question = Question(
            id=f"q-summary-{rounds}",
            question="Here is everything the figure will follow. Is it right?\n\n"
            + text,
            why="The image prompts and the spec are written from this summary.",
            options=["Yes, write the figure from it", "No: type what to change"],
            recommended=0,
        )
        answer = self.asker.ask(question, accepted=self.brief)
        confirmed = answer.option == 0 or answer.answer == "done"
        assumptions_confirmed = not assumptions
        if confirmed and assumptions and answer.answer != "done":
            assumption_question = Question(
                id=f"q-assumptions-{rounds}",
                question="The brief leaves these points open:\n\n"
                + "\n".join(f"- {item}" for item in assumptions)
                + "\n\nAccept them as assumptions?",
                why="An unconfirmed assumption is a guess the figure would make.",
                options=["Yes, accept these assumptions", "No: ask more questions"],
                recommended=0,
            )
            follow = self.asker.ask(assumption_question, accepted=self.brief)
            assumptions_confirmed = follow.option == 0 or follow.answer == "done"
        record = {
            "rounds": rounds,
            "sha256": sha256(data),
            "confirmed": confirmed,
            # ``default`` when nobody was asked (--no-ask), so the report says so.
            "by": "default" if answer.accepted_default else "user",
            "correction": None if confirmed else answer.answer,
            "assumptions": assumptions,
            "assumptions_confirmed": assumptions_confirmed,
        }
        self.pack.update(summary=record)
        if confirmed and assumptions_confirmed:
            return ToolResult(
                data={
                    "confirmed": True,
                    "note": "Write the spec and its image prompts from notes/brief.md.",
                }
            )
        if not confirmed:
            return ToolResult(
                data={
                    "confirmed": False,
                    "correction": answer.answer,
                    "note": "Update notes/brief.md with this correction and call "
                    "confirm_brief again.",
                }
            )
        return ToolResult(
            data={
                "confirmed": False,
                "assumptions": assumptions,
                "note": "The user did not accept these assumptions; ask questions "
                "that settle them, update notes/brief.md, and call confirm_brief again.",
            }
        )

    def _summary_problems(self) -> list[str]:
        """A run that asks writes the spec from a summary the user confirmed, unchanged since."""
        if self.asker is None:
            return []
        record = self.pack.summary
        path = self.pack.summary_path
        if not record.get("confirmed"):
            return [
                "Summarize every requirement in notes/brief.md and have the user "
                "confirm it with confirm_brief before submitting the spec."
            ]
        if not path.is_file() or sha256(path.read_bytes()) != record["sha256"]:
            return [
                "notes/brief.md changed after the user confirmed it; call "
                "confirm_brief again."
            ]
        text = path.read_text(encoding="utf-8")
        assumptions = assumptions_in(text)
        if assumptions is None:
            return [
                "notes/brief.md needs a '## Assumptions' section: list every point "
                "the inputs left open, or write '- None'."
            ]
        if assumptions and not record.get("assumptions_confirmed"):
            return [
                "notes/brief.md lists assumptions the user did not accept: "
                + "; ".join(assumptions)
                + ". Ask questions that settle them, update the brief, and confirm it again."
            ]
        return []

    def _aspect_question_problems(self) -> list[str]:
        """The aspect ratio must be asked when the command line did not give one.

        The user's choice (2026-11-16): an aspect ratio nobody stated is asked,
        always, even when the input suggests one ("approximately 3:1"); the
        suggestion becomes the recommended answer. Only a run that may ask is
        held to this, and the user may end the questions before it.
        """
        if self.asker is None or self.pack.options.aspect_ratio is not None:
            return []
        brief = self.brief
        assert brief is not None
        if brief.finished_by == "user":
            return []
        try:
            questions = load_questions(self.pack.questions_path).questions
        except ValueError:
            questions = []
        asked = [
            q.id for q in questions if q.field == "aspect" and brief.answered(q.id)
        ]
        if asked:
            return []
        return [
            'The aspect ratio is not settled: write a question with field "aspect" '
            "(recommend the ratio the input suggests, if any), ask it with ask_user, "
            "and set aspect_ratio from the answer."
        ]

    def _input_problems(self, aspect_ratio: float, sketch: str) -> list[str]:
        """Where the spec contradicts the run's inputs."""
        problems = []
        # Only a ratio given on the command line is machine-readable. One chosen in an
        # answer lives in prose; the agent copies it into the spec (the prompt
        # says so), and the report shows the answer the spec answers to.
        wanted = self.pack.options.aspect_ratio
        if wanted is not None and not same_ratio(aspect_ratio, wanted):
            problems.append(f"aspect_ratio: the user asked for {wanted:.3g}; use it.")
        if problem := self.images.aspect_problem(aspect_ratio):
            problems.append(f"aspect_ratio: {problem}.")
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
