"""The revise stage of ``figo edit``: pixels, checks, the plan, one round, the session.

The image model is a mock transport that answers with the figure whose middle
box it recolored (or, for a careless model, moved as a whole); pi's model,
the plan session, and the user are fakes that answer by the question.
"""

from __future__ import annotations

import base64
import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import httpx
import numpy as np
import pytest
from PIL import Image, ImageDraw

from figo.ask import Answer
from figo.canvas.geometry import BBox
from figo.edit import rounds as session
from figo.edit.pack import EditPack, RoundRecord
from figo.edit.revise import gate as checks
from figo.edit.revise import paste
from figo.edit.revise import pipeline as revise
from figo.edit.revise.models import EditSettings
from figo.edit.revise.plan import Change, Plan
from figo.imagegen import (
    GEMINI_ASPECTS,
    OPENAI_MAX_PIXELS,
    OPENAI_MIN_PIXELS,
    ImageModel,
    parse_ratio,
)
from figo.ocr import TextBox
from figo.session.history import sha256
from figo.utils.images import encode_png, open_rgb

ORANGE, BLUE = (240, 160, 80), (150, 190, 240)
#: The middle box of the figure, and the region an edit of it gets.
BOX = BBox(308, 108, 184, 184)
MODEL = ImageModel(api="openai", model="gpt-image-test", base_url="https://img.example/v1",
                   api_key="sk-secret")  # fmt: skip
GEMINI = ImageModel(api="gemini", model="gemini-image-test",
                    base_url="https://img.example/v1beta", api_key="g-secret")  # fmt: skip
PLAN = Plan(
    request="make the middle box light blue",
    summary="The middle box becomes light blue (#96BEF0).",
    style="flat pastel rounded boxes, no outlines",
    changes=[Change(id="c1", target="middle box", region=BOX.to_list(),
                    edit="Fill it light blue (#96BEF0).", keep=[])],
)  # fmt: skip


def figure() -> Image.Image:
    """Three boxes on white, the middle one orange."""
    image = Image.new("RGB", (800, 400), "white")
    draw = ImageDraw.Draw(image)
    for x, color in ((80, (120, 160, 230)), (320, ORANGE), (560, (120, 200, 140))):
        draw.rounded_rectangle((x, 120, x + 160, 280), radius=16, fill=color)
    return image


def model(
    answer: Any, requests: list[httpx.Request] | None = None
) -> httpx.MockTransport:
    """gpt-image or Gemini, by the endpoint asked: every edit answered with
    ``answer(figure)`` on that API's canvas. Gemini answers at twice the
    canvas's size, as it picks its own resolution."""
    original = figure()

    def handle(request: httpx.Request) -> httpx.Response:
        if requests is not None:
            requests.append(request)
        api = "gemini" if request.url.path.endswith(":generateContent") else "openai"
        surface = paste.canvas_for(*original.size, api)
        drawn = paste.on_canvas(answer(original), surface)
        if api == "openai":
            png = base64.b64encode(encode_png(drawn)).decode()
            return httpx.Response(200, json={"data": [{"b64_json": png}]})
        drawn = drawn.resize((surface.width * 2, surface.height * 2))
        png = base64.b64encode(encode_png(drawn)).decode()
        part = {"inlineData": {"mimeType": "image/png", "data": png}}
        return httpx.Response(
            200, json={"candidates": [{"content": {"parts": [part]}}]}
        )

    return httpx.MockTransport(handle)


def recolored(image: Image.Image) -> Image.Image:
    """The edit asked for, repainted a shade off white like gpt-image does,
    plus a mark outside the region, which pasting must drop."""
    copy = Image.eval(image, lambda v: max(0, v - 3))
    draw = ImageDraw.Draw(copy)
    draw.rounded_rectangle((320, 120, 480, 280), radius=16, fill=BLUE)
    draw.rectangle((0, 0, 40, 40), fill=(0, 0, 0))
    return copy


def moved(image: Image.Image, by: int = 8) -> Image.Image:
    """A careless model: the edit, with the figure redrawn ``by`` px to the right."""
    copy = Image.new("RGB", image.size, "white")
    copy.paste(recolored(image), (by, 0))
    return copy


def lost(image: Image.Image) -> Image.Image:
    """A model that redrew something else: the figure 40 px off, past 2% of 800."""
    return moved(image, 40)


class Consult:
    """pi's model as the judge: every change done, or ``problem`` for each."""

    def __init__(self, problem: str = "") -> None:
        self.problem = problem
        self.prompts: list[str] = []

    def __call__(
        self, prompt: str, files: Mapping[str, bytes], *, title: str | None = None
    ) -> str:
        assert set(files) == {"before.png", "after.png"}
        self.prompts.append(prompt)
        return json.dumps({"changes": [
            {"id": "c1", "done": not self.problem, "problem": self.problem}
        ]})  # fmt: skip


class Asker:
    """The user: answers each question by its id (without the ``q-`` and any
    number) from ``replies``, an option index or typed text, in order."""

    def __init__(self, **replies: list[int | str]) -> None:
        self.replies = replies
        self.questions: list[Any] = []

    def ask(self, question, *, accepted):
        self.questions.append(question)
        key = question.id.removeprefix("q-").rstrip("-0123456789")
        reply = self.replies[key].pop(0)
        if isinstance(reply, int):
            return Answer(question.id, question.options[reply], option=reply)
        return Answer(question.id, reply)


class Planner:
    """The plan session: returns ``plans`` in turn (``None``: cancelled),
    noting each request, the drawing it replans from, and what failed."""

    def __init__(self, *plans: Plan | None) -> None:
        self.plans = list(plans)
        self.requests: list[tuple[str, list[str], Path | None, str]] = []

    def __call__(
        self,
        round_dir: Path,
        request: str,
        history: Sequence[str],
        image: Path | None = None,
        failed: str = "",
    ) -> Plan | None:
        self.requests.append((request, list(history), image, failed))
        plan = self.plans.pop(0)
        if plan is not None:
            # What the real plan session leaves: plan.json, confirmed as it is.
            written = plan.model_copy(update={"request": request})
            (round_dir / "plan.json").write_text(
                written.model_dump_json(), encoding="utf-8"
            )
            digest = sha256((round_dir / "plan.json").read_bytes())
            RoundRecord(round_dir).add(
                "confirmations", {"answer": "yes", "plan_sha256": digest}
            )
        return plan


def down() -> httpx.MockTransport:
    """A relay with no channel for the model: every request answers 503."""
    return httpx.MockTransport(lambda request: httpx.Response(
        503, json={"error": {"code": "model_not_found"}}))  # fmt: skip


@pytest.fixture(autouse=True)
def no_ocr(monkeypatch):
    """The figure has no text; the text check has its own tests."""
    monkeypatch.setattr(checks, "read_text", lambda png: [])


@pytest.fixture
def pack(tmp_path) -> EditPack:
    path = tmp_path / "figure.png"
    path.write_bytes(encode_png(figure()))
    return EditPack.create(path, tmp_path / "packs")


# -- pixels -------------------------------------------------------------------


@pytest.mark.parametrize("size", [(800, 400), (4000, 3000), (3000, 500), (120, 90)])
def test_the_canvas_follows_the_gpt_image_size_rules(size: tuple[int, int]) -> None:
    surface = paste.canvas_for(size[0], size[1], "openai")
    assert surface.width % 16 == 0 and surface.height % 16 == 0
    assert OPENAI_MIN_PIXELS <= surface.width * surface.height <= OPENAI_MAX_PIXELS
    assert max(surface.width, surface.height) <= 3 * min(surface.width, surface.height)
    # The original fits without stretching: one scale for both sides.
    assert surface.content[0] <= surface.width and surface.content[1] <= surface.height
    assert abs(surface.content[0] / surface.content[1] - size[0] / size[1]) < 0.02


@pytest.mark.parametrize(
    ("size", "canvas"),
    [((1920, 912), (2048, 1024)), ((800, 400), (2048, 1024)), ((1000, 1000), (2048, 2048)),
     ((1600, 900), (2048, 1152)), ((900, 1600), (1152, 2048)), ((1500, 1000), (1536, 1024)),
     ((3000, 500), (2048, 1024)), ((120, 90), (1536, 1024))],
)  # fmt: skip
def test_the_gpt_image_canvas_pads_to_its_closest_listed_size(
    size: tuple[int, int], canvas: tuple[int, int]
) -> None:
    # A relay takes only listed sizes ("1920x912" came back HTTP 400), so the
    # original is padded to the closest one, as for Gemini, not cut to its own.
    surface = paste.canvas_for(size[0], size[1], "openai")
    assert (surface.width, surface.height) == canvas
    assert (surface.width, surface.height) in paste.OPENAI_CANVASES


@pytest.mark.parametrize("size", [(800, 400), (1919, 899), (3000, 500), (500, 900)])
def test_the_gemini_canvas_pads_to_its_closest_ratio(size) -> None:
    surface = paste.canvas_for(size[0], size[1], "gemini")
    # Unscaled, only padded right or bottom, to a ratio Gemini draws at.
    assert surface.scale == 1.0 and surface.content == size
    assert surface.width >= size[0] and surface.height >= size[1]
    assert surface.width == size[0] or surface.height == size[1]
    ratio = surface.width / surface.height
    assert any(abs(ratio / parse_ratio(t) - 1) < 0.01 for t in GEMINI_ASPECTS)


def test_pasting_back_keeps_the_outside_and_matches_the_tint() -> None:
    original = figure()
    pasted = paste.paste(original, recolored(original), [BOX])
    outside = np.ones((400, 800), bool)
    outside[108:292, 308:492] = False
    assert (np.asarray(pasted)[outside] == np.asarray(original)[outside]).all()
    assert pasted.getpixel((400, 200)) == (
        153,
        193,
        243,
    )  # the edit, lifted by the 3 levels the repaint lost
    assert pasted.getpixel((10, 10)) == (255, 255, 255)  # the mark outside is gone
    # Inside the region, the repainted white is back to the figure's white: no seam.
    assert pasted.getpixel((312, 112)) == (255, 255, 255)


def test_a_small_move_is_measured_and_undone() -> None:
    original = figure()
    dx, dy = paste.shift(original, moved(original), [BOX])
    assert abs(dx - 8) < 1 and abs(dy) < 1
    assert max(map(abs, paste.shift(original, recolored(original), [BOX]))) < 1
    # Moved back, the box's left edge is where it was: x = 320, not 328.
    aligned = paste.align(moved(original), dx, dy)
    assert aligned.getpixel((322, 200)) == BLUE
    assert aligned.getpixel((318, 200))[0] > 240


# -- checks -------------------------------------------------------------------


def line(text: str) -> TextBox:
    return TextBox(text, BBox(0, 0, 10, 10), 0.9)


def test_the_text_check_holds_each_change_to_its_plan() -> None:
    change = Change(id="c2", target="encoder", region=[0, 0, 10, 10],
                    edit="Rename 'Encoder' to 'ViT Encoder'.",
                    new_text=["ViT Encoder"], keep=["Decoder"])  # fmt: skip
    before = [line("Encoder"), line("Decoder"), line("x_t")]
    assert (
        checks.text_findings(
            change, before, [line("ViT Encoder"), line("Decoder"), line("x_t")]
        )
        == []
    )
    found = [f.message for f in checks.text_findings(change, before, [line("Encoder")])]
    assert found == [
        "c2: the text 'Decoder' is gone", "c2: the text 'x_t' is gone",
        "c2: the text 'ViT Encoder' was not written",
    ]  # fmt: skip


def test_the_judge_answers_change_by_change() -> None:
    two = PLAN.model_copy(
        update={
            "changes": [*PLAN.changes, PLAN.changes[0].model_copy(update={"id": "c2"})]
        }
    )

    def judge(answer: str) -> list[str]:
        def consult(
            prompt: str, files: Mapping[str, bytes], *, title: str | None = None
        ) -> str:
            return answer

        return [f.message for f in checks.judge(consult, two, b"", b"")]

    done = {"id": "c1", "done": True, "problem": ""}
    assert judge(json.dumps({"changes": [done, {**done, "id": "c2"}]})) == []
    assert judge(
        "so: "
        + json.dumps(
            {"changes": [done, {"id": "c2", "done": False, "problem": "Still orange."}]}
        )
    ) == ["c2: Still orange."]
    assert judge(json.dumps({"changes": [done]})) == ["c2: the judge did not answer it"]
    with pytest.raises(ValueError, match="no verdict"):
        judge("looks fine")


# -- one round ------------------------------------------------------------------


def test_the_prompt_comes_from_the_plan() -> None:
    assert "style: flat boxes. Whatever" in revise.compose_prompt(
        PLAN.model_copy(update={"style": "flat boxes。"})
    )
    plan = PLAN.model_copy(
        update={"changes": [PLAN.changes[0].model_copy(update={"keep": ["Encoder"]})]}
    )
    prompt = revise.compose_prompt(plan)
    assert "1. middle box: Fill it light blue (#96BEF0)." in prompt
    assert "The figure's style: flat pastel rounded boxes, no outlines" in prompt
    assert "Keep these texts exactly as written: 'Encoder'" in prompt


def test_a_round_keeps_what_it_sent_and_its_attempt(tmp_path) -> None:
    requests: list[httpx.Request] = []
    edit = revise.draw(figure(), PLAN, [MODEL], Consult(), tmp_path,
                       transport=model(recolored, requests))  # fmt: skip
    assert edit.passed and edit.attempts == 1 and edit.image == tmp_path / "1.png"
    assert edit.image is not None
    assert open_rgb(edit.image.read_bytes()).getpixel((400, 200)) == (153, 193, 243)
    # What the attempt sent is on disk; the request carried no mask and the canvas size.
    sent = tmp_path / "request"
    assert (sent / "prompt.txt").read_text(encoding="utf-8") == revise.compose_prompt(
        PLAN
    )
    # 800 x 400 is scaled to the listed 2048 x 1024 for the API, so the canvas is kept too.
    assert (sent / "canvas-openai.png").is_file() and not (sent / "mask.png").exists()
    assert len(requests) == 1
    body = requests[0].content
    assert b'name="mask"' not in body and b"2048x1024" in body
    (attempt,) = RoundRecord(tmp_path).data["attempts"]
    assert attempt["image"] == "1.png" and attempt["raw"] == "1-raw.png"
    assert attempt["model"] == "gpt-image-test" and attempt["findings"] == []
    assert "sk-secret" not in (tmp_path / "round.json").read_text(encoding="utf-8")


def test_gemini_edits_on_its_own_canvas(tmp_path) -> None:
    requests: list[httpx.Request] = []
    edit = revise.draw(figure(), PLAN, [GEMINI], Consult(), tmp_path,
                       transport=model(recolored, requests))  # fmt: skip
    # Its answer, twice the canvas's size, is brought back to the original's pixels.
    assert edit.passed and edit.image is not None
    assert open_rgb(edit.image.read_bytes()).size == (800, 400)
    assert open_rgb(edit.image.read_bytes()).getpixel((400, 200)) == (153, 193, 243)
    # 800 x 400 is 2:1, closest to 16:9, so it went padded to 800 x 450.
    (request,) = requests
    body = json.loads(request.content)
    assert body["generationConfig"]["imageConfig"]["aspectRatio"] == "16:9"
    sent = open_rgb((tmp_path / "request" / "canvas-gemini.png").read_bytes())
    assert sent.size == (800, 450)
    assert "g-secret" not in (tmp_path / "round.json").read_text(encoding="utf-8")


def test_a_failing_edit_is_redrawn_from_the_same_plan_and_every_try_kept(
    tmp_path,
) -> None:
    consult = Consult()
    edit = revise.draw(
        figure(), PLAN, [MODEL], consult, tmp_path, transport=model(lost)
    )
    tries = 1 + revise.RETRIES
    # Shift failures still retry (the model may stabilise); content failures don't.
    assert not edit.passed and edit.attempts == tries
    for n in range(1, tries + 1):
        assert (tmp_path / f"{n}.png").is_file() and (
            tmp_path / f"{n}-raw.png"
        ).is_file()
    assert edit.findings[0].check == "shift"
    assert len(RoundRecord(tmp_path).data["attempts"]) == tries
    # The rules failed, so the judge was never asked.
    assert consult.prompts == []


def test_the_judge_fails_an_edit_the_rules_pass(tmp_path) -> None:
    edit = revise.draw(figure(), PLAN, [MODEL], Consult("Still orange."), tmp_path,
                       transport=model(recolored))  # fmt: skip
    assert [f.message for f in edit.findings] == ["c1: Still orange."]


# -- the session ------------------------------------------------------------------


def test_a_planned_edit_is_kept_as_a_version(pack) -> None:
    asker = Asker(edit=["make the middle box light blue", ""], keep=[0])
    planner = Planner(PLAN)
    events: list[tuple[str, Any]] = []
    kept = session.run(pack, EditSettings([MODEL]), Consult(), asker, planner,
                       events=lambda kind, data: events.append((kind, data)),
                       transport=model(recolored))  # fmt: skip
    assert kept == 1 and planner.requests == [
        ("make the middle box light blue", [], None, "")
    ]
    version = pack.versions[-1]
    assert version["summary"] == PLAN.summary and version["edit"] == "rounds/1/1.png"
    assert pack.rounds == [{"folder": "rounds/1", "status": "kept", "version": 0,
                            "request": "make the middle box light blue"}]  # fmt: skip
    keep = asker.questions[1]
    assert keep.question == f"Keep this edit? {pack.root / 'rounds' / '1' / '1.png'}"
    assert keep.options == [session.KEEP, session.DISCARD] and keep.reply == "options"
    kinds = [kind for kind, _ in events]
    assert kinds[:2] == ["stage", "drawing"] and kinds.count("candidate") == 1
    assert events[1][1] == {"total": 1, "what": "edit", "models": ["gpt-image-test"]}
    assert ("result", {"status": "version 1", "exports": ["versions/v1.png"]}) in events


def test_the_next_plan_sees_the_kept_edits_and_undo_goes_back(pack) -> None:
    asker = Asker(edit=["make it blue", "now bigger", "undo", "undo", ""], keep=[0, 0])
    planner = Planner(PLAN, PLAN)
    kept = session.run(pack, EditSettings([MODEL]), Consult(), asker, planner,
                       transport=model(recolored))  # fmt: skip
    assert planner.requests[1] == ("now bigger", [PLAN.summary], None, "")
    assert kept == 0 and len(pack.versions) == 1
    assert [q.reply for q in asker.questions if q.id == "q-edit"] == ["text"] * 5


def test_a_cancelled_plan_draws_nothing(pack) -> None:
    asker = Asker(edit=["make it blue", ""])
    session.run(pack, EditSettings([MODEL]), Consult(), asker, Planner(None),
                transport=model(recolored))  # fmt: skip
    assert pack.rounds[0]["status"] == "cancelled" and len(pack.versions) == 1
    assert not (pack.root / "rounds" / "1" / "request").exists()


def test_a_failed_edit_is_replanned_once_from_the_drawing(pack) -> None:
    # The model redraws the figure 40 px off, every time: the round fails, the
    # agent gets one replan from the failed drawing, that fails too, and the
    # user discards it.
    asker = Asker(edit=["make it blue", ""], keep=[1, 0])
    planner = Planner(PLAN, PLAN, PLAN, PLAN)
    session.run(
        pack, EditSettings([MODEL]), Consult(), asker, planner, transport=model(lost)
    )
    first, fix = planner.requests[0], planner.requests[1]
    assert first[0] == "make it blue" and first[2] is None and first[3] == ""
    # The fix keeps the user's words; what failed comes as its own note, and
    # the image it replans from is the last attempt's drawing.
    assert fix[0] == "make it blue" and fix[2] is not None
    assert "the image model moved the figure by (+40" in fix[3]
    assert fix[2].name.endswith(".png") and fix[2].read_bytes()
    # Replanned once, not twice: the second failure goes to the user.
    assert [r["status"] for r in pack.rounds] == ["failed", "failed"]
    choice = asker.questions[1]
    assert choice.options == [session.KEEP_ANYWAY, session.DISCARD, session.REPLAN]


def test_a_confirmed_round_that_drew_nothing_is_offered_again(pack) -> None:
    # The relay answered 503 every time: the round failed with no image.
    asker = Asker(edit=["make it blue", ""], keep=[0])
    session.run(pack, EditSettings([MODEL]), Consult(), asker, Planner(PLAN),
                transport=down())  # fmt: skip
    folder = pack.unfinished_round()
    assert folder is not None and folder.name == "1"
    # On resume the confirmed plan is drawn again, with no new plan session.
    asker, planner = Asker(resume=[0], keep=[0], edit=[""]), Planner()
    kept = session.run(pack, EditSettings([MODEL]), Consult(), asker, planner,
                       transport=model(recolored))  # fmt: skip
    assert kept == 1 and planner.requests == []
    assert asker.questions[0].options == [session.REDRAW, session.DROP]
    assert pack.rounds[-1] == {"folder": "rounds/2", "status": "kept", "version": 0,
                               "request": "make it blue", "redraw_of": "rounds/1"}  # fmt: skip
    assert pack.unfinished_round() is None


def test_a_round_recorded_before_versions_were_kept_is_offered(pack) -> None:
    # Packs from before rounds named their version: with no edit kept before
    # it, the round can only have edited the original.
    session.run(pack, EditSettings([MODEL]), Consult(), Asker(edit=["make it blue", ""], keep=[0]),
                Planner(PLAN), transport=down())  # fmt: skip
    del pack.rounds[-1]["version"]
    pack.save()
    record = RoundRecord(pack.root / "rounds" / "1")
    del record.data["version"]
    record.save()
    assert pack.unfinished_round() == pack.root / "rounds" / "1"
    pack.rounds.insert(0, {"folder": "rounds/0", "status": "kept", "request": "x"})
    assert pack.unfinished_round() is None


class StopAt:
    """The user stopping the run at a question (pi closed, /figo-stop): the
    asker raises, as figo does when it is interrupted mid-question."""

    def __init__(self, question_id: str, **replies: list[int | str]) -> None:
        self.inner, self.stop = Asker(**replies), question_id

    def ask(self, question, *, accepted):
        if question.id.startswith(self.stop):
            raise KeyboardInterrupt
        return self.inner.ask(question, accepted=accepted)


def test_a_confirmed_round_stopped_before_its_record_is_offered(pack) -> None:
    # 503 on every try, then the user stops at "No edit was drawn." instead of
    # answering: edit.json never hears of the round.
    with pytest.raises(KeyboardInterrupt):
        session.run(pack, EditSettings([MODEL]), Consult(), StopAt("q-keep", edit=["make it blue"]),
                    Planner(PLAN), transport=down())  # fmt: skip
    assert pack.rounds == []
    assert pack.unfinished_round() == pack.root / "rounds" / "1"
    asker = Asker(resume=[0], keep=[0], edit=[""])
    kept = session.run(pack, EditSettings([MODEL]), Consult(), asker, Planner(),
                       transport=model(recolored))  # fmt: skip
    assert kept == 1 and pack.rounds[-1]["request"] == "make it blue"
    assert pack.rounds[-1]["redraw_of"] == "rounds/1"


def test_a_round_stopped_before_its_plan_was_confirmed_is_not_offered(pack) -> None:
    pack.new_round()  # the plan session was cut off: no plan.json, no confirmation
    assert pack.unfinished_round() is None


def test_escaping_the_redraw_question_keeps_the_round(pack) -> None:
    session.run(pack, EditSettings([MODEL]), Consult(), Asker(edit=["make it blue", ""], keep=[0]),
                Planner(PLAN), transport=down())  # fmt: skip
    # Escape (then Cancel run) reaches figo as no option: not a choice to drop.
    asker = Asker(resume=["done"], edit=[""])
    session.run(pack, EditSettings([MODEL]), Consult(), asker, Planner())
    assert pack.rounds[-1]["status"] == "failed"
    assert pack.unfinished_round() == pack.root / "rounds" / "1"


def test_a_dropped_round_is_not_offered_again(pack) -> None:
    session.run(pack, EditSettings([MODEL]), Consult(), Asker(edit=["make it blue", ""], keep=[0]),
                Planner(PLAN), transport=down())  # fmt: skip
    asker = Asker(resume=[1], edit=[""])
    assert session.run(pack, EditSettings([MODEL]), Consult(), asker, Planner()) == 0
    assert pack.rounds[-1]["status"] == "dropped" and pack.unfinished_round() is None


def test_a_round_whose_version_moved_on_is_not_offered(pack) -> None:
    session.run(pack, EditSettings([MODEL]), Consult(), Asker(edit=["make it blue", ""], keep=[0]),
                Planner(PLAN), transport=down())  # fmt: skip
    pack.add_version(encode_png(figure()), summary="another edit")
    assert pack.unfinished_round() is None


def test_a_round_that_drew_an_image_is_not_offered_again(pack) -> None:
    # Drawn and discarded: the user saw it, so there is nothing to pick up.
    session.run(pack, EditSettings([MODEL]), Consult(), Asker(edit=["make it blue", ""], keep=[1]),
                Planner(PLAN), transport=model(recolored))  # fmt: skip
    assert pack.rounds[-1]["status"] == "discarded" and pack.unfinished_round() is None


def test_progress_says_where_the_edit_stands(pack) -> None:
    session.run(pack, EditSettings([MODEL]), Consult(), Asker(edit=["make it blue", ""], keep=[0]),
                Planner(PLAN), transport=down())  # fmt: skip
    progress = pack.progress()
    assert progress["status"] == "version 0"
    assert progress["blueprint"] == str(pack.current)
    assert progress["sessions"] == [{"phase": "round 1", "request": "make it blue",
                                     "gate_passed": False}]  # fmt: skip
    assert "unfinished round" in progress["next"]


# -- settings and pack ------------------------------------------------------------------


def test_gpt_image_and_gemini_edit() -> None:
    entry = {"base_url": "https://x/v1", "model": "gpt-image-2", "api_key": "k"}
    gemini = {**entry, "model": "gemini-3-nano-image", "api": "gemini"}
    settings = EditSettings.from_config({"edit": {"models": [entry, gemini]}})
    # An entry that names no API is gpt-image's, unlike [[image.models]].
    assert [m.api for m in settings.models] == ["openai", "gemini"]
    with pytest.raises(ValueError, match="api must be"):
        EditSettings.from_config({"edit": {"models": [{**entry, "api": "dall-e"}]}})
    with pytest.raises(ValueError, match=r"no edit model configured"):
        EditSettings.from_config({})
    with pytest.raises(ValueError, match="figo editer use"):
        EditSettings.from_config({"edit": {"models": [{**entry, "enabled": False}]}})


def test_the_pack_numbers_rounds_and_keeps_undone_files(pack) -> None:
    assert pack.root.name.endswith("-edit-figure") and pack.current.name == "v0.png"
    assert pack.new_round().name == "1" and pack.new_round().name == "2"
    path = pack.add_version(b"png", summary="x")
    assert pack.undo() and path.is_file() and not pack.undo()


def test_a_small_move_passes_and_a_large_one_fails() -> None:
    assert checks.shift_findings(15.9, -3, (800, 400)) == []
    (finding,) = checks.shift_findings(40, 0, (800, 400))
    assert finding.message == (
        "the image model moved the figure by (+40.0, +0.0) px; "
        "at most 16 px (2% of its long side) is corrected"
    )


def test_an_edit_moved_a_little_is_corrected_and_passes(tmp_path) -> None:
    edit = revise.draw(
        figure(), PLAN, [MODEL], Consult(), tmp_path, transport=model(moved)
    )
    assert edit.passed and edit.attempts == 1
    assert RoundRecord(tmp_path).data["attempts"][0]["shift"][0] > 7
