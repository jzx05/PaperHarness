"""Reconstruction studies: the sample, each run's command, the report, the judge."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx
import pytest

from figo.evaluation import batch, fidelity, items, reconstruct
from figo.evaluation import report as reporting
from figo.evaluation.judge import Judge
from tests.unit_tests.figo.evaluation.test_batch import FAKE_PI
from tests.unit_tests.helpers import make_png


@pytest.fixture
def benches(isolated_home: Path) -> Path:
    """Both benches' test splits: PaperBanana 8 items over 4 topics, FigureBench 6."""
    topics = [
        "agent_reasoning",
        "generative_learning",
        "science_applications",
        "vision_perception",
    ]
    paperbanana = [
        {
            "id": f"test_{n}",
            "category": topics[n % 4],
            "path_to_gt_image": f"gt/test_{n}.jpg",
        }
        for n in range(8)
    ]
    figurebench = [{"id": f"24{n:02d}.00001", "path_to_gt_image": f"gt/24{n:02d}.00001.png"}
                   for n in range(6)]  # fmt: skip
    for name, meta in (("paperbanana", paperbanana), ("figurebench", figurebench)):
        root = isolated_home / "devset" / name
        (root / "gt").mkdir(parents=True)
        (root / "test_meta.json").write_text(json.dumps(meta), encoding="utf-8")
        for m in meta:
            (root / m["path_to_gt_image"]).write_bytes(make_png(4, 4, (200, 0, 0)))
    return isolated_home


def test_the_sample_spreads_paperbanana_over_its_topics(benches: Path) -> None:
    picked = items.sample(4, seed=1)
    assert len(picked) == 8 and picked == items.sample(4, seed=1)
    paper = [i for i in picked if i.startswith("paperbanana/")]
    topics = {int(i.split("_")[1]) % 4 for i in paper}
    assert len(paper) == 4 and topics == {0, 1, 2, 3}
    assert all(i.startswith("figurebench/") for i in picked[4:])
    assert items.image_of("figurebench/2401.00001").name == "2401.00001.png"
    # PaperBanana's metadata names a file the checkout keeps as gt/<id>.<ext>.
    meta = benches / "devset" / "paperbanana" / "test_meta.json"
    entries = json.loads(meta.read_text(encoding="utf-8"))
    entries[0]["path_to_gt_image"] = "images/Some Paper_diagram.jpg"
    meta.write_text(json.dumps(entries), encoding="utf-8")
    assert items.image_of("paperbanana/test_0").name == "test_0.jpg"
    with pytest.raises(ValueError, match="not in paperbanana"):
        items.image_of("paperbanana/test_99")
    with pytest.raises(ValueError, match="all reconstructions"):
        reconstruct.is_reconstruction(["test_1", "paperbanana/test_1"])


def test_a_reconstruction_run_is_one_edit_command(
    benches: Path, tmp_path, monkeypatch
) -> None:
    log, script = tmp_path / "pi.json", tmp_path / "fake_pi.py"
    script.write_text(f"LOG = {str(log)!r}\n" + FAKE_PI, encoding="utf-8")
    monkeypatch.setattr(batch, "PI", [sys.executable, str(script)])
    (item,) = batch.reconstruction_items(["paperbanana/test_3"])
    study = batch.Study("rec")
    pack = study.pack(item.id)
    assert pack.name == "rec-paperbanana-test_3"
    batch.run_in_pi(item, pack, "prov/model", "high")
    message = json.loads(log.read_text(encoding="utf-8"))["prompt"]["message"]
    assert message == f'/figo-edit "{item.image}" --pack "{pack}" --svg-only'
    # An edit pack that exists already goes on.
    pack.mkdir(parents=True)
    (pack / "edit.json").write_text("{}", encoding="utf-8")
    batch.run_in_pi(item, pack, "prov/model", "high")
    message = json.loads(log.read_text(encoding="utf-8"))["prompt"]["message"]
    assert message == f'/figo-edit "{pack}" --svg-only'


def test_the_report_reads_the_reconstruction(benches: Path) -> None:
    study = batch.Study("rec")
    pack = study.pack("figurebench/2400.00001")
    svg = pack / "svg" / "v0"
    (svg / "exports").mkdir(parents=True)
    (pack / "edit.json").write_text("{}", encoding="utf-8")
    (svg / "pack.json").write_text(json.dumps({
        "result": {"status": "passed", "verdict": {"classes": {}}},
        "sessions": [{"phase": "reconstruct", "elapsed_s": 600, "cost_usd": 1.5, "gate_refusals": 1}],
        "fidelity": {"text_recall": 0.95, "position": 0.9, "crops": 2, "crop_share": 0.12},
    }), encoding="utf-8")  # fmt: skip
    study.record("figurebench/2400.00001", {"pack": str(pack), "wall_s": 700})
    assert batch.finished(pack)
    (row,) = reporting.report(study, None)
    assert (row.status, row.refusals, row.text_recall, row.crops) == (
        "passed",
        1,
        0.95,
        2,
    )
    table = reporting.table([row])
    assert "recall" in table and "95%" in table and "12%" in table
    totals = reporting.summary([row])
    assert totals["mean_text_recall"] == 0.95 and totals["mean_crops"] == 2


def test_the_judge_scores_faithfulness_and_its_mean_is_kept() -> None:
    answers = iter(['{"score": 80, "differences": ["Arrows are thinner."]}', "no idea",
                    'ok {"score": 90, "differences": []}'])  # fmt: skip

    def handle(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        content = body["messages"][1]["content"]
        assert content[0]["text"].startswith("Image 1 is the original")
        assert sum(part["type"] == "image_url" for part in content) == 2
        return httpx.Response(
            200, json={"choices": [{"message": {"content": next(answers)}}]}
        )

    judge = Judge(
        api="openai", model="judge-x", base_url="https://j.example/v1", api_key="k"
    )
    png = make_png(4, 4, (0, 0, 0))
    out = fidelity.judge_fidelity(
        judge, png, png, repeats=3, transport=httpx.MockTransport(handle)
    )
    assert out["score"] == 85.0
    assert sum(r.get("score") is None for r in out["runs"]) == 1
