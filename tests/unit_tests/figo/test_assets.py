"""M5: vector icons, generated pictures, and their provenance."""

from __future__ import annotations

import io
from pathlib import Path

import httpx
import pytest

from figo.assets.background import clear_background, trim
from figo.assets.generated import AssetError, generate_asset
from figo.assets.icons import ICON_SETS, IconLibrary, icon_element
from figo.assets.provenance import Provenance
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


def test_the_background_clears_from_the_border_and_keeps_white_inside() -> None:
    from PIL import Image

    image = Image.open(io.BytesIO(trim(clear_background(_shape_png()))))
    assert image.mode == "RGBA" and image.size[0] < 200
    assert image.getpixel((0, 0))[3] == 0  # the background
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
    assert cleared.getpixel((5, 5))[3] == 0  # the panel's fill
    assert cleared.getpixel((100, 75))[3] == 255  # the box, pale as it is
    assert cleared.getpixel((50, 75))[3] == 255  # its outline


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


def test_icons_come_from_the_local_folder_then_the_cdn_and_are_cleaned(
    tmp_path: Path,
) -> None:
    local, cache = tmp_path / "icons", tmp_path / "cache"
    (local / "mine").mkdir(parents=True)
    (local / "mine" / "data-store.svg").write_text(ICON, encoding="utf-8")
    lucide = ICON_SETS["lucide"]
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(str(request.url))
        if str(request.url) == lucide.listing:
            return httpx.Response(
                200, json={"files": [{"name": "/icons/database.svg"}]}
            )
        if str(request.url) == lucide.url("database"):
            return httpx.Response(200, text=ICON)
        return httpx.Response(404)

    library = IconLibrary(local, cache, transport=httpx.MockTransport(handler))
    assert library.search("data") == ["mine/data-store", "lucide/database"]
    svg, source = library.svg("lucide/database")
    assert (
        source == lucide.url("database")
        and (cache / "lucide" / "database.svg").is_file()
    )
    library.svg("lucide/database")  # cached: no second request
    assert requests.count(lucide.url("database")) == 1
    for bad in ("database", "lucide/../x", "lucide/missing"):
        with pytest.raises(ValueError):
            library.svg(bad)
    offline = IconLibrary(local, tmp_path / "empty", online=False)
    assert offline.search("data") == ["mine/data-store"]
    element = icon_element(
        svg, element_id="icon-db", source="icon:lucide/database",
        box=(10, 20, 30, 30), color="#ff0000",
    )  # fmt: skip
    assert 'stroke="#ff0000"' in element and 'width="30"' in element
    for unsafe in ("script", "onload", "evil", "image"):
        assert unsafe not in element


def test_the_tools_place_icons_and_pictures_and_record_their_source(
    figure_toolkit, tmp_path: Path, monkeypatch
) -> None:
    from figo.figure import asset_tools

    monkeypatch.setattr(asset_tools, "generate_image", _drawn(_shape_png()))
    local = tmp_path / "icons" / "mine"
    local.mkdir(parents=True)
    (local / "gear.svg").write_text(ICON, encoding="utf-8")
    library = IconLibrary(tmp_path / "icons", tmp_path / "cache", online=False)
    toolkit = figure_toolkit(GOOD, spec=True, icons=library, asset_model=MODEL)
    pack = toolkit.pack
    assert toolkit.execute_tool("find_icons", {"query": "gear"}).data["icons"] == [
        "mine/gear"
    ]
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

    from figo.figure.pipeline import ensure_source
    from figo.figure.spec import FigureSpec
    from tests.unit_tests.helpers import DEMO_DIR, prepare_blueprint

    spec = json.loads((DEMO_DIR / "spec.json").read_text(encoding="utf-8"))
    pack = make_pack(spec)
    prepare_blueprint(pack)
    ensure_source(pack, FigureSpec.model_validate(spec))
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
