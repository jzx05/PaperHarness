"""Clarifying questions: the question format, the terminal dialogue, and the binding.

The dialogue reads from and writes to injected streams, so these tests drive
the same code the CLI runs without a terminal.
"""

from __future__ import annotations

import json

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
from tests.unit_tests.helpers import spec_data


def _question(**overrides) -> dict:
    data = {
        "id": "q-aspect",
        "question": "What shape should the figure be?",
        "why": "It decides the canvas and the layout.",
        "options": ["2.4 (wide, two panels)", "1.6 (near square)", "3.0 (one long row)"],
        "recommended": 0,
        "field": "aspect",
    }
    return {**data, **overrides}


def _write_questions(pack, items: list[dict]) -> None:
    pack.questions_path.parent.mkdir(parents=True, exist_ok=True)
    pack.questions_path.write_text(
        json.dumps({"questions": items}), encoding="utf-8"
    )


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
    brief.record(DefaultAsker().ask(Question.model_validate(_question()), accepted=brief))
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
    assert load_brief(pack.brief_path).answered("q-aspect").answer.startswith("2.4")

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
    brief.record(DefaultAsker().ask(Question.model_validate(_question()), accepted=brief))
    save_brief(pack.brief_path, brief)
    report = render_report(pack)
    assert "What shape should the figure be?" in report
    assert "2.4 (wide, two panels) (recommended)" in report
    assert "You were not asked" in report

