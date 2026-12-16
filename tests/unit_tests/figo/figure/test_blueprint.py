"""Candidates and the choice of blueprint; offline."""

from __future__ import annotations

import json
from typing import Any

import pytest

from figo.ask import DefaultAsker
from figo.figure.blueprint import REDRAW, choose_blueprint
from figo.figure.candidates import (
    BlueprintError,
    compose_prompt,
    make_candidates,
    prompt_record,
    system_prompt,
)
from figo.figure.spec import FigureSpec, load_spec
from figo.imagegen import ImageResult, ImageSettings
from figo.vector.pipeline import CANVAS_WIDTH, start_source
from tests.unit_tests.helpers import DEMO_DIR, Replies, prepare_blueprint

DEMO_SPEC = json.loads((DEMO_DIR / "spec.json").read_text(encoding="utf-8"))
DEMO_LAYOUT = json.loads((DEMO_DIR / "layout.json").read_text(encoding="utf-8"))
BLUEPRINT = (DEMO_DIR / "blueprint.png").read_bytes()


def _settings(models: int = 1, directions: int = 1) -> ImageSettings:
    entries = [
        {"base_url": "https://x/v1", "model": f"m{i}", "api_key": "k"}
        for i in range(models)
    ]
    return ImageSettings.from_config(
        {"image": {"directions": directions, "models": entries}}, environ={}
    )


def test_candidates_keep_the_exact_prompt_and_their_screening(
    make_pack, fake_image_model
) -> None:
    spec_data = {
        **DEMO_SPEC,
        "image_prompts": [DEMO_SPEC["image_prompts"][0], "x" * 60],
    }
    pack = make_pack(spec_data, style="muted colors")
    spec = load_spec(pack.spec_path)
    records = make_candidates(pack, spec, _settings(models=2, directions=2))
    assert [r["name"] for r in records] == ["c1", "c2", "c3", "c4"]
    assert [(r["model"], r["direction"]) for r in records] == [
        ("m0", 0), ("m0", 1), ("m1", 0), ("m1", 1),
    ]  # fmt: skip
    sent = {call["prompt"] for call in fake_image_model}
    # Every request carries the fixed system prompt beside its user prompt.
    # No picture sets the look, so the default look comes too; the pack's
    # style note goes in the user prompt, and the default look defers to it.
    assert {call["system"] for call in fake_image_model} == {
        system_prompt(default_look=True)
    }
    assert "SIZE AND DENSITY" in system_prompt(default_look=False)
    assert "DEFAULT LOOK" not in system_prompt(default_look=False)
    assert "DEFAULT LOOK" in system_prompt(default_look=True)
    # Without a sketch no input image goes along (the client adds a canvas).
    assert all(call["images"] == [] for call in fake_image_model)
    for record in records:
        # The .txt holds exactly what was sent: the system prompt, then the user
        # prompt with the direction and the style.
        text = (pack.root / record["prompt"]).read_text(encoding="utf-8")
        user = text.split("=== USER PROMPT ===\n\n", 1)[1].rstrip("\n")
        assert text == prompt_record(system_prompt(default_look=True), user)
        assert user in sent and "Style: muted colors" in user
        assert (pack.root / record["image"]).read_bytes() == BLUEPRINT
    screening = records[0]["screening"]
    # The demo blueprint shows every label of the demo spec.
    assert screening["score"] == 1.0 and screening["missing"] == []
    saved = json.loads((pack.candidates_dir / "c1.json").read_text(encoding="utf-8"))
    assert saved["provenance"]["model"] == "m0" and saved["ocr"]


def test_a_candidate_that_fails_twice_is_recorded_and_none_drawn_stops_the_run(
    make_pack, monkeypatch
) -> None:
    from figo.figure import candidates

    attempts: list[str] = []

    def failing(prompt: str, **kwargs: Any) -> ImageResult:
        attempts.append(prompt)
        return ImageResult(None, {"error": "HTTP 503: overloaded"})

    monkeypatch.setattr(candidates, "generate_image", failing)
    pack = make_pack(DEMO_SPEC)
    with pytest.raises(BlueprintError, match="503"):
        make_candidates(pack, load_spec(pack.spec_path), _settings())
    assert len(attempts) == 2  # one retry
    record = pack.meta["blueprint"]["candidates"][0]
    assert record["image"] is None and record["attempts"] == 2
    assert record["fallback"] is None  # no fallback configured
    assert (pack.candidates_dir / "c1.txt").is_file()  # the prompt is kept anyway


def test_a_second_call_draws_only_the_candidates_the_relay_dropped(
    make_pack, monkeypatch, fake_image_model
) -> None:
    from figo.figure import candidates

    drawn = candidates.generate_image  # the fake: every request is drawn
    dropped: list[str] = []

    def drop_the_second(prompt: str, **kwargs: Any) -> ImageResult:
        if "x" * 60 in prompt:
            dropped.append(prompt)
            return ImageResult(None, {"error": "HTTP 503: no available channel"})
        return drawn(prompt, **kwargs)

    spec_data = {
        **DEMO_SPEC,
        "image_prompts": [DEMO_SPEC["image_prompts"][0], "x" * 60],
    }
    pack = make_pack(spec_data)
    spec = load_spec(pack.spec_path)
    monkeypatch.setattr(candidates, "generate_image", drop_the_second)
    first = make_candidates(pack, spec, _settings(directions=2))
    assert [bool(r["image"]) for r in first] == [True, False] and len(dropped) == 2
    kept = (pack.root / first[0]["image"]).read_bytes()

    monkeypatch.setattr(candidates, "generate_image", drawn)
    fake_image_model.clear()
    second = make_candidates(pack, spec, _settings(directions=2))
    # Only c2 is asked for again; c1 keeps its record and its picture.
    (asked,) = fake_image_model
    assert "x" * 60 in asked["prompt"]
    assert (
        second[0] == first[0] and (pack.root / second[0]["image"]).read_bytes() == kept
    )
    assert second[1]["image"] and pack.meta["blueprint"]["candidates"] == second
    # A second model adds its own candidates; m0's stay as they were.
    fake_image_model.clear()
    make_candidates(pack, spec, _settings(models=2, directions=2))
    assert sorted(call["model"].model for call in fake_image_model) == ["m1", "m1"]


def test_a_failing_endpoint_hands_the_candidate_to_the_fallback(
    make_pack, monkeypatch
) -> None:
    from figo.figure import candidates

    asked: list[str] = []
    real = candidates.generate_image

    def quota(prompt: str, **kwargs: Any) -> ImageResult:
        asked.append(kwargs["model"].base_url)
        if kwargs["model"].base_url == "https://main/v1":
            return ImageResult(None, {"error": "HTTP 429: Resource exhausted"})
        return real(prompt, **kwargs)

    monkeypatch.setattr(candidates, "generate_image", quota)
    settings = ImageSettings.from_config(
        {
            "image": {
                "models": [
                    {"base_url": "https://main/v1", "model": "m", "api_key": "k"}
                ],
                "fallbacks": [{"base_url": "https://other/v1", "api_key": "k2"}],
            }
        },
        environ={},
    )
    pack = make_pack(DEMO_SPEC)
    (record,) = make_candidates(pack, load_spec(pack.spec_path), settings)
    # The model's own endpoint is asked ATTEMPTS times, then the fallback.
    assert asked == ["https://main/v1", "https://main/v1", "https://other/v1"]
    assert record["image"] and record["fallback"] == 0 and record["attempts"] == 3
    assert record["error"] is None


def test_drawing_reports_each_attempt_and_each_drawing(make_pack, monkeypatch) -> None:
    from figo.figure import candidates

    calls = iter([ImageResult(None, {"error": "HTTP 429: busy"}), None])
    real = candidates.generate_image

    def flaky(prompt: str, **kwargs: Any) -> ImageResult:
        return next(calls, None) or real(prompt, **kwargs)

    monkeypatch.setattr(candidates, "generate_image", flaky)
    events: list[tuple[str, dict]] = []
    pack = make_pack(DEMO_SPEC)
    make_candidates(
        pack,
        load_spec(pack.spec_path),
        _settings(),
        events=lambda t, d: events.append((t, d)),
    )
    jobs = [{"name": "c1", "model": "m0", "direction": 1}]
    assert events == [
        ("drawing", {"total": 1, "models": ["m0"], "jobs": jobs}),
        ("candidate", {"name": "c1", "attempt": 1, "error": "HTTP 429: busy"}),
        ("candidate", {"name": "c1", "image": "blueprint/candidates/c1.png"}),
    ]


def test_drawing_events_name_each_job_and_mark_the_last_failure(
    make_pack, monkeypatch
) -> None:
    """A front end labels every slot from the start, and knows when a
    candidate has no try left (pi/figo/progress.ts)."""
    from figo.figure import candidates

    real = candidates.generate_image

    def m1_down(prompt: str, **kwargs: Any) -> ImageResult:
        if kwargs["model"].model == "m1":
            return ImageResult(None, {"error": "HTTP 503: down\nretry later"})
        return real(prompt, **kwargs)

    monkeypatch.setattr(candidates, "generate_image", m1_down)
    events: list[tuple[str, dict]] = []
    pack = make_pack(DEMO_SPEC)
    make_candidates(
        pack,
        load_spec(pack.spec_path),
        _settings(models=2),
        events=lambda t, d: events.append((t, d)),
    )
    (drawing,) = [d for t, d in events if t == "drawing"]
    # Directions count from 1, as the reference event's do.
    assert drawing["jobs"] == [
        {"name": "c1", "model": "m0", "direction": 1},
        {"name": "c2", "model": "m1", "direction": 1},
    ]
    failed = [d for t, d in events if t == "candidate" and d["name"] == "c2"]
    assert len(failed) == candidates.ATTEMPTS
    assert [d.get("final", False) for d in failed] == [False] * (len(failed) - 1) + [
        True
    ]


def test_without_an_asker_the_best_screened_candidate_becomes_the_blueprint(
    make_pack, fake_image_model
) -> None:
    pack = make_pack(DEMO_SPEC)
    spec = load_spec(pack.spec_path)
    make_candidates(pack, spec, _settings())
    chosen = choose_blueprint(pack, spec, _settings(), DefaultAsker())
    assert chosen["name"] == "c1"
    assert pack.blueprint_path.read_bytes() == BLUEPRINT
    assert pack.meta["blueprint"]["chosen_by"] == "default"
    # Every candidate stays in candidates/, the chosen one too: blueprint.png
    # is a copy, so the pick can be compared with the rest afterwards.
    assert (pack.candidates_dir / "c1.png").read_bytes() == BLUEPRINT
    (record,) = pack.meta["blueprint"]["candidates"]
    assert record["image"] == "blueprint/candidates/c1.png"
    assert pack.candidate_image("c1") == pack.candidates_dir / "c1.png"
    assert (pack.candidates_dir / "c1.json").is_file()
    ocr = json.loads(pack.blueprint_ocr_path.read_text(encoding="utf-8"))
    assert {line["text"] for line in ocr["lines"]} >= {"Encoder", "Planner", "Critic"}


def test_feedback_edits_a_candidate_and_redraw_draws_it_again(
    make_pack, fake_image_model
) -> None:
    pack = make_pack(DEMO_SPEC)
    spec = load_spec(pack.spec_path)
    settings = _settings()
    make_candidates(pack, spec, settings)
    asker = Replies("c1: make the arrows thinner", 2, 0)
    chosen = choose_blueprint(pack, spec, settings, asker)
    # The edit sent c1's image with the user's words.
    edit = fake_image_model[1]
    assert "make the arrows thinner" in edit["prompt"]
    assert [name for name, _ in edit["images"]] == ["c1.png"]
    # An edit keeps c1's look: no default look comes on top of it.
    assert edit["system"] == system_prompt(default_look=False)
    # Then the redraw option drew the edit again from the same prompt and input.
    second = asker.questions[1]
    assert second.options[0].startswith("c1-e1:") and second.options[-1] == REDRAW
    redraw = fake_image_model[2]
    assert redraw["prompt"] == edit["prompt"] and redraw["images"] == edit["images"]
    assert (
        chosen["name"] == "c1-e1-r1" and pack.meta["blueprint"]["chosen_by"] == "user"
    )
    rounds = pack.meta["blueprint"]["rounds"]
    assert [list(r)[-1] for r in rounds] == ["feedback", "redraw", "chose"]
    record = (pack.candidates_dir / "c1-e1.txt").read_text(encoding="utf-8")
    assert "=== USER PROMPT ===\n\nEdit this method figure" in record


def test_a_user_prompt_holds_the_direction_the_sketch_request_and_the_style() -> None:
    from figo.figure.style import StyleInputs

    prompt = compose_prompt("A diagram.", style=StyleInputs(note="muted"), sketch=True)
    assert prompt.startswith("Redraw the attached sketch")
    assert prompt.endswith("A diagram.\n\nStyle: muted")
    # Text sizes follow the image model; the prompt asks for none.
    assert "font size" not in prompt.casefold()


def test_the_structure_block_is_not_sent_to_the_image_model() -> None:
    prompt = compose_prompt("A diagram.")
    assert "STRUCTURE" not in prompt
    assert "- Observation" not in prompt


def test_an_edited_spec_discards_what_the_old_one_drew(make_pack) -> None:
    from figo.figure.pipeline import adopt_user_spec

    pack = make_pack(DEMO_SPEC)
    prepare_blueprint(pack)
    start_source(pack, FigureSpec.model_validate(DEMO_SPEC).canvas(CANVAS_WIDTH))
    pack.layout_path.write_text(json.dumps(DEMO_LAYOUT), encoding="utf-8")
    adopt_user_spec(pack)  # unchanged: nothing is discarded
    assert pack.blueprint_path.is_file() and pack.source_path.is_file()
    pack.spec_path.write_text(json.dumps(DEMO_SPEC, indent=1), encoding="utf-8")
    adopt_user_spec(pack)
    assert pack.intact("spec") and pack.meta["spec"]["by"] == "user"
    assert pack.meta["blueprint"] is None and not pack.blueprint_dir.exists()
    assert not pack.layout_path.exists() and not pack.source_path.exists()
    assert not pack.awaiting_layout


def test_the_inset_direction_wins_a_near_tie() -> None:
    from figo.figure.blueprint import _ranked

    def drawn(name: str, direction: int, score: float) -> dict:
        return {
            "name": name,
            "image": "x",
            "direction": direction,
            "screening": {"score": score},
        }

    panels, inset = drawn("c1", 1, 0.97), drawn("c2", 0, 0.95)
    assert [c["name"] for c in _ranked([panels, inset])] == ["c2", "c1"]
    clearly_better = drawn("c1", 1, 0.99)
    assert _ranked([clearly_better, drawn("c2", 0, 0.80)])[0]["name"] == "c1"
