"""An edit session with the user: rounds of request, plan, drawing, choice.

Each round asks for the user's request in an input box (``undo`` undoes the
last kept edit; an empty answer finishes), plans it with the user
(:mod:`figo.edit.revise.session`), draws the edit from the confirmed plan
(:mod:`figo.edit.revise.pipeline`), and keeps it as the next version if the user says
so. When it failed the checks, the user may keep it anyway, discard it, have
it planned again with what went wrong, or type a correction; the last two
start a new round. Every round's outcome lands in ``edit.json``.
"""

from __future__ import annotations

import httpx

from figo.edit import Emit
from figo.edit.pack import EditPack
from figo.edit.revise import pipeline
from figo.edit.revise.pipeline import Edit
from figo.edit.revise.plan import Plan
from figo.edit.revise.session import Planner
from figo.edit.revise.settings import EditSettings
from figo.figure.intent import Asker, Brief, Question
from figo.planner.base import Consult
from figo.utils.images import open_rgb

#: Typed instead of a request: undo the last edit; finish.
UNDO_WORDS, FINISH_WORDS = {"undo"}, {"done", "finish", "quit"}
FINISH, UNDO, KEEP, KEEP_ANYWAY, DISCARD, REPLAN = (
    "Finish editing", "Undo the last edit", "Keep it", "Keep it anyway",
    "Discard this edit", "Plan it again with what went wrong",
)  # fmt: skip


def run(
    pack: EditPack,
    settings: EditSettings,
    consult: Consult,
    asker: Asker,
    plan: Planner,
    *,
    request: str | None = None,
    events: Emit | None = None,
    transport: httpx.BaseTransport | None = None,
) -> int:
    """Edit until the user finishes; the number of versions kept.

    ``request`` stands for the first round's answer.
    """
    kept = 0
    while True:
        text = request if request is not None else _request(asker, pack)
        request = None
        if text is None:
            return kept
        if text == UNDO:
            if pack.undo():
                kept -= 1
                _show(events, pack, "undone")
            continue
        image = open_rgb(pack.current.read_bytes())
        folder = pack.new_round()
        if events:
            events("stage", {"stage": "planning the edit"})
        history = [v["summary"] for v in pack.versions[1:] if v.get("summary")]
        confirmed = plan(folder, text, history)
        if confirmed is None:
            pack.record_round(folder, request=text, status="cancelled")
            continue
        edit = pipeline.draw(
            image, confirmed, settings.models, consult, folder,
            events=events, transport=transport,
        )  # fmt: skip
        if not edit.passed and edit.image is not None:
            # One re-plan from the failed drawing and what the checks saw, then
            # one more draw: the agent can act on the failure, the models alone
            # only repeat it. Every replan gets its own round and confirmation.
            pack.record_round(folder, request=text, status="failed")
            folder = pack.new_round()
            if events:
                events("stage", {"stage": "planning the fix"})
            fixed = plan(
                folder, text, history, edit.image, _what_went_wrong(edit, confirmed)
            )
            if fixed is None:
                pack.record_round(folder, request=text, status="cancelled")
                continue
            confirmed = fixed
            edit = pipeline.draw(
                image, confirmed, settings.models, consult, folder,
                events=events, transport=transport,
            )  # fmt: skip
        keep, follow_up = _choice(asker, edit, confirmed)
        if keep:
            assert edit.image is not None
            pack.add_version(
                edit.image.read_bytes(), summary=confirmed.summary,
                round=pack.relative(folder), edit=pack.relative(edit.image),
                passed=edit.passed,
            )  # fmt: skip
            pack.record_round(folder, request=text, status="kept")
            kept += 1
            _show(events, pack, f"version {len(pack.versions) - 1}")
            continue
        pack.record_round(
            folder, request=text, status="discarded" if edit.passed else "failed"
        )
        if follow_up is not None:
            # A new round on the same request, told what went wrong or what to change.
            request = f"{text}\n\n{follow_up}"


#: What ``/figo-edit`` does to the image, asked first.
EDIT, SVG, BOTH = (
    "Edit the image", "Reconstruct it as SVG, no edits",
    "Edit it, then reconstruct the result as SVG",
)  # fmt: skip


def ask_mode(asker: Asker | None) -> str:
    """Whether to edit, reconstruct, or both; :data:`EDIT` without an asker."""
    if asker is None:
        return EDIT
    options = [EDIT, SVG, BOTH]
    answer = asker.ask(
        Question(
            id="q-mode", question="What do you want to do with this image?",
            why="Editing changes it with the image model, round by round; "
            "reconstructing redraws it as editable SVG.",
            options=options, reply="options",
        ),
        accepted=Brief(),
    )  # fmt: skip
    return options[answer.option] if answer.option is not None else EDIT


def _request(asker: Asker, pack: EditPack) -> str | None:
    """The next request, :data:`UNDO`, or ``None`` to finish."""
    question = Question(
        id="q-edit",
        question="What should change? Name the element by its text, "
        "e.g. make the 'Encoder' box light blue",
        why="The agent restates it for you to confirm before drawing. "
        "Type undo to undo the last edit; leave it empty to finish.",
        options=[FINISH, UNDO],
        images=[str(pack.current)],
        reply="text",
    )
    answer = asker.ask(question, accepted=Brief())
    word = answer.answer.strip().casefold()
    if answer.option == 1 or word in UNDO_WORDS:
        return UNDO
    if answer.option is not None or not word or word in FINISH_WORDS:
        return None
    return answer.answer.strip()


def _choice(asker: Asker, edit: Edit, plan: Plan) -> tuple[bool, str | None]:
    """``(True, None)`` to keep the edit, or ``(False, follow-up)``: what the
    next round's request adds, when the user has the edit planned again or
    corrects it; ``None`` when they discard it."""
    shown = [str(edit.image)] if edit.image is not None else []
    if edit.passed:
        options, why = [KEEP, DISCARD], "It passed the checks."
    else:
        failed = f"It failed the checks: {edit.findings[0].message}"
        options = ([KEEP_ANYWAY] if edit.image is not None else []) + [DISCARD, REPLAN]
        why = f"{failed[:200]} Plan it again, or type what to change."
    answer = asker.ask(
        Question(
            id="q-keep",
            # The picture's path in the dialog itself, to open it before answering.
            question=f"Keep this edit? {edit.image}" if shown else "No edit was drawn.",
            why=why, options=options, recommended=options.index(KEEP if edit.passed else DISCARD),
            images=shown, reply="options" if edit.passed else "options_or_text",
        ),
        accepted=Brief(),
    )  # fmt: skip
    if answer.option is None:
        correction = answer.answer.strip()
        return (
            False,
            f"Correction after the last try: {correction}" if correction else None,
        )
    picked = options[answer.option]
    if picked in (KEEP, KEEP_ANYWAY):
        return True, None
    return False, _what_went_wrong(edit, plan) if picked == REPLAN else None


def _what_went_wrong(edit: Edit, plan: Plan) -> str:
    """The last try's plan and findings, for the next plan session."""
    return (
        f"The last try, planned as: {plan.summary.strip()}\n"
        "failed these checks:\n" + "\n".join(f"- {f.message}" for f in edit.findings)
    )


def _show(events: Emit | None, pack: EditPack, status: str) -> None:
    if events:
        events("result", {"status": status, "exports": [pack.versions[-1]["image"]]})
