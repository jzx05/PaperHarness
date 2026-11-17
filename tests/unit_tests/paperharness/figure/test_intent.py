"""Clarifying questions: the question format, the terminal dialogue, and the binding.

The dialogue reads from and writes to injected streams, so these tests drive
the same code the CLI runs without a terminal.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from paperharness.figure.intent import (
    MAX_QUESTIONS,
    Brief,
    DefaultAsker,
    DialogueAsker,
    Question,
    Questions,
    load_brief,
    load_questions,
    save_brief,
)
from paperharness.figure.spec_toolkit import SpecToolkit
from tests.unit_tests.helpers import DEMO_DIR, spec_data


def _question(**overrides) -> dict:
    data = {
        "id": "q-aspect",
        "question": "What shape should the figure be?",
        "why": "It decides the canvas and the layout.",
        "options": [
            "2.4 (wide, two panels)",
            "1.6 (near square)",
            "3.0 (one long row)",
        ],
        "recommended": 0,
        "field": "aspect",
    }
    return {**data, **overrides}


def _write_questions(pack, items: list[dict]) -> None:
    pack.questions_path.parent.mkdir(parents=True, exist_ok=True)
    pack.questions_path.write_text(json.dumps({"questions": items}), encoding="utf-8")


def test_a_question_needs_two_to_four_options_and_a_recommendation() -> None:
    assert Question.model_validate(_question()).recommended == 0
    with pytest.raises(ValidationError):
        Question.model_validate(_question(options=["only one"]))
    with pytest.raises(ValidationError):
        Question.model_validate(_question(recommended=3))
    with pytest.raises(ValidationError):
        Question.model_validate(_question(options=["a", "b", "c", "d", "e"]))


def test_ids_are_unique_and_the_list_is_bounded() -> None:
    with pytest.raises(ValidationError, match="unique"):
        Questions.model_validate({"questions": [_question(), _question()]})
    many = [_question(id=f"q-{index}") for index in range(MAX_QUESTIONS + 1)]
    with pytest.raises(ValidationError):
        Questions.model_validate({"questions": many})


def test_the_dialogue_takes_enter_a_number_or_typed_text() -> None:
    question = Question.model_validate(_question())
    replies = iter(["", "2", "16:9", "done"])
    shown: list[str] = []
    asker = DialogueAsker(read=lambda prompt: next(replies), write=shown.append)

    accepted = asker.ask(question, accepted=Brief())
    assert accepted.accepted_default and accepted.option == 0
    chosen = asker.ask(question, accepted=Brief())
    assert chosen.option == 1 and chosen.answer.startswith("1.6")
    typed = asker.ask(question, accepted=Brief())
    assert typed.option is None and typed.answer == "16:9"
    assert asker.ask(question, accepted=Brief()).answer == "done"
    assert "(recommended)" in shown[0]


def test_the_default_asker_takes_every_recommendation() -> None:
    answer = DefaultAsker().ask(Question.model_validate(_question()), accepted=Brief())
    assert answer.accepted_default and answer.option == 0


def test_each_answer_is_on_disk_before_the_next_question(tmp_path) -> None:
    path = tmp_path / "brief.json"
    brief = Brief()
    brief.record(
        DefaultAsker().ask(Question.model_validate(_question()), accepted=brief)
    )
    save_brief(path, brief)
    reloaded = load_brief(path)
    assert reloaded.answered("q-aspect").answer.startswith("2.4")
    assert load_brief(tmp_path / "missing.json") is None


def test_ask_user_records_answers_and_never_repeats_one(make_pack) -> None:
    pack = make_pack()
    _write_questions(pack, [_question()])
    replies = iter(["", ""])
    toolkit = SpecToolkit(
        pack=pack,
        paper=pack.paper(),
        asker=DialogueAsker(read=lambda prompt: next(replies), write=lambda text: None),
    )
    assert "ask_user" in toolkit.tool_names()

    first = toolkit.execute_tool("ask_user", {"question_id": "q-aspect"}).data
    # The answer comes back as the user's words; the agent reads the ratio.
    assert first["answer"].startswith("2.4") and "aspect_ratio" not in first
    # The second call reads the record instead of asking again.
    again = toolkit.execute_tool("ask_user", {"question_id": "q-aspect"}).data
    assert again["accepted_default"] and "Already answered" in again["note"]
    assert load_brief(pack.answers_path).answered("q-aspect").answer.startswith("2.4")

    unknown = toolkit.execute_tool("ask_user", {"question_id": "q-missing"}).data
    assert unknown["error"]["code"] == "unknown_question"


def test_an_answer_binds_the_spec_through_the_agent(make_pack) -> None:
    """The harness cannot read a ratio out of prose, and must not pretend to.

    The answer reaches the spec session as words; the prompt tells the agent to
    copy the ratio in. A spec that ignores a *command-line* ratio is still
    refused, because that one is machine-readable.
    """
    pack = make_pack(aspect_ratio=2.4)
    toolkit = SpecToolkit(pack=pack, paper=pack.paper())
    toolkit.execute_tool(
        "write_text_file",
        {"path": "figure_spec.json", "content": json.dumps(spec_data())},
    )
    refused = toolkit.execute_tool("submit_spec", {}).data
    assert refused["error"]["code"] == "invalid_spec"
    assert "aspect_ratio" in refused["error"]["message"]
    toolkit.execute_tool(
        "write_text_file",
        {
            "path": "figure_spec.json",
            "content": json.dumps(spec_data(aspect_ratio=2.4)),
        },
    )
    assert toolkit.execute_tool("submit_spec", {}).data["frozen"] is True


def test_an_unstated_aspect_ratio_must_be_asked(make_pack) -> None:
    pack = make_pack()  # no --aspect
    toolkit = SpecToolkit(pack=pack, paper=pack.paper(), asker=DefaultAsker())
    toolkit.execute_tool(
        "write_text_file",
        {"path": "figure_spec.json", "content": json.dumps(spec_data())},
    )
    refused = toolkit.execute_tool("submit_spec", {}).data
    assert "aspect ratio is not settled" in refused["error"]["message"]
    _write_questions(pack, [_question()])
    toolkit.execute_tool("ask_user", {"question_id": "q-aspect"})
    _confirmed_summary(toolkit)
    assert toolkit.execute_tool("submit_spec", {}).data["frozen"] is True
    # A ratio given on the command line asks nothing about the shape.
    fixed = make_pack(aspect_ratio=560 / 230)
    asker = SpecToolkit(pack=fixed, paper=fixed.paper(), asker=DefaultAsker())
    asker.execute_tool(
        "write_text_file",
        {"path": "figure_spec.json", "content": json.dumps(spec_data())},
    )
    _confirmed_summary(asker)
    assert asker.execute_tool("submit_spec", {}).data["frozen"] is True


def _confirmed_summary(
    toolkit: SpecToolkit, text: str = "# Brief\n\nAll settled.\n"
) -> None:
    toolkit.pack.summary_path.write_text(text, encoding="utf-8")
    assert toolkit.execute_tool("confirm_brief", {}).data["confirmed"] is True


def test_the_spec_follows_a_summary_the_user_confirmed(make_pack) -> None:
    pack = make_pack(aspect_ratio=560 / 230)
    pack.idea_path.write_text(
        'Draw it about 3:1 with the label "Old Name".', encoding="utf-8"
    )
    replies = iter(["Also mention the critic.", ""])
    asked: list[str] = []
    toolkit = SpecToolkit(
        pack=pack,
        paper=pack.paper(),
        asker=DialogueAsker(read=lambda prompt: next(replies), write=asked.append),
    )
    spec = spec_data(
        image_prompts=["A flat diagram: an Encoder box with an arrow to a Decoder box."]
    )
    toolkit.execute_tool(
        "write_text_file", {"path": "figure_spec.json", "content": json.dumps(spec)}
    )
    refused = toolkit.execute_tool("submit_spec", {}).data["error"]["message"]
    assert "confirm_brief" in refused
    summary = "# Brief\n\nEncoder then Decoder; your answer renamed Old Name.\n"
    pack.summary_path.write_text(summary, encoding="utf-8")
    # The user corrects the summary first; the agent sees the correction.
    first = toolkit.execute_tool("confirm_brief", {}).data
    assert first == {
        "confirmed": False,
        "correction": "Also mention the critic.",
        "note": first["note"],
    }
    assert "Encoder then Decoder" in asked[0]
    second = toolkit.execute_tool("confirm_brief", {}).data
    assert second["confirmed"] is True and pack.meta["summary"]["rounds"] == 2
    # Confirmed, the spec goes through.
    assert toolkit.execute_tool("submit_spec", {}).data["frozen"] is True


def test_a_summary_edited_after_confirmation_is_confirmed_again(make_pack) -> None:
    pack = make_pack(aspect_ratio=560 / 230)
    toolkit = SpecToolkit(pack=pack, paper=pack.paper(), asker=DefaultAsker())
    _confirmed_summary(toolkit)
    assert pack.meta["summary"]["by"] == "default"
    pack.summary_path.write_text("# Brief\n\nSomething else.\n", encoding="utf-8")
    toolkit.execute_tool(
        "write_text_file",
        {"path": "figure_spec.json", "content": json.dumps(spec_data())},
    )
    refused = toolkit.execute_tool("submit_spec", {}).data["error"]["message"]
    assert "changed after the user confirmed it" in refused


def test_a_run_without_an_asker_has_no_ask_tool(make_pack) -> None:
    pack = make_pack()
    toolkit = SpecToolkit(pack=pack, paper=pack.paper())
    assert "ask_user" not in toolkit.tool_names()


def test_questions_load_errors_are_readable(tmp_path) -> None:
    with pytest.raises(ValueError, match="no question list"):
        load_questions(tmp_path / "questions.json")
    path = tmp_path / "questions.json"
    path.write_text(json.dumps({"questions": [_question(options=["one"])]}))
    with pytest.raises(ValueError, match="options"):
        load_questions(path)


def test_the_cli_refuses_to_skip_clarification_without_saying_so(
    monkeypatch, capsys
) -> None:
    from paperharness.cli.main import main
    from tests.unit_tests.helpers import TOY_PAPER

    monkeypatch.setattr("sys.stdin.isatty", lambda: False)
    monkeypatch.setattr("sys.stderr.isatty", lambda: False)
    with pytest.raises(SystemExit) as exited:
        main(["new", str(TOY_PAPER)])
    assert exited.value.code == 2
    assert "--no-ask" in capsys.readouterr().err


def test_the_spec_prompt_offers_clarification_only_when_asked(make_pack) -> None:
    from paperharness.figure.prompts import spec_prompts

    pack = make_pack()
    asked, _ = spec_prompts(pack, pack.paper(), may_ask=True)
    not_asked, _ = spec_prompts(pack, pack.paper(), may_ask=False)
    assert "Clarify first" in asked and "ask_user" in asked
    assert "Clarify first" not in not_asked and "ask_user" not in not_asked


def test_the_report_quotes_the_questions_and_answers(make_pack) -> None:
    from paperharness.figure.report import render_report

    pack = make_pack()
    assert "Not asked" in render_report(pack)
    _write_questions(pack, [_question()])
    brief = Brief(finished_by="defaults")
    brief.record(
        DefaultAsker().ask(Question.model_validate(_question()), accepted=brief)
    )
    save_brief(pack.answers_path, brief)
    report = render_report(pack)
    assert "What shape should the figure be?" in report
    assert "2.4 (wide, two panels) (recommended)" in report
    assert "You were not asked" in report


# ---------------------------------------------------------------------------
# Ctrl-C and resume: the two ways a terminal session is cut short
# ---------------------------------------------------------------------------


def _terminal():
    """A stand-in terminal: the stream the asker reads, and the end we type into."""
    import os

    read_fd, write_fd = os.pipe()
    return os.fdopen(read_fd, "r"), os.fdopen(write_fd, "w")


def _ask_with(typed: str | None):
    from paperharness.figure.intent import DialogueAsker

    reader, writer = _terminal()
    if typed is not None:
        writer.write(typed)
        writer.flush()
    else:
        writer.close()  # end of input: Ctrl-D, or the terminal went away
    asker = DialogueAsker(write=lambda text: None, stdin=reader)
    return asker.ask(Question.model_validate(_question()), accepted=Brief())


def test_the_default_reader_takes_a_typed_line_and_end_of_input() -> None:
    assert _ask_with("2\n").option == 1
    assert _ask_with("\n").accepted_default
    assert _ask_with(None).answer == "done"  # Ctrl-D ends the questions


def test_interrupt_wakes_a_question_that_is_waiting() -> None:
    import threading
    import time

    from paperharness.figure.intent import DialogueAsker

    reader, _writer = _terminal()  # nobody types
    asker = DialogueAsker(write=lambda text: None, stdin=reader)
    outcome: dict[str, BaseException] = {}

    def wait() -> None:
        try:
            asker.ask(Question.model_validate(_question()), accepted=Brief())
        except BaseException as exc:  # the thread must end with this one
            outcome["raised"] = exc

    thread = threading.Thread(target=wait, daemon=True)
    thread.start()
    time.sleep(0.4)
    assert thread.is_alive()  # it really is waiting
    asker.interrupt()
    thread.join(timeout=3)
    assert not thread.is_alive() and isinstance(outcome["raised"], KeyboardInterrupt)


def test_ctrl_c_ends_a_run_that_is_waiting_for_an_answer() -> None:
    """Regression: a question blocks an executor thread that ``asyncio.run`` waits for.

    Ctrl-C used to leave the process hanging until Enter, and a second Ctrl-C did
    not help; the same program now ends within a moment. It runs the way the
    planner does: a tool call on a thread, under ``asyncio.run``.
    """
    import os
    import signal
    import subprocess
    import sys
    import time

    program = """
import asyncio
from paperharness.cli.main import _interruptible
from paperharness.figure.intent import Brief, DialogueAsker, Question

question = Question.model_validate(
    {"id": "q-x", "question": "?", "options": ["a", "b"]}
)
asker = DialogueAsker(write=lambda text: None)

async def main():
    print("ready", flush=True)
    await asyncio.to_thread(asker.ask, question, accepted=Brief())

with _interruptible(asker):
    asyncio.run(main())
"""
    read_fd, write_fd = os.pipe()  # a terminal nobody types on
    process = subprocess.Popen(
        [sys.executable, "-c", program],
        stdin=read_fd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        assert process.stdout.readline().strip() == b"ready"
        time.sleep(0.5)  # let the question start waiting
        process.send_signal(signal.SIGINT)
        started = time.time()
        process.wait(timeout=10)
        assert time.time() - started < 5
        assert b"KeyboardInterrupt" in process.stderr.read()
    finally:
        process.kill()
        os.close(write_fd)


def test_the_sigint_handler_wakes_the_asker_and_is_restored() -> None:
    import os
    import signal
    import time

    from paperharness.cli.main import _interruptible
    from paperharness.figure.intent import DialogueAsker

    before = signal.getsignal(signal.SIGINT)
    asker = DialogueAsker(write=lambda text: None)
    with pytest.raises(KeyboardInterrupt):
        with _interruptible(asker):
            os.kill(os.getpid(), signal.SIGINT)
            time.sleep(1)  # the handler runs between bytecodes
    assert asker.interrupted and signal.getsignal(signal.SIGINT) is before
    # Another asker needs no handler of its own.
    with _interruptible(DefaultAsker()):
        assert signal.getsignal(signal.SIGINT) is before


def test_a_resumed_spec_session_is_told_what_was_already_answered(make_pack) -> None:
    from paperharness.figure.prompts import spec_prompts

    pack = make_pack()
    _write_questions(
        pack, [_question(), _question(id="q-emphasis", question="What first?")]
    )
    brief = Brief()
    # The user's own words may contain what looks like a template placeholder.
    brief.record(
        __import__("paperharness.figure.intent", fromlist=["Answer"]).Answer(
            "q-aspect", "wide, about {{2.4}}", option=None
        )
    )
    save_brief(pack.answers_path, brief)

    system, _ = spec_prompts(pack, pack.paper(), may_ask=True)
    assert "already asked the user" in system and "never ask these again" in system
    assert "What shape should the figure be? -> wide, about {{2.4}}" in system
    assert "Still unanswered in `notes/questions.json`: q-emphasis" in system

    # A first session, with nothing asked yet, gets no such section; neither does a
    # session that may not ask.
    fresh = make_pack()
    assert (
        "already asked the user"
        not in spec_prompts(fresh, fresh.paper(), may_ask=True)[0]
    )
    assert (
        "already asked the user"
        not in spec_prompts(pack, pack.paper(), may_ask=False)[0]
    )

    # If the user ended the questions, the new session is told to ask nothing more.
    brief.finished, brief.finished_by = True, "user"
    save_brief(pack.answers_path, brief)
    assert "ask nothing more" in spec_prompts(pack, pack.paper(), may_ask=True)[0]


def test_every_backend_follows_the_sessions_skills(tmp_path: Path) -> None:
    from paperharness.figure.prompts import PHASE_SKILLS, phase_skills, with_skills
    from paperharness.planner.base import build_planner

    # Every skill a session names exists, and names itself in its front matter.
    for phase, names in PHASE_SKILLS.items():
        for path in phase_skills(phase):
            text = (path / "SKILL.md").read_text(encoding="utf-8")
            assert f"name: {path.name}" in text, (phase, names)
    claude = build_planner("claude_code", cwd=tmp_path, run_dir=tmp_path, phase="draw")
    scripted = build_planner(
        "scripted",
        cwd=tmp_path,
        run_dir=tmp_path,
        phase="draw",
        script=DEMO_DIR / "script.json",
    )
    # Claude Code loads them as plugins; another agent gets them in its prompt.
    assert with_skills("SYSTEM", "draw", claude) == "SYSTEM"
    inlined = with_skills("SYSTEM", "draw", scripted)
    assert inlined.startswith("SYSTEM") and "# Skill: trace-blueprint" in inlined
    assert "name: trace-blueprint" not in inlined  # front matter dropped
