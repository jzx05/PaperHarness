"""Vector icons, generated pictures, and their provenance."""

from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

import httpx
import pytest

from figo.assets.background import clear_background, trim
from figo.assets.generated import AssetError, generate_asset
from figo.assets.icon_build import build
from figo.assets.icon_curate import curate
from figo.assets.icon_sources import Entry, IconifySet, read_all
from figo.assets.icons import IconLibrary, icon_element
from figo.assets.provenance import Provenance
from figo.assets.svg_clean import clean_icon, serialize
from figo.imagegen import ImageModel, ImageResult
from tests.unit_tests.helpers import GOOD

MODEL = ImageModel(api="openai", model="m", base_url="https://x/v1", api_key="k")
ICON = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" '
    'fill="none" stroke="currentColor" stroke-width="2" onload="alert(1)">'
    '<path d="M4 4h16v16H4z"/><script>alert(1)</script>'
    '<image href="https://evil/x.png"/></svg>'
)


def _shape_png(text: bool = False) -> bytes:
    """A blue disc on white, with a white dot inside; with ``text``, a word too."""
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGB", (400, 300), "white")
    draw = ImageDraw.Draw(image)
    draw.ellipse((120, 50, 280, 210), fill=(30, 90, 200))
    draw.ellipse((190, 120, 210, 140), fill="white")
    if text:
        draw.text((90, 230), "Encoder", fill="black", font=ImageFont.load_default(40))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _drawn(png: bytes):
    def generate(prompt: str, **kwargs) -> ImageResult:
        assert kwargs["transparent"] is True and "no text" in kwargs["system"].lower()
        return ImageResult(png, {"model": "m", "prompt": prompt})

    return generate


def _alpha(image: Any, xy: tuple[int, int]) -> int:
    """The alpha of one RGBA pixel."""
    pixel = image.getpixel(xy)
    assert isinstance(pixel, tuple) and len(pixel) == 4, pixel
    return pixel[3]


def test_the_background_clears_from_the_border_and_keeps_white_inside() -> None:
    from PIL import Image

    image = Image.open(io.BytesIO(trim(clear_background(_shape_png()))))
    assert image.mode == "RGBA" and image.size[0] < 200
    assert _alpha(image, (0, 0)) == 0  # the background
    middle = image.getpixel((image.width // 2, image.height // 2))
    assert middle == (255, 255, 255, 255)  # the white dot inside the disc


def test_a_coloured_panel_backdrop_is_cleared_and_the_object_kept() -> None:
    from PIL import Image, ImageDraw

    # A blueprint crop: a box drawn on a lilac panel, whose own fill is pale.
    image = Image.new("RGB", (200, 150), (225, 210, 235))
    ImageDraw.Draw(image).rectangle((50, 40, 150, 110), fill=(232, 240, 251),
                                    outline=(40, 60, 90), width=3)  # fmt: skip
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    cleared = Image.open(io.BytesIO(clear_background(buffer.getvalue())))
    assert _alpha(cleared, (5, 5)) == 0  # the panel's fill
    assert _alpha(cleared, (100, 75)) == 255  # the box, pale as it is
    assert _alpha(cleared, (50, 75)) == 255  # its outline


def test_a_generated_picture_is_transparent_and_refused_with_text() -> None:
    asset = generate_asset(
        "a disc", model=MODEL, aspect_ratio=5.0, generate=_drawn(_shape_png())
    )
    assert asset.provenance["prompt"] == "a disc"
    with pytest.raises(AssetError, match="holds text"):
        generate_asset(
            "a disc",
            model=MODEL,
            aspect_ratio=1.0,
            generate=_drawn(_shape_png(text=True)),
        )

    def failing(prompt: str, **kwargs) -> ImageResult:
        return ImageResult(None, {"error": "HTTP 502"})

    with pytest.raises(AssetError, match="HTTP 502"):
        generate_asset("x", model=MODEL, aspect_ratio=1.0, generate=failing)


def test_an_icon_is_cleaned_and_placed_in_its_own_scope() -> None:
    styled = (
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        'viewBox="0 0 10 10"><defs><style>.cls-1{fill:#ff0000}.a, .b{stroke:blue}'
        '</style><linearGradient id="g"><stop offset="0" stop-color="#000"/>'
        '</linearGradient></defs><rect class="cls-1 a" width="10" height="10"/>'
        '<circle r="2" style="fill:url(#g);stroke:none" fill="green"/>'
        '<use xlink:href="#g"/><use href="https://evil/x.svg#y"/>'
        '<path d="M0 0" fill="url(https://evil/x#y)"/><text>hi</text></svg>'
    )
    clean = serialize(clean_icon(styled))
    assert 'fill="#ff0000"' in clean and 'stroke="blue"' in clean
    # Inline style wins over the attribute, as CSS ranks them.
    assert 'fill="url(#g)"' in clean and 'fill="green"' not in clean
    assert 'href="#g"' in clean
    for gone in ("evil", "<text", "style", "class="):
        assert gone not in clean
    placed = icon_element(
        ICON, element_id="icon-db", source="icon:x/db", box=(10, 20, 30, 30),
        color="#ff0000",
    )  # fmt: skip
    assert 'stroke="#ff0000"' in placed and 'width="30"' in placed
    for unsafe in ("script", "onload", "evil", "image"):
        assert unsafe not in placed
    scoped = icon_element(
        styled, element_id="icon-s", source="x", box=(0, 0, 9, 9), color="#000"
    )
    assert 'id="icon-s-g"' in scoped and "url(#icon-s-g)" in scoped
    assert 'href="#icon-s-g"' in scoped
    with pytest.raises(ValueError, match="draws nothing"):
        clean_icon(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><text>x</text></svg>'
        )


def _entry(
    name: str,
    body: str,
    *,
    icon_set: str = "demo",
    aliases: tuple[str, ...] = (),
    category: str = "",
    license: str = "",
    author: str = "",
) -> Entry:
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">{body}</svg>'
    return Entry(icon_set, name, svg, aliases, category, license, author)


def test_the_build_keeps_what_renders_alike_and_search_finds_it(
    tmp_path: Path, renderer
) -> None:
    gradient = (
        '<defs><linearGradient id="g"><stop offset="0" stop-color="#e11d48"/>'
        '<stop offset="1" stop-color="#2563eb"/></linearGradient></defs>'
        '<rect width="24" height="24" fill="url(#g)"/>'
    )
    entries = [
        _entry(
            "database",
            '<path fill="currentColor" d="M2 2h20v20H2z"/>',
            aliases=("db-store",),
            category="Storage",
            license="MIT",
        ),
        _entry("gradient-logo", gradient, icon_set="logos"),
        # Painted by an element selector the cleaning cannot carry: it would
        # change color, so the build leaves it out.
        _entry(
            "styled-cell",
            '<style>rect{fill:#16a34a}</style><rect width="24" height="24"/>',
        ),
        _entry("broken", "<path"),
    ]
    catalog = IconLibrary(tmp_path / "cache")
    manifest = build(catalog.root, renderer, entries)
    assert manifest["kept"] == {"demo": 1, "logos": 1}
    assert set(manifest["left_out"]) == {
        "demo: cleaning changed its look",
        "demo: the icon is not SVG",
    }
    # Curated into the icons folder, beside the user's own, which rank first;
    # then name, alias (a concept's words), and category (its concept) match.
    icons = tmp_path / "icons"
    (icons / "mine").mkdir(parents=True)
    (icons / "mine" / "data-store.svg").write_text(ICON, encoding="utf-8")
    listing = [{"concept": "storage", "words": ["knowledge base"],
                "icons": ["demo/database", "logos/gradient-logo"]}]  # fmt: skip
    (icons / "concepts.json").write_text(json.dumps(listing), encoding="utf-8")
    assert curate(catalog.root, icons) == {"concepts": 1, "icons": 2}
    library = IconLibrary(icons)
    assert [i.ref for i in library.search("data")] == [
        "mine/data-store",
        "demo/database",
    ]
    assert [i.ref for i in library.search("store")] == [
        "mine/data-store",
        "demo/database",
    ]
    # Both are curated under the concept "storage".
    assert [i.ref for i in library.search("storage")] == [
        "demo/database",
        "logos/gradient-logo",
    ]
    assert [i.ref for i in library.search("databases")] == ["demo/database"]
    assert len(library.search("knowledge")) == 2  # the concept's words
    text, icon = library.svg("logos/gradient-logo")
    assert "linearGradient" in text and icon.recolor is False
    assert library.svg("demo/database")[1].license == "MIT"
    for bad in ("database", "demo/../x", "demo/missing"):
        with pytest.raises(ValueError, match=r"an icon is|no icon"):
            library.svg(bad)
    sheet = library.sheet(library.search("data"), renderer)
    assert sheet is not None and sheet.startswith(b"\x89PNG")
    # Curating again drops what the list no longer names, never the user's own.
    listing[0]["icons"] = ["demo/database"]
    (icons / "concepts.json").write_text(json.dumps(listing), encoding="utf-8")
    curate(catalog.root, icons)
    assert not (icons / "logos" / "gradient-logo.svg").exists()
    assert (icons / "mine" / "data-store.svg").is_file()
    for bad, why in ((["demo/nothing"], "not in the icon catalog"),
                     (["demo/database", "demo/database"], "more than one concept")):  # fmt: skip
        listing[0]["icons"] = bad
        (icons / "concepts.json").write_text(json.dumps(listing), encoding="utf-8")
        with pytest.raises(ValueError, match=why):
            curate(catalog.root, icons)


def test_an_iconify_set_gives_names_aliases_categories_and_its_license() -> None:
    icons = {
        "prefix": "x", "width": 24, "height": 24,
        "icons": {"robot": {"body": '<path d="M1 1"/>'},
                  "wide": {"body": '<path d="M1 1"/>', "width": 32}},
        "aliases": {"bot": {"parent": "robot"}, "robot-flip": {"parent": "robot", "hFlip": True}},
    }  # fmt: skip
    files = {
        "icons.json": icons,
        "info.json": {"license": {"spdx": "MIT"}, "author": {"name": "Someone"}},
        "metadata.json": {"categories": {"Machines": ["robot"]}},
    }

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=files[request.url.path.rsplit("/", 1)[1]])

    source = IconifySet("x", "1.0.0")
    entries = {e.name: e for e in read_all((source,), httpx.MockTransport(handler))}
    robot = entries["robot"]
    assert robot.aliases == ("bot",) and robot.category == "Machines"
    assert (robot.license, robot.author) == ("MIT", "Someone")
    assert (
        'viewBox="0 0 24 24"' in robot.svg
        and 'viewBox="0 0 32 24"' in entries["wide"].svg
    )


def test_the_tools_place_icons_and_pictures_and_record_their_source(
    figure_toolkit, tmp_path: Path, monkeypatch
) -> None:
    from figo.vector import asset_tools

    monkeypatch.setattr(asset_tools, "generate_image", _drawn(_shape_png()))
    local = tmp_path / "icons" / "mine"
    local.mkdir(parents=True)
    (local / "gear.svg").write_text(ICON, encoding="utf-8")
    library = IconLibrary(tmp_path / "icons")
    toolkit = figure_toolkit(GOOD, spec=True, icons=library, asset_model=MODEL)
    pack = toolkit.pack
    found = toolkit.execute_tool("find_icons", {"query": "gear"})
    assert [i["icon"] for i in found.data["icons"]] == ["mine/gear"]
    assert len(found.images) == 1  # the numbered sheet the agent picks from
    assert (
        "no index" in toolkit.execute_tool("find_icons", {"query": "cog"}).data["note"]
    )
    icon = {
        "id": "icon-gear",
        "icon": "mine/gear",
        "into": "node-a",
        "x": 20,
        "y": 20,
        "size": 24,
    }
    assert not toolkit.execute_tool("place_icon", icon).is_error
    toolkit.execute_tool("place_icon", {**icon, "x": 40})  # replaces, not adds
    source = pack.read_source()
    assert (
        source.count('id="icon-gear"') == 1 and 'ph-source="icon:mine/gear"' in source
    )
    assert toolkit.execute_tool("place_icon", {**icon, "id": "gear"}).is_error
    picture = {"id": "asset-disc", "prompt": "a disc", "into": "node-b",
               "x": 300, "y": 30, "width": 60, "height": 40}  # fmt: skip
    placed = toolkit.execute_tool("generate_asset", picture)
    assert not placed.is_error, placed.data
    assert (pack.generated_dir / "asset-disc.png").is_file()
    records = Provenance(pack.provenance_path).records()
    assert records["icon-gear"]["kind"] == "icon"
    assert records["icon-gear"]["license"] == "yours"
    assert records["asset-disc"]["file"] == "assets/generated/asset-disc.png"
    verdict = toolkit.verdict()
    assert not [f for f in verdict.findings if f["check"] == "assets"], verdict.findings


def test_a_picture_of_unknown_source_fails_the_gate(figure_toolkit) -> None:
    unknown = GOOD.replace(
        "</svg>",
        '<image id="stray" href="data:image/png;base64,AAAA" x="0" y="0" width="5" height="5"/></svg>',
    )
    verdict = figure_toolkit(unknown, spec=True).verdict()
    stray = [f for f in verdict.findings if f["check"] == "assets"]
    assert stray and "source is unknown" in stray[0]["message"]
    assert verdict.classes["assets"]["passed"] is False


def test_a_blueprint_region_is_placed_as_a_known_picture(
    make_pack, figure_toolkit
) -> None:
    import json

    from figo.figure.spec import FigureSpec
    from figo.vector.pipeline import CANVAS_WIDTH, start_source
    from tests.unit_tests.helpers import DEMO_DIR, prepare_blueprint

    spec = json.loads((DEMO_DIR / "spec.json").read_text(encoding="utf-8"))
    pack = make_pack(spec)
    prepare_blueprint(pack)
    start_source(pack, FigureSpec.model_validate(spec).canvas(CANVAS_WIDTH))
    pack.layout_path.write_text(
        (DEMO_DIR / "layout.json").read_text(encoding="utf-8"), encoding="utf-8"
    )
    toolkit = figure_toolkit(pack=pack, spec=spec)
    assert not toolkit.execute_tool("submit_layout", {}).is_error
    crop = {"id": "illus-plot", "region": [100, 100, 200, 120], "into": "node-encoder",
            "x": 20, "y": 20, "width": 100, "height": 60}  # fmt: skip
    placed = toolkit.execute_tool("place_crop", crop)
    assert not placed.is_error, placed.data
    assert (pack.root / "assets/blueprint/illus-plot.png").is_file()
    # With clear_background, the backdrop around the object is transparent.
    from PIL import Image

    cleared = toolkit.execute_tool(
        "place_crop", {**crop, "id": "illus-icon", "clear_background": True}
    )
    assert not cleared.is_error, cleared.data
    icon = Image.open(pack.root / "assets/blueprint/illus-icon.png")
    assert icon.mode == "RGBA" and icon.getchannel("A").getextrema()[0] == 0
    assert (
        'ph-source="blueprint/blueprint.png#xywh=100,100,200,120"' in pack.read_source()
    )
    assert toolkit.execute_tool("place_crop", {**crop, "id": "plot"}).is_error
    verdict = toolkit.verdict()
    assert not [f for f in verdict.findings if f["check"] == "assets"], verdict.findings


def test_the_committed_icons_match_their_list_and_clean() -> None:
    """``icons/`` in the checkout: every listed icon is there, indexed, and safe."""
    from figo.utils.config import CHECKOUT

    root = CHECKOUT / "icons"
    listed = {
        ref
        for c in json.loads((root / "concepts.json").read_text(encoding="utf-8"))
        for ref in c["icons"]
    }
    indexed = {
        row["ref"]
        for row in json.loads((root / "index.json").read_text(encoding="utf-8"))
    }
    assert listed == indexed
    for ref in sorted(listed):
        clean_icon((root / f"{ref}.svg").read_text(encoding="utf-8"))
    # The draw session's skill lists the same concepts (`figo icons curate` writes it).
    from figo.assets.icon_curate import concept_list
    from figo.skills import SHARED_DIR as SKILLS_DIR

    concepts = json.loads((root / "concepts.json").read_text(encoding="utf-8"))
    written = SKILLS_DIR / "place-icons" / "references" / "concepts.md"
    assert written.read_text(encoding="utf-8") == concept_list(concepts)
