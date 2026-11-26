"""`figo status`: a pack's progress and delivery without running anything."""

from __future__ import annotations

import json

from figo.cli.main import main
from figo.figure.pack import FigureOptions
from figo.figure.pipeline import create_pack
from tests.unit_tests.helpers import TOY_PAPER


def test_status_reports_a_new_pack(isolated_home, make_pack, capsys) -> None:
    pack = make_pack()
    assert main(["--json", "status", str(pack.root)]) == 0
    shown = json.loads(capsys.readouterr().out)
    info = shown["data"]
    assert info["pack"] == str(pack.root)
    assert info["status"] == "new"
    assert info["next"] == "the spec session"
    assert info["sessions"] == []
    assert info["gate"] is None
    assert info["log"].endswith(".figo/figo.log")
    assert info["archived"] is False


def test_status_handles_a_non_ascii_pack_path(isolated_home, tmp_path, capsys) -> None:
    root = tmp_path / "科研项目" / "论文图"
    pack = create_pack(TOY_PAPER, options=FigureOptions(), root=root)
    assert main(["--json", "status", str(pack.root)]) == 0
    info = json.loads(capsys.readouterr().out)["data"]
    assert info["pack"] == str(pack.root)


def test_status_reports_a_delivery(isolated_home, make_pack, capsys) -> None:
    pack = make_pack()
    pack.update(
        result={
            "status": "passed",
            "verdict": {
                "passed": True,
                "findings": [
                    {"message": "first"},
                    {"message": "second"},
                    {"message": "third"},
                    {"message": "fourth"},
                ],
            },
            "exports": ["exports/figure.png"],
        }
    )
    assert main(["--json", "status", str(pack.root)]) == 0
    info = json.loads(capsys.readouterr().out)["data"]
    assert info["status"] == "passed"
    assert info["gate"] is True
    assert info["findings"] == ["first", "second", "third"]
    assert info["exports"] == [str(pack.root / "exports/figure.png")]
    assert info["next"] == "nothing: the figure was delivered"
