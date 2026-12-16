"""The poster style phase: directions, searches, sets, the look, and its references."""

from __future__ import annotations

import io
from pathlib import Path

from figo.ask import Answer, DefaultAsker
from figo.library.posters import Orientation, Poster, PosterLibrary
from figo.poster import templates
from figo.poster.pack import PosterPack
from figo.poster.style import contract, parts
from figo.poster.style.contract import Induction, PosterStyle
from figo.poster.style.references import NO_REFERENCE, choose_references
from figo.poster.style.toolkit import StyleTools


def _png(width: int, height: int) -> bytes:
    from PIL import Image

    buffer = io.BytesIO()
    Image.new("RGB", (width, height), "white").save(buffer, format="PNG")
    return buffer.getvalue()


def _library(tmp_path: Path, *, own: bool = True) -> PosterLibrary:
    library = PosterLibrary(tmp_path / "posters")

    def add(
        pid: str, orientation: Orientation, layout: str, paper: str | None = None
    ) -> None:
        size = (2000, 1000) if orientation == "landscape" else (1000, 2000)
        library.add(
            Poster(
                pid,
                paper or f"Paper {pid}",
                "We study the method.",
                orientation,
                *size,
                layout=layout,
                columns=3,
                topics=["generative_learning"],
                review="keep",
                analysis="**Page structure**: three columns under one title bar.",
            ),
            _png(size[0] // 4, size[1] // 4),
        )

    for name in ("lc1", "lc2", "lc3"):
        add(name, "landscape", "columns")
    for name in ("lh1", "lh2"):
        add(name, "landscape", "hero_band")
    for name in ("pc1", "pc2"):
        add(name, "portrait", "columns")
    for name in ("pr1", "pr2"):
        add(name, "portrait", "rows")
    if own:
        add("own", "landscape", "columns", paper="The Paper Being Drawn")
    library.save()
    return library


def _pack(tmp_path: Path) -> PosterPack:
    return PosterPack.create(tmp_path / "pack", source={"kind": "pdf"})


def _contract(ids: list[str], **change) -> PosterStyle:
    data = {
        "palette": [{"hex": "#1d3a87", "role": "title bar", "evidence": ids}],
        "chrome": {"value": "bordered", "evidence": ids},
        "titlebar": {"value": "band", "evidence": ids},
        "density": {"value": "balanced", "evidence": ids},
    }
    data.update(change)
    return PosterStyle.model_validate(data)


def _induction(direction: str, ids: list[str], **change) -> Induction:
    return Induction(direction=direction, ids=ids, contract=_contract(ids, **change))


def _toolkit(tmp_path: Path, *, orientation: Orientation = "landscape") -> StyleTools:
    return StyleTools(
        _pack(tmp_path),
        _library(tmp_path),
        own_paper="The Paper Being Drawn",
        orientation=orientation,
    )


def test_directions_need_two_posters_of_that_layout_and_orientation(tmp_path) -> None:
    library = _library(tmp_path)
    assert contract.directions(library, "landscape") == ("hero_band", "columns")
    # Portrait hero_band has none; rows has two.
    assert contract.directions(library, "portrait") == ("columns", "rows")


def test_find_posters_lists_a_sheet_and_drops_the_own_paper(tmp_path) -> None:
    toolkit = _toolkit(tmp_path)
    result = toolkit.find_posters("a method figure", layout="columns").data
    ids = [item["id"] for item in result["posters"]]
    assert "own" not in ids and {"lc1", "lc2", "lc3"} <= set(ids)
    assert result["posters"][0]["number"] == 1
    assert (
        toolkit.execute_tool("find_posters", {"query": "x", "layout": "rows"}).data[
            "error"
        ]["code"]
        == "no_such_direction"
    )
    unknown = toolkit.view_poster("own").data
    assert unknown["error"]["code"] == "unknown_poster"


def test_induce_style_holds_a_set_to_its_layout_and_shared_traits(tmp_path) -> None:
    toolkit = _toolkit(tmp_path)
    sets = [
        _induction("hero_band", ["lh1", "lh2"]),
        _induction("columns", ["lc1", "lc2"]),
    ]
    assert toolkit.execute_tool("induce_style", {"sets": []}).data["error"]["code"] == (
        "not_shared"
    )
    # A trait one of two posters shows is not shared.
    thin = _induction(
        "columns",
        ["lc1", "lc2", "lc3"],
        chrome={"value": "bordered", "evidence": ["lc1"]},
    )
    refused = toolkit.execute_tool("induce_style", {"sets": [thin]}).data
    assert "shown by 1 of 3" in refused["error"]["message"]
    # Mixed layouts when the direction has enough posters.
    mixed = _induction("hero_band", ["lh1", "lc1"])
    assert (
        "mixes layouts"
        in toolkit.execute_tool("induce_style", {"sets": [mixed]}).data["error"][
            "message"
        ]
    )
    # A value outside the parts' vocabulary.
    bad = Induction(
        direction="hero_band",
        ids=["lh1", "lh2"],
        contract=PosterStyle.model_validate(
            {
                "palette": [{"hex": "#1d3a87", "role": "title bar", "evidence": ["lh1", "lh2"]}],
                "chrome": {"value": "glowing", "evidence": ["lh1", "lh2"]},
                "titlebar": {"value": "band", "evidence": ["lh1", "lh2"]},
                "density": {"value": "balanced", "evidence": ["lh1", "lh2"]},
            }
        ),
    )  # fmt: skip
    assert (
        "not one of"
        in toolkit.execute_tool("induce_style", {"sets": [bad]}).data["error"][
            "message"
        ]
    )

    accepted = toolkit.execute_tool("induce_style", {"sets": sets}).data
    assert accepted["kept"] == {"hero_band": ["lh1", "lh2"], "columns": ["lc1", "lc2"]}
    records = contract.load_style(toolkit.pack)
    assert [record["direction"] for record in records] == ["columns", "hero_band"]
    assert (toolkit.pack.style_dir / "columns" / "1.jpg").is_file()
    # The second direction has its set; the verdict passes.
    assert contract.styles_missing(toolkit.pack, toolkit.offered) == []
    assert toolkit.verdict().passed


def test_choose_references_asks_once_per_direction_and_keeps_none(tmp_path) -> None:
    toolkit = _toolkit(tmp_path)
    toolkit.execute_tool(
        "induce_style",
        {
            "sets": [
                _induction("hero_band", ["lh1", "lh2"]),
                _induction("columns", ["lc1", "lc2"]),
            ]
        },
    )

    class Asker:
        def __init__(self) -> None:
            self.questions = []

        def ask(self, question, *, accepted):
            self.questions.append(question)
            picked = len(question.options) - 1 if len(self.questions) == 2 else 1
            return Answer(question.id, question.options[picked], option=picked)

    asker = Asker()
    choose_references(toolkit.pack, asker)
    assert [q.id for q in asker.questions] == [
        "q-reference-columns",
        "q-reference-hero-band",
    ]
    assert all(len(q.images) == 2 for q in asker.questions)
    # Each option names its picture's absolute path, as the figure task does.
    records = {r["direction"]: r for r in contract.load_style(toolkit.pack)}
    for question in asker.questions:
        direction = question.id.removeprefix("q-reference-").replace("-", "_")
        for name, option in zip(
            records[direction]["images"], question.options, strict=False
        ):
            assert str((toolkit.pack.style_dir / name).resolve()) in option
    assert asker.questions[0].options[-1] == NO_REFERENCE
    records = contract.load_style(toolkit.pack)
    picked = {record["direction"]: record["reference"] for record in records}
    assert picked == {"columns": "columns/2.jpg", "hero_band": None}
    # Asked once: a second call asks nothing.
    asker.questions.clear()
    choose_references(toolkit.pack, asker)
    assert asker.questions == []
    # With no asker, the recommended poster is taken.
    toolkit.execute_tool(
        "induce_style", {"sets": [_induction("columns", ["lc1", "lc2"])]}
    )
    choose_references(toolkit.pack, DefaultAsker())
    assert contract.load_style(toolkit.pack)[0]["reference"] is not None


def test_the_pack_is_styled_once_the_look_and_references_are_set(tmp_path) -> None:
    toolkit = _toolkit(tmp_path)
    toolkit.pack.update(spec={"by": "test"})
    assert toolkit.pack.status == "spec_ready"
    toolkit.execute_tool(
        "induce_style",
        {
            "sets": [
                _induction("hero_band", ["lh1", "lh2"]),
                _induction("columns", ["lc1", "lc2"]),
            ]
        },
    )
    assert toolkit.pack.status == "spec_ready"  # no reference picked yet
    choose_references(toolkit.pack, DefaultAsker())
    assert toolkit.pack.status == "styled"


def test_the_contract_maps_to_the_template_parts(tmp_path) -> None:
    records = [
        {"direction": "hero_band", "orientation": "landscape",
         "ids": ["h1", "h2"], "images": ["hero_band/1.jpg"],
         "contract": _contract(["h1", "h2"]).model_dump()},
        {"direction": "rows", "orientation": "portrait",
         "ids": ["r1", "r2"], "images": ["rows/1.jpg"],
         "contract": _contract(["r1", "r2"],
                               chrome={"value": "rule", "evidence": ["r1", "r2"]}).model_dump()},
    ]  # fmt: skip
    prefer = parts.preferences(records)
    assert "landscape-full" in prefer and "portrait-half" in prefer
    # The palette's accent picks the nearest theme.
    full = prefer["landscape-full"]["options"][0]
    assert full["themes"] == ["blue"]
    assert full["styles"] == ["framed", "legend-frame"]
    assert full["titlebars"] == ["v1", "v2", "v3", "v4", "v5"]
    # Portrait excludes the rule styles: nothing matches, and the preview says so.
    assert prefer["portrait-half"]["options"][0]["styles"] == []


def test_every_direction_reaches_a_candidate() -> None:
    """Two looks on one layout are both offered, not silently dropped."""
    records = [
        {"direction": "hero_band", "ids": ["h1", "h2"], "images": [],
         "contract": _contract(["h1", "h2"], chrome={"value": "elevated",
                                                     "evidence": ["h1", "h2"]}).model_dump()},
        {"direction": "columns", "ids": ["c1", "c2"], "images": [],
         "contract": _contract(["c1", "c2"], chrome={"value": "filled",
                                                     "evidence": ["c1", "c2"]}).model_dump()},
        {"direction": "rows", "ids": ["r1", "r2"], "images": [],
         "contract": _contract(["r1", "r2"], chrome={"value": "tag",
                                                     "evidence": ["r1", "r2"]}).model_dump()},
    ]  # fmt: skip
    prefer = parts.preferences(records)
    assert [o["direction"] for o in prefer["portrait-half"]["options"]] == [
        "columns",
        "rows",
    ]
    assert [o["direction"] for o in prefer["landscape-full"]["options"]] == [
        "hero_band"
    ]
    options = templates.candidates(
        "portrait", set(templates.cards("portrait-half")), wide_method=True,
        logos=True, seed=1, count=4, prefer=prefer,
    )  # fmt: skip
    half = [o for o in options if o.layout == "portrait-half"]
    # The half layout alternates columns and rows looks.
    assert {o.direction for o in half} == {"columns", "rows"}


def test_candidates_follow_the_look_and_say_when_a_part_falls_back() -> None:
    sections = set(templates.cards("portrait-half"))
    rows = {
        "direction": "rows",
        "styles": [],
        "themes": ["rust"],
        "titlebars": ["pv6"],
    }
    prefer = {
        "portrait-full": {"options": [rows]},
        "portrait-half": {"options": [rows]},
    }
    options = templates.candidates(
        "portrait", sections, wide_method=True, logos=False, seed=1,
        count=3, prefer=prefer,
    )  # fmt: skip
    assert all(option.direction == "rows" for option in options)
    assert all(
        option.theme == "rust" and option.titlebar == "pv6" for option in options
    )
    # No style matched: every style is allowed, and the label says the look fell back.
    assert all(option.note == "no library match" for option in options)
    assert {option.style for option in options} <= set(templates.styles("portrait"))
    assert "no library match" in options[0].label()


def test_look_reads_the_chosen_direction(tmp_path) -> None:
    records = [
        {"direction": "hero_band", "ids": ["h1", "h2"],
         "contract": _contract(["h1", "h2"]).model_dump()},
    ]  # fmt: skip
    text = parts.look(records, "hero_band")
    assert "thin rule around each card" in text and "#1d3a87" in text
    assert parts.look(records, None) == ""


def test_a_kept_style_is_small_and_the_unchosen_directions_go_after_delivery(
    tmp_path,
) -> None:
    toolkit = _toolkit(tmp_path)
    toolkit.execute_tool(
        "induce_style",
        {
            "sets": [
                _induction("hero_band", ["lh1", "lh2"]),
                _induction("columns", ["lc1", "lc2"]),
            ]
        },
    )
    from PIL import Image

    for path in toolkit.pack.style_dir.glob("*/*.jpg"):
        with Image.open(path) as picture:
            assert max(picture.size) <= contract.STYLE_SIDE
    # No template chosen yet: nothing is pruned.
    contract.prune_style(toolkit.pack)
    assert len(contract.load_style(toolkit.pack)) == 2
    # The template chose columns: the other direction's look is gone.
    toolkit.pack.update(template={"direction": "columns"})
    contract.prune_style(toolkit.pack)
    assert [r["direction"] for r in contract.load_style(toolkit.pack)] == ["columns"]
    assert not (toolkit.pack.style_dir / "hero_band").exists()
    assert (toolkit.pack.style_dir / "columns" / "1.jpg").is_file()
