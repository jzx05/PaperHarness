"""Exemplar sets: a shared style, kept by a style session after the spec."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from figo.canvas.geometry import BBox
from figo.cli.main import main
from figo.figure.blueprint import make_candidates, screen, system_prompt
from figo.figure.exemplars import Induction, choose_references
from figo.figure.pack import Pack
from figo.figure.spec import FigureSpec, load_spec
from figo.figure.style import PREFERENCES_HEADING
from figo.figure.style_tools import ExemplarTools, StyleTools
from figo.imagegen import ImageSettings
from figo.library.store import Exemplar, Library
from figo.ocr import TextBox
from tests.unit_tests.helpers import DEMO_DIR, TOY_PAPER, Replies

DEMO_SPEC = json.loads((DEMO_DIR / "spec.json").read_text(encoding="utf-8"))
PNG = (DEMO_DIR / "blueprint.png").read_bytes()
PANELS = [f"a/panels-{n}" for n in range(1, 7)]
SECRET = "a caption only the library knows"


def _analysis(exemplar_id: str) -> str:
    """A library analysis in the judge's format: layout first, then the look."""
    return (
        f"1. **Composition**: COMPOSITION-ONLY three columns.\n\n"
        f"2. **Visual vocabulary**: VOCABULARY-ONLY token squares.\n\n"
        f"3. **Palette**: Stage cards in figure {exemplar_id[-1]} are mint (#C1E3D0).\n\n"
        f"4. **Depth and Finish**: Pale stage cards with soft shadows.\n\n"
        f"5. **Text**: Bold sans-serif stage titles.\n\n"
        f"6. **Arrows**: Thin black elbows with filled heads."
    )


@pytest.fixture(autouse=True)
def replay(quiet_asker):
    """Every run here is a replayed figure task: no model, no dialogs."""


def _library(root: Path) -> Library:
    """Six stage-panel figures and one of another structure."""
    library = Library(root)
    for exemplar_id in PANELS:
        library.add(
            Exemplar(exemplar_id, f"Paper {exemplar_id}", f"{SECRET} {exemplar_id}",
                     structure="stage_panels", review="keep",
                     analysis=_analysis(exemplar_id)),
            PNG,
        )  # fmt: skip
    library.add(
        Exemplar("a/loop", "Paper loop", "an agent loop", structure="method_shaped",
                 review="keep"),
        PNG,
    )  # fmt: skip
    library.save()
    return library


def _trait(what: str, evidence: list[str]) -> dict[str, Any]:
    return {"what": what, "evidence": evidence}


def _induction(direction: int = 1, **changes: Any) -> dict[str, Any]:
    """A set whose every trait three of the six figures show."""
    half = PANELS[:3]
    contract = {
        "palette": [
            {"hex": "#dbe8f7", "role": "stage fills", "evidence": half},
            {"hex": "#f6c26b", "role": "the loss tags", "evidence": half},
            {"hex": "#333333", "role": "outlines and text", "evidence": PANELS},
        ],
        "richness": [_trait("every card holds a small glyph of its output", half)],
        "finish": [_trait("dashed stage frames with generous corner rounding", half)],
        "lines_and_text": [_trait("thin dark arrows, labels of two words", half)],
        **changes.pop("contract", {}),
    }
    return {"direction": direction, "ids": PANELS, "contract": contract,
            **changes}  # fmt: skip


def _settings(directions: int = 1) -> ImageSettings:
    return ImageSettings.from_config(
        {"image": {"directions": directions,
                   "models": [{"base_url": "https://x/v1", "model": "m", "api_key": "k"}]}},
        environ={},
    )  # fmt: skip


def test_a_trait_fewer_than_half_the_set_show_is_refused(make_pack, tmp_path) -> None:
    pack = make_pack(DEMO_SPEC)
    tools = ExemplarTools(pack, _library(tmp_path), own_paper="", directions=1)
    compared = tools.compare_exemplars(PANELS)
    assert compared.images and len(compared.data["exemplars"]) == 6
    assert tools.compare_exemplars(["a/nope"]).is_error

    def refusal(**changes: Any) -> str:
        result = tools.induce_style([Induction(**_induction(**changes))])
        assert result.is_error
        return result.data["error"]["message"]

    lonely = {"finish": [_trait("a thick black frame", PANELS[:2])]}
    assert "shown by 2 of 6 figures; a shared trait needs 3" in refusal(contract=lonely)
    assert "evidence ['a/loop'] is not in the set" in refusal(
        contract={"finish": [_trait("dashed frames", [*PANELS[:3], "a/loop"])]}
    )
    shadow = {"finish": [_trait("soft drop shadows under the cards", PANELS[:3])]}
    assert "asks for a shadow" in refusal(contract=shadow)
    glossy = {"finish": [_trait("glossy module cards", PANELS[:3])]}
    assert "asks for a glossy or glowing finish" in refusal(contract=glossy)
    assert "mixes structures" in refusal(ids=[*PANELS[:5], "a/loop"])
    assert "not in the library" in refusal(ids=[*PANELS[:5], "a/nope"])
    # Too few to share anything.
    with pytest.raises(ValueError, match="at least 4 items"):
        Induction(**_induction(ids=PANELS[:3]))
    # A count of modules is not a hex color.
    with pytest.raises(ValueError, match="String should match pattern"):
        Induction(**_induction(contract={"palette": [{"hex": "3 panels", "role": "x",
                                                      "evidence": PANELS}] * 3}))  # fmt: skip
    # Nothing refused was kept.
    assert not pack.exemplars_path.exists()


def test_the_set_and_its_contract_are_kept_in_the_pack(make_pack, tmp_path) -> None:
    pack = make_pack(DEMO_SPEC)
    library = _library(tmp_path)
    toolkit = StyleTools(pack=pack, library=library, own_paper="", directions=1)
    assert {"web_search", "web_fetch"} <= set(toolkit.tool_names())
    assert not toolkit.verdict().passed
    assert "direction(s) 1 have no style" in toolkit.verdict().findings[0]["message"]
    result = toolkit.execute_tool("induce_style", {"sets": [_induction()]})
    assert not result.is_error, result.data
    assert toolkit.verdict().passed
    # The session writes nothing but this copy, and never the frozen spec.
    assert toolkit.execute_tool(
        "write_text_file", {"path": "figure_spec.json", "content": "{}"}
    ).is_error
    (record,) = json.loads(pack.exemplars_path.read_text(encoding="utf-8"))
    assert record["ids"] == PANELS
    assert record["structure"] == "stage_panels"
    assert (
        "representatives" not in record and "reference" not in record
    )  # not asked yet
    assert sorted(p.name for p in pack.exemplars_dir.glob("set-*.png")) == [
        f"set-1-{n}.png" for n in range(1, 7)
    ]
    analysis = pack.exemplars_analysis_path.read_text(encoding="utf-8")
    assert "#dbe8f7: stage fills" in analysis and "Pale stage cards" in analysis
    # The pack keeps what is sent, so it shows it even once the library changes.
    library.image_path(PANELS[0]).unlink()
    assert (pack.exemplars_dir / "set-1-1.png").read_bytes() == PNG


def test_each_direction_sends_its_own_contract_and_reference(
    make_pack, tmp_path, fake_image_model
) -> None:
    spec = {**DEMO_SPEC, "image_prompts": [
        *DEMO_SPEC["image_prompts"],
        "Stage panels: the same content in three side-by-side framed panels.",
    ]}  # fmt: skip
    pack = make_pack(spec)
    tools = ExemplarTools(pack, _library(tmp_path), own_paper="", directions=2)
    second = _induction(2)
    assert not tools.induce_style(
        [Induction(**_induction()), Induction(**second)]
    ).is_error
    # The user picks figure 2 for direction 1 and figure 5 for direction 2.
    choose_references(pack, Replies(1, 4))
    records = make_candidates(pack, load_spec(pack.spec_path), _settings(2))
    calls = sorted(fake_image_model, key=lambda c: "Stage panels:" in c["prompt"])
    assert [n for n, _ in calls[0]["references"]] == ["set-1-2.png"]
    assert [n for n, _ in calls[1]["references"]] == ["set-2-5.png"]
    prompt = calls[0]["prompt"]
    # The picked figure (the second of direction 1) speaks for the look: the
    # prompt points at it and carries the look sections of its own analysis,
    # not what the whole set shares, and never its layout or parts.
    assert "look of the attached figure" in prompt
    assert "Palette: Stage cards in figure 2 are mint (#C1E3D0)." in prompt
    for section in ("Text: Bold", "Arrows: Thin", "Depth and finish: Pale"):
        assert section in prompt
    assert "Color the data marks" in prompt
    # The look sections follow the LOOK paragraph directly, with no preamble.
    assert (
        "draw none of them" not in prompt
        and "How the attached figure looks" not in prompt
    )
    assert "COMPOSITION-ONLY" not in prompt and "VOCABULARY-ONLY" not in prompt
    assert "shared by" not in prompt and "#dbe8f7" not in prompt
    assert "For this figure" not in prompt  # the prompt says what is drawn
    assert "Take only the look" not in prompt
    # The figures' own text and the evidence stay out of the request.
    assert SECRET not in prompt and "a/panels" not in prompt
    # Without the user's own style, nothing overrides the picked figure.
    assert "Where looks differ" not in prompt
    assert {r["exemplar"] for r in records} == {",".join(PANELS)}


@pytest.mark.parametrize("own", ["reference", "note"])
def test_the_users_own_style_wins_over_the_picked_figure(
    make_pack, tmp_path, fake_image_model, isolated_home, own
) -> None:
    pack = make_pack(DEMO_SPEC, style="thick outlines" if own == "note" else "")
    if own == "reference":
        pack.references_dir.mkdir(exist_ok=True)
        (pack.references_dir / "ref-1.png").write_bytes(PNG)
    tools = ExemplarTools(pack, _library(tmp_path), own_paper="", directions=1)
    tools.induce_style([Induction(**_induction())])
    choose_references(pack, None)  # no asker: the recommended figure
    spec = load_spec(pack.spec_path)
    make_candidates(pack, spec, _settings())
    (call,) = fake_image_model
    first = (
        "the user's style note" if own == "note" else "the user's own reference images"
    )
    order = f"Where looks differ, follow this order: {first}, then the attached figure"
    assert f"{order} from the library." in call["prompt"]
    assert call["prompt"].rstrip().endswith("the rules you were given.")
    assert [n for n, _ in call["references"]][-1] == "set-1-1.png"


def test_a_picked_figure_without_look_sections_sends_its_picture_alone(
    make_pack, tmp_path, fake_image_model
) -> None:
    library = _library(tmp_path)
    for exemplar_id in PANELS:  # analyses written before the judge's format
        library.get(exemplar_id).analysis = "Pale stage cards, drawn loosely."
    library.save()
    pack = make_pack(DEMO_SPEC)
    ExemplarTools(pack, library, own_paper="", directions=1).induce_style(
        [Induction(**_induction())]
    )
    choose_references(pack, Replies(0))
    make_candidates(pack, load_spec(pack.spec_path), _settings())
    prompt = fake_image_model[0]["prompt"]
    assert "look of the attached figure" in prompt
    assert "Palette:" not in prompt and "draw none of them" not in prompt
    assert "drawn loosely" not in prompt


def test_a_picked_figure_sets_colors_and_shapes_over_the_standing_ones(
    make_pack, tmp_path, fake_image_model, isolated_home
) -> None:
    """With a reference picked, its colors win: the standing palette and the
    default look stay out. With none picked, the default look comes, and the
    standing palette with it, ahead of it where they differ."""
    (isolated_home / "preferences").mkdir(exist_ok=True)
    (isolated_home / "preferences" / "preferences.md").write_text(
        "PALETTE\n- Fills: #CAD7E5 #FBDDBF", encoding="utf-8"
    )
    picked = make_pack(DEMO_SPEC)
    ExemplarTools(picked, _library(tmp_path), own_paper="", directions=1).induce_style(
        [Induction(**_induction())]
    )
    choose_references(picked, Replies(0))
    make_candidates(picked, load_spec(picked.spec_path), _settings())
    (call,) = fake_image_model
    assert "#CAD7E5" not in call["prompt"] and PREFERENCES_HEADING not in call["prompt"]
    assert "look of the attached figure" in call["prompt"]
    assert call["system"] == system_prompt(default_look=False)
    assert "COMPOSITION" in call["system"]  # the rules every figure keeps
    # No picture picked: the default look, the standing palette, the set's style.
    none = make_pack(DEMO_SPEC)
    ExemplarTools(none, _library(tmp_path), own_paper="", directions=1).induce_style(
        [Induction(**_induction())]
    )
    choose_references(none, Replies(6))  # the last option: no reference image
    make_candidates(none, load_spec(none.spec_path), _settings())
    call = fake_image_model[1]
    assert call["references"] == []
    assert (
        "#CAD7E5" in call["prompt"] and "shared by 6 method figures" in call["prompt"]
    )
    assert call["system"] == system_prompt(default_look=True)


def test_screening_counts_text_the_spec_does_not_name() -> None:
    spec = FigureSpec.model_validate(DEMO_SPEC)
    label = spec.components[0].label

    texts = [label, "Memory Retriever", "x", "42", spec.title]
    lines = [TextBox(t, BBox(0, 40 * n, 10, 10), 1.0) for n, t in enumerate(texts)]
    found = screen(lines, spec)
    assert found["extra"] == ["Memory Retriever"] and found["extra_lines"] == 1


def test_a_run_keeps_its_style_between_spec_and_blueprint(
    tmp_path: Path, capsys, isolated_home: Path, offline
) -> None:
    _library(isolated_home / "library" / "paper")
    demo = json.loads((DEMO_DIR / "script.json").read_text(encoding="utf-8"))
    for steps in (demo["spec"],):
        for step in steps:
            if "content_file" in step.get("args", {}):
                step["args"]["content_file"] = str(
                    DEMO_DIR / step["args"]["content_file"]
                )
    style = [
        {"tool": "find_exemplars", "args": {"query": "stage cards", "structure": "stage_panels"}},
        {"tool": "induce_style", "args": {"sets": [_induction()]}},
        {"tool": "finish", "args": {"status": "success", "summary": "styles kept"}},
    ]  # fmt: skip
    script = tmp_path / "script.json"
    script.write_text(json.dumps({**demo, "style": style}), encoding="utf-8")
    root = tmp_path / "pack"
    offline(script)
    status = main(["--log-level", "WARNING", "--json", "new", str(TOY_PAPER),
                   "--pack", str(root), "--stop-after-style"])  # fmt: skip
    out = json.loads(capsys.readouterr().out)["data"]
    assert status == 0 and out["status"] == "spec_ready"
    pack = Pack.open(root)
    assert [s["phase"] for s in pack.meta["sessions"]] == ["spec", "style"]
    # The spec session chose no exemplar: the style session did.
    spec_run = pack.runs_dir / pack.meta["sessions"][0]["run_id"]
    assert "find_exemplars" not in (spec_run / "system_prompt.md").read_text(
        encoding="utf-8"
    )
    style_run = pack.runs_dir / pack.meta["sessions"][1]["run_id"]
    prompt = (style_run / "system_prompt.md").read_text(encoding="utf-8")
    assert "`induce-style`" in prompt and "{{" not in prompt
    (record,) = json.loads(pack.exemplars_path.read_text(encoding="utf-8"))
    assert record["ids"] == PANELS
    # A resumed run goes on to the blueprint without a second style session.
    status = main(["--log-level", "WARNING", "--json", "resume", str(root)])  # fmt: skip
    capsys.readouterr()
    pack = Pack.open(root)
    assert [s["phase"] for s in pack.meta["sessions"]] == ["spec", "style"]
    assert status == 0 and pack.result["status"] == "blueprint_ready"
    report = pack.report_path.read_text(encoding="utf-8")
    assert "a set per direction" in report and "`a/panels-6`" in report


def test_without_reviewed_figures_there_is_no_style_session(
    tmp_path: Path, capsys, offline
) -> None:
    root = tmp_path / "pack"
    offline(DEMO_DIR / "script.json")
    status = main(["--log-level", "WARNING", "--json", "new", str(TOY_PAPER),
                   "--pack", str(root)])  # fmt: skip
    capsys.readouterr()
    pack = Pack.open(root)
    assert status == 0 and [s["phase"] for s in pack.sessions] == ["spec"]
    assert pack.result["status"] == "blueprint_ready"


def test_a_user_palette_keeps_the_shared_palette_out_of_the_request(
    make_pack, tmp_path, fake_image_model, isolated_home
) -> None:
    """One request never names two palettes: with the user's hex colors in the
    preferences, the image model takes those and decides which part gets which."""
    (isolated_home / "preferences").mkdir(exist_ok=True)
    (isolated_home / "preferences" / "preferences.md").write_text(
        "PALETTE\n- Fills: #CAD7E5 #FBDDBF", encoding="utf-8"
    )
    pack = make_pack(DEMO_SPEC)
    ExemplarTools(pack, _library(tmp_path), own_paper="", directions=1).induce_style(
        [Induction(**_induction())]
    )
    make_candidates(pack, load_spec(pack.spec_path), _settings())
    prompt = fake_image_model[0]["prompt"]
    assert "#CAD7E5" in prompt and "#dbe8f7" not in prompt
    assert "stage fills" not in prompt and "Palette:" not in prompt
    assert "Richness:" in prompt and "Finish:" in prompt
    # The pack keeps the set's palette.
    (record,) = json.loads(pack.exemplars_path.read_text(encoding="utf-8"))
    assert record["contract"]["palette"][0]["hex"] == "#dbe8f7"


def test_the_default_look_comes_unless_a_picture_sets_the_look(
    make_pack, tmp_path, fake_image_model
) -> None:
    """Without a picture to take the look from, the default look comes with
    every request; a shared style only adds to it, so its palette stays in
    the pack. A picked figure or the user's own reference keeps it out."""
    # Nothing at all: the default look.
    bare = make_pack(DEMO_SPEC)
    make_candidates(bare, load_spec(bare.spec_path), _settings())
    assert "DEFAULT LOOK" in fake_image_model[0]["system"]
    # A shared style, no picture: the default look, and the set's style without
    # its palette, so one request never names two palettes.
    shared = make_pack(DEMO_SPEC)
    ExemplarTools(shared, _library(tmp_path), own_paper="", directions=1).induce_style(
        [Induction(**_induction())]
    )
    make_candidates(shared, load_spec(shared.spec_path), _settings())
    call = fake_image_model[1]
    assert "DEFAULT LOOK" in call["system"] and "COMPOSITION" in call["system"]
    assert "shared by 6 method figures" in call["prompt"]
    assert "Palette:" not in call["prompt"] and "#dbe8f7" not in call["prompt"]
    assert "Richness:" in call["prompt"]
    # The user's own reference: its look, not the default.
    own = make_pack(DEMO_SPEC)
    own.references_dir.mkdir(exist_ok=True)
    (own.references_dir / "ref-1.png").write_bytes(PNG)
    make_candidates(own, load_spec(own.spec_path), _settings())
    assert "DEFAULT LOOK" not in fake_image_model[2]["system"]


def test_the_reference_is_scaled_before_it_goes_to_the_image_model(
    make_pack, tmp_path, fake_image_model
) -> None:
    from figo.figure.exemplars import REFERENCE_SIDE
    from figo.utils.images import open_rgb
    from tests.unit_tests.helpers import make_png

    pack = make_pack(DEMO_SPEC)
    ExemplarTools(pack, _library(tmp_path), own_paper="", directions=1).induce_style(
        [Induction(**_induction())]
    )
    (pack.exemplars_dir / "set-1-1.png").write_bytes(
        make_png(4000, 1000, (200, 220, 240))
    )
    choose_references(pack, Replies(0))
    make_candidates(pack, load_spec(pack.spec_path), _settings())
    sent = dict(fake_image_model[0]["references"])
    assert max(open_rgb(sent["set-1-1.png"]).size) == REFERENCE_SIDE
    # The pack keeps the original.
    assert open_rgb((pack.exemplars_dir / "set-1-1.png").read_bytes()).width == 4000


def test_the_style_session_sees_the_users_preferences(
    make_pack, isolated_home: Path
) -> None:
    from figo.figure.prompts import style_prompts

    pack = make_pack(DEMO_SPEC)
    spec = load_spec(pack.spec_path)
    assert PREFERENCES_HEADING not in style_prompts(pack, spec, directions=1)[1]
    (isolated_home / "preferences").mkdir(exist_ok=True)
    (isolated_home / "preferences" / "preferences.md").write_text(
        "Flat pastel boxes.", encoding="utf-8"
    )
    user = style_prompts(pack, spec, directions=1)[1]
    assert f"{PREFERENCES_HEADING}\n\nFlat pastel boxes." in user


def test_the_style_prompt_asks_for_five_exemplars(make_pack) -> None:
    from figo.figure.prompts import style_prompts

    pack = make_pack(DEMO_SPEC)
    system, _ = style_prompts(pack, load_spec(pack.spec_path), directions=1)
    assert "keep a set of 5 figures" in system
    assert "at least 4, at most 8" in system


def test_a_redraw_sends_the_reference_its_prompt_names(
    make_pack, tmp_path, fake_image_model
) -> None:
    from figo.figure.blueprint import choose_blueprint
    from tests.unit_tests.helpers import Replies

    pack = make_pack(DEMO_SPEC)
    ExemplarTools(pack, _library(tmp_path), own_paper="", directions=1).induce_style(
        [Induction(**_induction())]
    )
    spec = load_spec(pack.spec_path)
    choose_references(pack, Replies(2))
    make_candidates(pack, spec, _settings())
    # One candidate: option 1 is "draw again", then the user takes the first.
    choose_blueprint(pack, spec, _settings(), Replies(1, 0))
    first, redraw = fake_image_model
    assert "look of the attached figure" in redraw["prompt"]
    assert redraw["system"] == first["system"]
    assert redraw["references"] == first["references"]
    assert [n for n, _ in redraw["references"]] == ["set-1-3.png"]


def test_the_user_may_take_no_reference_picture(
    make_pack, tmp_path, fake_image_model
) -> None:
    pack = make_pack(DEMO_SPEC)
    ExemplarTools(pack, _library(tmp_path), own_paper="", directions=1).induce_style(
        [Induction(**_induction())]
    )
    asker = Replies(6)  # the last option: none
    choose_references(pack, asker)
    question = asker.questions[0]
    assert (
        question.options[-1] == "None: no reference image"
        and len(question.options) == 7
    )
    assert question.recommended == 0 and len(question.images) == 6
    # Each figure's option names its picture by absolute path, to open it.
    for option, image in zip(question.options, question.images, strict=False):
        assert Path(image).is_absolute() and option.endswith(f" {image}")
    # The picture picker numbers the rows; the option itself must not number again.
    assert not question.options[0].startswith("1:")
    assert question.images[0].endswith("set-1-1.png")
    (record,) = json.loads(pack.exemplars_path.read_text(encoding="utf-8"))
    assert record["reference"] is None
    make_candidates(pack, load_spec(pack.spec_path), _settings())
    (call,) = fake_image_model
    assert call["references"] == []
    assert (
        "attached" not in call["prompt"]
        and "shared by 6 method figures" in call["prompt"]
    )
    # No picture: the default look comes, and the contract adds to it.
    assert "DEFAULT LOOK" in call["system"]


def test_the_recommended_reference_is_the_one_most_traits_cite(
    make_pack, tmp_path
) -> None:
    pack = make_pack(DEMO_SPEC)
    # The first figures are cited by the base traits and by these as well.
    contract = {"finish": [_trait("dashed frames", PANELS[:4]),
                           _trait("round corners", PANELS[:1] + PANELS[4:])]}  # fmt: skip
    result = ExemplarTools(
        pack, _library(tmp_path), own_paper="", directions=1
    ).induce_style([Induction(**_induction(contract=contract))])
    assert not result.is_error, result.data
    asker = Replies("")
    choose_references(pack, asker)
    question = asker.questions[0]
    counts = [int(o.split("cited by ")[1].split()[0]) for o in question.options[:6]]
    assert counts[0] > counts[-1]  # the figures differ in support
    # The recommendation is the best supported, the first of equals.
    assert question.recommended == counts.index(max(counts))


def test_a_stored_reference_is_not_asked_again_and_a_new_set_clears_it(
    make_pack, tmp_path
) -> None:
    pack = make_pack(DEMO_SPEC)
    tools = ExemplarTools(pack, _library(tmp_path), own_paper="", directions=1)
    tools.induce_style([Induction(**_induction())])
    choose_references(pack, Replies(1))
    asker = Replies()  # would raise if asked
    choose_references(pack, asker)
    assert asker.questions == []
    (record,) = json.loads(pack.exemplars_path.read_text(encoding="utf-8"))
    assert record["reference"] == "set-1-2.png"
    tools.induce_style([Induction(**_induction())])
    (record,) = json.loads(pack.exemplars_path.read_text(encoding="utf-8"))
    assert "reference" not in record


def test_a_pack_that_kept_representatives_sends_no_picture(
    make_pack, tmp_path, fake_image_model
) -> None:
    pack = make_pack(DEMO_SPEC)
    ExemplarTools(pack, _library(tmp_path), own_paper="", directions=1).induce_style(
        [Induction(**_induction())]
    )
    path = pack.exemplars_path
    (record,) = json.loads(path.read_text(encoding="utf-8"))
    record["representatives"] = ["set-1-1.png", "set-1-2.png"]
    record["contract"]["borrow"] = ["x", "y", "z"]
    path.write_text(json.dumps([record]), encoding="utf-8")
    make_candidates(pack, load_spec(pack.spec_path), _settings())
    (call,) = fake_image_model
    assert call["references"] == [] and "attached" not in call["prompt"]
