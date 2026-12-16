"""Scripts that copy one real run's results into the showcase site."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import ModuleType

import pytest
from PIL import Image

SITE = Path(__file__).resolve().parents[2] / "examples" / "scripts" / "site"

SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50">
<defs><style>@font-face{font-family:'PH Termes';src:url('assets/fonts/texgyretermes-regular.ttf') format('truetype')}</style></defs>
<g id="node-a" ph-role="node"><rect x="1" y="1" width="20" height="10"/><text>A</text></g>
<g id="node-b" ph-role="node"><rect x="50" y="1" width="20" height="10"/><text>B</text></g>
</svg>"""


def _load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, SITE / f"{name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _pack(root: Path, *, passed: bool = True) -> Path:
    """A reconstruction pack: figure.svg, its fonts, the original, the gate's scene."""
    (root / "assets" / "fonts").mkdir(parents=True)
    (root / "assets" / "fonts" / "texgyretermes-regular.ttf").write_bytes(b"ttf")
    (root / "blueprint").mkdir()
    Image.new("RGB", (400, 200), "white").save(root / "blueprint" / "blueprint.png")
    (root / "figure.svg").write_text(SVG, encoding="utf-8")
    counts = {"error": 0 if passed else 2, "warning": 0, "info": 0}
    result = {
        "status": "passed" if passed else "needs_decision",
        "revision": 21,
        "verdict": {
            "passed": passed,
            "counts": counts,
            "classes": {"coverage": {"passed": passed, "errors": counts["error"]}},
        },
        "exports": ["exports/figure.pdf", "exports/figure.drawio"],
    }
    (root / "pack.json").write_text(json.dumps({"result": result}), encoding="utf-8")
    scene = {
        "canvas": [100.0, 50.0],
        "objects": [
            {"id": "node-a", "role": "node", "texts": ["A"], "bbox": [1, 1, 20, 10]},
            {"id": "node-b", "role": "node", "texts": ["B"], "bbox": [50, 1, 20, 10]},
        ],
    }
    revision = root / ".figo" / "revisions" / "r021"
    revision.mkdir(parents=True)
    (revision / "scene.json").write_text(json.dumps(scene), encoding="utf-8")
    return root


def test_a_passed_reconstruction_is_copied_with_its_parts_and_verdict(
    tmp_path: Path,
) -> None:
    out = tmp_path / "site"
    data = _load("extract_rebuild").extract_rebuild(_pack(tmp_path / "pack"), out)

    assert [p["id"] for p in data["parts"]] == ["node-a", "node-b"]
    assert data["parts"][0] == {
        "id": "node-a",
        "role": "node",
        "texts": ["A"],
        "bbox": [1, 1, 20, 10],
    }
    assert data["verdict"] == {
        "passed": True,
        "revision": 21,
        "errors": 0,
        "warnings": 0,
        "classes": ["coverage"],
    }
    assert data["canvas"] == [100.0, 50.0]
    written = json.loads((out / "data" / "rebuild.json").read_text(encoding="utf-8"))
    assert written == data


def test_the_svg_points_its_fonts_at_the_site_and_the_files_are_copied(
    tmp_path: Path,
) -> None:
    out = tmp_path / "site"
    _load("extract_rebuild").extract_rebuild(_pack(tmp_path / "pack"), out)

    svg = (out / "img" / "rebuild" / "figure.svg").read_text(encoding="utf-8")
    assert "url('fonts/texgyretermes-regular.ttf')" in svg
    assert "assets/fonts" not in svg
    assert (out / "fonts" / "texgyretermes-regular.ttf").read_bytes() == b"ttf"
    with Image.open(out / "img" / "rebuild" / "original.jpg") as original:
        assert original.format == "JPEG" and original.width == 400


def test_a_reconstruction_that_did_not_pass_the_gate_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="did not pass"):
        _load("extract_rebuild").extract_rebuild(
            _pack(tmp_path / "pack", passed=False), tmp_path / "site"
        )


def test_a_part_text_split_round_its_subscripts_is_joined(tmp_path: Path) -> None:
    pack = _pack(tmp_path / "pack")
    scene_path = pack / ".figo" / "revisions" / "r021" / "scene.json"
    scene = json.loads(scene_path.read_text(encoding="utf-8"))
    scene["objects"][0]["texts"] = ["d / 2,t / 1", "τ(x, d / 1 / , d / 2 / )"]
    scene_path.write_text(json.dumps(scene), encoding="utf-8")

    data = _load("extract_rebuild").extract_rebuild(pack, tmp_path / "site")

    assert data["parts"][0]["texts"] == ["d2,t1", "τ(x, d1, d2)"]
