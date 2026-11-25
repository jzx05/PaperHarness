"""The plan session of ``figo edit``: its file, its gate, its tools, and a
whole session replayed by the scripted planner."""

from __future__ import annotations

import json

import pytest
from PIL import Image

from figo.canvas.geometry import BBox
from figo.edit.pack import EditPack
from figo.edit.revise import session as planning
from figo.edit.revise.plan import Change, Plan, plan_problems
from figo.edit.revise.plan_tools import PlanToolkit
from figo.figure.intent import Answer
from figo.ocr import TextBox
from figo.utils.images import encode_png

REQUEST = "把 Encoder 变红"
LINES = [TextBox("Encoder", BBox(340, 190, 120, 20), 0.9)]


def change(**fields) -> Change:
    return Change(**{"id": "c1", "target": "Encoder box", "region": [320, 120, 160, 160],
                     "edit": "Fill it soft red (#F4A0A0).", "keep": ["Encoder"], **fields})  # fmt: skip


def plan(**fields) -> Plan:
    return Plan(**{"request": REQUEST, "summary": "Fill the Encoder box soft red (#F4A0A0).",
                   "style": "flat pastel boxes", "changes": [change()], **fields})  # fmt: skip


class Asker:
    """The user: answers each question by its id prefix, in order."""

    def __init__(self, **replies) -> None:
        self.replies = replies
        self.questions = []

    def ask(self, question, *, accepted):
        self.questions.append(question)
        reply = self.replies[question.id.removeprefix("q-").rstrip("-0123456789")].pop(
            0
        )
        if isinstance(reply, int):
            return Answer(question.id, question.options[reply], option=reply)
        return Answer(question.id, reply)


@pytest.fixture
def pack(tmp_path) -> EditPack:
    path = tmp_path / "figure.png"
    path.write_bytes(encode_png(Image.new("RGB", (800, 400), "white")))
    return EditPack.create(path, tmp_path / "packs")


def toolkit(pack: EditPack, asker: Asker) -> PlanToolkit:
    return PlanToolkit(root=pack.root, round_dir=pack.new_round(), image=pack.current,
                       request=REQUEST, lines=LINES, asker=asker)  # fmt: skip


def write(kit: PlanToolkit, value: Plan) -> None:
    kit.plan_path.write_text(value.model_dump_json(), encoding="utf-8")


def test_plan_problems_name_the_change_and_the_amount() -> None:
    size = (800, 400)
    assert plan_problems(plan(), REQUEST, size, LINES) == []
    found = plan_problems(
        plan(request="other", changes=[change(id="c2", region=[700, 0, 140, 50],
                                              keep=["Decoder"])]),
        REQUEST, size, LINES,
    )  # fmt: skip
    assert found == [
        "request: keep the user's words as the harness wrote them",
        "changes: number them c1, c2, ... in order, not ['c2']",
        "c2: the region reaches 40 px past the image's right edge (800 x 400)",
        "c2: keep names 'Decoder', which the figure's text does not show",
    ]


def test_the_gate_holds_the_session_until_the_plan_is_confirmed_unchanged(pack) -> None:
    asker = Asker(plan=["make it darker", 0])
    kit = toolkit(pack, asker)
    # The harness wrote the request; the plan is still empty.
    assert json.loads(kit.plan_path.read_text(encoding="utf-8"))["request"] == REQUEST
    assert not kit.verdict().passed
    write(kit, plan())
    preview = kit.execute_tool("preview_regions", {})
    assert preview.data["problems"] == [] and len(preview.images) == 1
    assert kit.regions_path.is_file()
    # A correction comes back to the agent; the next confirmation passes.
    assert kit.execute_tool("confirm_plan", {}).data["correction"] == "make it darker"
    assert not kit.verdict().passed
    assert kit.execute_tool("confirm_plan", {}).data["confirmed"]
    assert kit.verdict().passed
    question = asker.questions[-1]
    assert question.question.startswith(
        f"Is this the edit you want? Regions: {kit.regions_path}\n\n"
    )
    assert question.question.endswith("Fill the Encoder box soft red (#F4A0A0).")
    assert (
        question.images == [str(kit.regions_path)]
        and question.reply == "options_or_text"
    )
    # figo's record: the correction, then the yes with the plan it confirmed.
    confirmations = kit.record.data["confirmations"]
    assert [c["answer"] for c in confirmations] == ["make it darker", "yes"]
    assert set(confirmations[1]) == {"answer", "plan_sha256"}
    # Changed after the confirmation: the gate says so.
    write(kit, plan(summary="something else"))
    assert "changed after the user confirmed" in kit.verdict().findings[-1]["message"]


def test_a_cancelled_plan_ends_the_session(pack) -> None:
    kit = toolkit(pack, Asker(plan=[1]))
    write(kit, plan())
    assert kit.execute_tool("confirm_plan", {}).data["cancelled"]
    assert kit.verdict().passed and kit.cancelled


def test_an_invalid_plan_is_not_shown_to_the_user(pack) -> None:
    asker = Asker()
    kit = toolkit(pack, asker)
    write(kit, plan(changes=[change(region=[0, 0, 0, 10])]))
    result = kit.execute_tool("confirm_plan", {})
    assert (
        result.is_error
        and "c1: the region [0.0, 0.0, 0.0, 10.0] has no area"
        in result.data["error"]["message"]
    )
    assert asker.questions == []


def test_a_question_may_show_a_picture_of_the_pack_only(pack) -> None:
    asker = Asker(which=[0])
    kit = toolkit(pack, asker)
    write(kit, plan())
    kit.execute_tool("preview_regions", {})
    question = {"id": "q-which", "question": "Which Encoder?", "options": ["Left", "Right"],
                "images": ["rounds/1/regions.png"]}  # fmt: skip
    kit.questions_path.write_text(
        json.dumps({"questions": [question]}), encoding="utf-8"
    )
    assert (
        kit.execute_tool("ask_user", {"question_id": "q-which"}).data["answer"]
        == "Left"
    )
    assert asker.questions[0].images == [str(kit.regions_path)]
    assert kit.record.data["answers"] == {"q-which": "Left"}
    # Recorded, so asking again returns the answer without asking.
    assert (
        kit.execute_tool("ask_user", {"question_id": "q-which"}).data["note"]
        == "Already answered."
    )
    outside = {**question, "id": "q-out", "images": ["../../etc/passwd"]}
    kit.questions_path.write_text(
        json.dumps({"questions": [outside]}), encoding="utf-8"
    )
    assert (
        kit.execute_tool("ask_user", {"question_id": "q-out"}).data["error"]["code"]
        == "bad_image"
    )


def test_the_agent_writes_only_its_plan_and_questions(pack) -> None:
    kit = toolkit(pack, Asker())
    assert (
        kit.guard_edit(kit.plan_path) is None
        and kit.guard_edit(kit.questions_path) is None
    )
    for path in (kit.record.path, pack.current, pack.root / "edit.json"):
        assert kit.guard_edit(path) is not None


def test_a_scripted_plan_session_returns_the_confirmed_plan(
    pack, tmp_path, monkeypatch
) -> None:
    monkeypatch.setattr("figo.ocr.read_text", lambda png: LINES)
    content = plan().model_dump_json()
    script = tmp_path / "script.json"
    script.write_text(json.dumps({"plan": [
        {"tool": "read_skill", "args": {"name": "edit-plan"}},
        {"tool": "write_text_file", "args": {"path": "rounds/1/plan.json", "content": content}},
        {"tool": "preview_regions"},
        {"tool": "confirm_plan"},
        {"tool": "finish", "args": {"status": "success", "summary": "planned"}},
    ]}), encoding="utf-8")  # fmt: skip
    asker = Asker(plan=[0])
    run = planning.plan_session(pack, asker, planner="scripted", script=script)
    folder = pack.new_round()
    confirmed = run(folder, REQUEST, ["Input box is red."])
    assert confirmed == plan()
    session = pack.state_dir / "runs" / "round1-plan"
    assert not (folder / "session").exists()
    user = (session / "user_prompt.md").read_text(encoding="utf-8")
    assert (
        REQUEST in user
        and "- Input box is red." in user
        and '"text": "Encoder"' in user
    )
    system = (session / "system_prompt.md").read_text(encoding="utf-8")
    assert "`edit-plan`" in system and "rounds/1/plan.json" not in system
    assert json.loads((session / "result.json").read_text(encoding="utf-8"))["verdict"][
        "passed"
    ]


def test_the_plan_and_questions_are_english_whatever_the_request(pack) -> None:
    mixed = plan(style="扁平学术示意图。", changes=[change(target="Decoder 梯形")])
    assert plan_problems(mixed, REQUEST, (800, 400), LINES) == [
        "style: write it in English (it holds '扁')",
        "c1.target: write it in English (it holds '梯')",
    ]
    kit = toolkit(pack, Asker())
    question = {"id": "q-which", "question": "哪一个?", "options": ["Left", "Right"]}
    kit.questions_path.write_text(
        json.dumps({"questions": [question]}), encoding="utf-8"
    )
    result = kit.execute_tool("ask_user", {"question_id": "q-which"})
    assert result.data["error"]["code"] == "not_english"


def test_a_region_is_enlarged_measured_and_diffed(tmp_path) -> None:
    from PIL import ImageDraw

    from figo.utils.images import open_rgb

    image = Image.new("RGB", (400, 200), "white")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((40, 40, 200, 160), radius=12, fill=(244, 176, 131),
                           outline=(31, 61, 120), width=3)  # fmt: skip
    path = tmp_path / "figure.png"
    path.write_bytes(encode_png(image))
    pack = EditPack.create(path, tmp_path / "packs")
    kit = PlanToolkit(
        root=pack.root, round_dir=pack.new_round(), image=pack.current,
        request=REQUEST, lines=[TextBox("Encoder", BBox(70, 90, 80, 20), 0.9)],
        asker=Asker(),
    )  # fmt: skip
    region = [40, 40, 160, 120]
    zoomed = kit.execute_tool("view_region", {"region": region})
    assert not zoomed.is_error and open_rgb(zoomed.images[0]).size == (1280, 960)
    measured = kit.execute_tool("measure_region", {"region": region})
    frame, text = measured.data["frame"], measured.data["text"]
    assert frame["fill"] == "#f4b083" and frame["stroke"] == "#1f3d78"
    assert 2 <= frame["stroke_width"] <= 4 and 8 <= frame["radius"] <= 16
    assert text["lines"] == ["Encoder"] and text["size"] > 0
    # Without the image it replans from, there is nothing to diff against.
    refused = kit.execute_tool("diff_region", {"region": region})
    assert refused.is_error and "no earlier image" in json.dumps(refused.data)
    after = image.copy()
    ImageDraw.Draw(after).rectangle((60, 60, 100, 100), fill="red")
    attempt = tmp_path / "attempt.png"
    attempt.write_bytes(encode_png(after))
    fixing = PlanToolkit(
        root=pack.root, round_dir=pack.new_round(), image=attempt,
        before=pack.current, request=REQUEST, lines=[], asker=Asker(),
    )  # fmt: skip
    diffed = fixing.execute_tool("diff_region", {"region": region})
    assert 0.02 < diffed.data["changed"] < 0.5 and diffed.images
