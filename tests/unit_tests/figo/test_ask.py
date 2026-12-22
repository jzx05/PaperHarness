"""Clarifying questions: the question format, the brief, and the spec session's
``ask_user`` and ``confirm_brief`` tools, driven by a scripted asker."""

from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from figo.ask import (
    MAX_QUESTIONS,
    Brief,
    DefaultAsker,
    Question,
    Questions,
    load_brief,
    load_questions,
    save_brief,
)
from figo.figure.spec_tools import SpecTools
from tests.unit_tests.helpers import Replies, spec_data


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
    # The agent's list allows four options; the harness's own questions (a
    # reference picture out of a set) may have more.
    five = _question(options=["a", "b", "c", "d", "e"])
    assert len(Question.model_validate(five).options) == 5
    with pytest.raises(ValidationError, match="at most 4 options"):
        Questions.model_validate({"questions": [five]})


def test_ids_are_unique_and_the_list_is_bounded() -> None:
    with pytest.raises(ValidationError, match="unique"):
        Questions.model_validate({"questions": [_question(), _question()]})
    many = [_question(id=f"q-{index}") for index in range(MAX_QUESTIONS + 1)]
    with pytest.raises(ValidationError):
        Questions.model_validate({"questions": many})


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
    assert reloaded is not None
    answer = reloaded.answered("q-aspect")
    assert answer is not None and answer.answer.startswith("2.4")
    assert load_brief(tmp_path / "missing.json") is None


def test_ask_user_records_answers_and_never_repeats_one(make_pack) -> None:
    pack = make_pack()
    _write_questions(pack, [_question()])
    toolkit = SpecTools(pack=pack, paper=pack.paper(), asker=Replies("", ""))
    assert "ask_user" in toolkit.tool_names()

    first = toolkit.execute_tool("ask_user", {"question_id": "q-aspect"}).data
    # The answer comes back as the user's words; the agent reads the ratio.
    assert first["answer"].startswith("2.4") and "aspect_ratio" not in first
    # The second call reads the record instead of asking again.
    again = toolkit.execute_tool("ask_user", {"question_id": "q-aspect"}).data
    assert again["accepted_default"] and "Already answered" in again["note"]
    brief = load_brief(pack.answers_path)
    answer = brief.answered("q-aspect") if brief is not None else None
    assert answer is not None and answer.answer.startswith("2.4")

    unknown = toolkit.execute_tool("ask_user", {"question_id": "q-missing"}).data
    assert unknown["error"]["code"] == "unknown_question"


def test_an_answer_binds_the_spec_through_the_agent(make_pack) -> None:
    """The harness cannot read a ratio out of prose, and must not pretend to.

    The answer reaches the spec session as words; the prompt tells the agent to
    copy the ratio in. A spec that ignores a *command-line* ratio is still
    refused, because that one is machine-readable.
    """
    pack = make_pack(aspect_ratio=2.4)
    toolkit = SpecTools(pack=pack, paper=pack.paper())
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
    toolkit = SpecTools(pack=pack, paper=pack.paper(), asker=DefaultAsker())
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
    asker = SpecTools(pack=fixed, paper=fixed.paper(), asker=DefaultAsker())
    asker.execute_tool(
        "write_text_file",
        {"path": "figure_spec.json", "content": json.dumps(spec_data())},
    )
    _confirmed_summary(asker)
    assert asker.execute_tool("submit_spec", {}).data["frozen"] is True


def _confirmed_summary(
    toolkit: SpecTools,
    text: str = "# Brief\n\nAll settled.\n\n## Assumptions\n\n- None\n",
) -> None:
    toolkit.pack.summary_path.write_text(text, encoding="utf-8")
    assert toolkit.execute_tool("confirm_brief", {}).data["confirmed"] is True


def test_the_spec_follows_a_summary_the_user_confirmed(make_pack) -> None:
    pack = make_pack(aspect_ratio=560 / 230)
    pack.idea_path.write_text(
        'Draw it about 3:1 with the label "Old Name".', encoding="utf-8"
    )
    replies = Replies("Also mention the critic.", "")
    toolkit = SpecTools(pack=pack, paper=pack.paper(), asker=replies)
    spec = spec_data()
    toolkit.execute_tool(
        "write_text_file", {"path": "figure_spec.json", "content": json.dumps(spec)}
    )
    refused = toolkit.execute_tool("submit_spec", {}).data["error"]["message"]
    assert "confirm_brief" in refused
    summary = (
        "# Brief\n\nEncoder then Decoder; your answer renamed Old Name.\n\n"
        "## Assumptions\n\n- None\n"
    )
    pack.summary_path.write_text(summary, encoding="utf-8")
    # The user corrects the summary first; the agent sees the correction.
    first = toolkit.execute_tool("confirm_brief", {}).data
    assert first == {
        "confirmed": False,
        "correction": "Also mention the critic.",
        "note": first["note"],
    }
    assert "Encoder then Decoder" in replies.questions[0].question
    second = toolkit.execute_tool("confirm_brief", {}).data
    assert second["confirmed"] is True and pack.meta["summary"]["rounds"] == 2
    # Confirmed, the spec goes through.
    assert toolkit.execute_tool("submit_spec", {}).data["frozen"] is True


def test_a_summary_edited_after_confirmation_is_confirmed_again(make_pack) -> None:
    pack = make_pack(aspect_ratio=560 / 230)
    toolkit = SpecTools(pack=pack, paper=pack.paper(), asker=DefaultAsker())
    _confirmed_summary(toolkit)
    assert pack.meta["summary"]["by"] == "default"
    pack.summary_path.write_text("# Brief\n\nSomething else.\n", encoding="utf-8")
    toolkit.execute_tool(
        "write_text_file",
        {"path": "figure_spec.json", "content": json.dumps(spec_data())},
    )
    refused = toolkit.execute_tool("submit_spec", {}).data["error"]["message"]
    assert "changed after the user confirmed it" in refused


def test_a_brief_without_assumptions_cannot_be_confirmed(make_pack) -> None:
    pack = make_pack()
    toolkit = SpecTools(pack=pack, paper=pack.paper(), asker=DefaultAsker())
    pack.summary_path.write_text("# Brief\n\nAll settled.\n", encoding="utf-8")
    result = toolkit.execute_tool("confirm_brief", {})
    assert result.data["error"]["code"] == "no_assumptions"


def test_the_user_must_accept_listed_assumptions(make_pack) -> None:
    pack = make_pack(aspect_ratio=560 / 230)
    toolkit = SpecTools(pack=pack, paper=pack.paper(), asker=Replies(0, 1))
    toolkit.execute_tool(
        "write_text_file",
        {"path": "figure_spec.json", "content": json.dumps(spec_data())},
    )
    pack.summary_path.write_text(
        "# Brief\n\n## Assumptions\n\n- The second stage has no name.\n",
        encoding="utf-8",
    )
    result = toolkit.execute_tool("confirm_brief", {})
    assert result.data["confirmed"] is False
    assert pack.meta["summary"]["assumptions"] == ["The second stage has no name."]
    assert pack.meta["summary"]["assumptions_confirmed"] is False
    refused = toolkit.execute_tool("submit_spec", {}).data["error"]["message"]
    assert "assumptions the user did not accept" in refused


def test_accepted_assumptions_are_recorded_and_allow_the_spec(make_pack) -> None:
    pack = make_pack(aspect_ratio=560 / 230)
    toolkit = SpecTools(pack=pack, paper=pack.paper(), asker=Replies(0, 0))
    toolkit.execute_tool(
        "write_text_file",
        {"path": "figure_spec.json", "content": json.dumps(spec_data())},
    )
    pack.summary_path.write_text(
        "# Brief\n\n## Assumptions\n\n- The second stage has no name.\n",
        encoding="utf-8",
    )
    result = toolkit.execute_tool("confirm_brief", {})
    assert result.data["confirmed"] is True
    assert pack.meta["summary"]["assumptions_confirmed"] is True
    assert toolkit.execute_tool("submit_spec", {}).data["frozen"] is True


def test_a_run_without_an_asker_has_no_ask_tool(make_pack) -> None:
    pack = make_pack()
    toolkit = SpecTools(pack=pack, paper=pack.paper())
    assert "ask_user" not in toolkit.tool_names()


def test_questions_load_errors_are_readable(tmp_path) -> None:
    with pytest.raises(ValueError, match="no question list"):
        load_questions(tmp_path / "questions.json")
    path = tmp_path / "questions.json"
    path.write_text(json.dumps({"questions": [_question(options=["one"])]}))
    with pytest.raises(ValueError, match="options"):
        load_questions(path)


def test_a_run_typed_in_a_terminal_is_sent_to_pi(monkeypatch, capsys) -> None:
    from figo.cli.main import main
    from tests.unit_tests.helpers import TOY_PAPER

    # pi starts figo with pipes; a terminal on stdin means nobody would answer
    # the bridge, so the command says where to run it instead of hanging.
    monkeypatch.setattr("sys.stdin.isatty", lambda: True)
    with pytest.raises(SystemExit) as exited:
        main(["new", str(TOY_PAPER)])
    assert exited.value.code == 2
    assert "/figo-paper" in capsys.readouterr().err


def test_an_external_agent_in_a_terminal_runs_with_no_ask(
    monkeypatch, capsys, tmp_path
) -> None:
    from figo.cli.main import main

    # main() sets FIGO_AGENT from --agent; setting it here restores it after.
    monkeypatch.setenv("FIGO_AGENT", "pi")
    monkeypatch.setattr("sys.stdin.isatty", lambda: True)
    missing = str(tmp_path / "missing.pdf")
    with pytest.raises(SystemExit) as exited:
        main(["new", missing, "--agent", "codex"])
    assert exited.value.code == 2
    assert "pass --no-ask" in capsys.readouterr().err
    # With --no-ask the terminal is fine: the run gets as far as its input.
    with pytest.raises(SystemExit):
        main(["new", missing, "--agent", "codex", "--no-ask"])
    err = capsys.readouterr().err
    assert "--no-ask" not in err and "/figo-paper" not in err


def test_the_spec_prompt_offers_clarification_only_when_asked(make_pack) -> None:
    from figo.figure.prompts import spec_prompts

    pack = make_pack()
    asked, _ = spec_prompts(pack, pack.paper(), may_ask=True)
    not_asked, _ = spec_prompts(pack, pack.paper(), may_ask=False)
    assert "Clarify first" in asked and "ask_user" in asked
    assert "Never guess a spec field" in asked and "Assumption" in asked
    assert "Clarify first" not in not_asked and "ask_user" not in not_asked


def test_the_report_quotes_the_questions_and_answers(make_pack) -> None:
    from figo.figure.report import render_report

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
# Resume
# ---------------------------------------------------------------------------


def test_a_resumed_spec_session_is_told_what_was_already_answered(make_pack) -> None:
    from figo.figure.prompts import spec_prompts

    pack = make_pack()
    _write_questions(
        pack, [_question(), _question(id="q-emphasis", question="What first?")]
    )
    brief = Brief()
    # The user's own words may contain what looks like a template placeholder.
    brief.record(
        __import__("figo.ask", fromlist=["Answer"]).Answer(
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
