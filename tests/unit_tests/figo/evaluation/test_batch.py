"""Batches of runs in pi: the command each run gets, and the study's report."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from figo.evaluation import batch

#: Stands in for `pi --mode rpc`: keeps the prompt it got, asks one question
#: (the batch must decline it), then clears figo's status as the extension
#: does once figo exits.
FAKE_PI = r"""
import json, sys
if "--version" in sys.argv:
    print("1.5.2"); sys.exit()
prompt = json.loads(sys.stdin.readline())
out = lambda value: (sys.stdout.write(json.dumps(value) + "\n"), sys.stdout.flush())
out({"type": "extension_ui_request", "id": "q", "method": "select", "title": "?", "options": ["a"]})
answer = json.loads(sys.stdin.readline())
with open(LOG, "w", encoding="utf-8") as f:
    json.dump({"argv": sys.argv[1:], "prompt": prompt, "answer": answer}, f)
out({"type": "extension_ui_request", "id": "s", "method": "setStatus", "statusKey": "figo"})
sys.stdin.read()
"""


@pytest.fixture
def bench(isolated_home: Path) -> Path:
    root = isolated_home / batch.BENCH
    (root / "ideas").mkdir(parents=True)
    (root / "ideas" / "test_1.md").write_text("# Idea\n", encoding="utf-8")
    meta = [
        {"id": "test_1", "rounded_ratio": "21:9"},
        {"id": "test_2", "rounded_ratio": "1:1"},
    ]
    (root / "test_meta.json").write_text(json.dumps(meta), encoding="utf-8")
    return root


@pytest.fixture
def fake_pi(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    log = tmp_path / "pi.json"
    script = tmp_path / "fake_pi.py"
    script.write_text(f"LOG = {str(log)!r}\n" + FAKE_PI, encoding="utf-8")
    monkeypatch.setattr(batch, "PI", [sys.executable, str(script)])
    return log


def test_an_item_needs_its_idea_and_ratio(bench: Path) -> None:
    (item,) = batch.bench_items(["test_1"])
    assert item.aspect == "21:9" and item.idea.name == "test_1.md"
    with pytest.raises(ValueError, match="test_2"):
        batch.bench_items(["test_1", "test_2"])


def test_a_run_is_one_paper_command_in_a_fresh_pi(bench: Path, fake_pi: Path) -> None:
    (item,) = batch.bench_items(["test_1"])
    study = batch.Study("s1")
    run = batch.run_in_pi(item, study.pack("test_1"), "prov/model", "high")
    seen = json.loads(fake_pi.read_text(encoding="utf-8"))
    assert run["ended_by"] == "figo exited"
    assert seen["argv"] == [
        "--mode",
        "rpc",
        "--model",
        "prov/model",
        "--thinking",
        "high",
    ]
    assert seen["prompt"]["message"] == (
        f"/paper {item.idea} --aspect 21:9 --pack {study.pack('test_1')} --no-ask"
    )
    # Nothing is left waiting on a question.
    assert seen["answer"] == {
        "type": "extension_ui_response",
        "id": "q",
        "cancelled": True,
    }
    # A pack that exists already is resumed, not started again.
    study.pack("test_1").mkdir(parents=True)
    (study.pack("test_1") / "pack.json").write_text("{}", encoding="utf-8")
    batch.run_in_pi(item, study.pack("test_1"), "prov/model", "high")
    resumed = json.loads(fake_pi.read_text(encoding="utf-8"))["prompt"]["message"]
    assert resumed == f"/paper {study.pack('test_1')} --no-ask"


def test_a_study_keeps_its_conditions_and_no_keys(
    isolated_home: Path, fake_pi: Path
) -> None:
    study = batch.Study("s2")
    conditions = batch.conditions("prov/model", "medium")
    assert conditions["pi"] == "1.5.2"
    assert "sk-" not in json.dumps(conditions) and "key" not in json.dumps(conditions)
    study.start(conditions)
    study.start(conditions)  # the same conditions go on
    with pytest.raises(ValueError, match="pi_model"):
        study.start({**conditions, "pi_model": "other/model"})


def test_the_report_reads_packs_not_claims(isolated_home: Path) -> None:
    study = batch.Study("s3")
    done, cut = study.pack("test_1"), study.pack("test_2")
    (done / ".figo").mkdir(parents=True)
    (done / "pack.json").write_text(json.dumps({
        "result": {"status": "passed", "verdict": {"classes": {
            "coverage": {"passed": True}, "layout": {"passed": True}}}},
        "sessions": [
            {"phase": "spec", "elapsed_s": 300, "gate_refusals": 0, "cost_usd": 0.8, "agent": "success"},
            {"phase": "draw", "elapsed_s": 1500, "gate_refusals": 2, "cost_usd": 3.2, "agent": "failure"},
        ],
        "review": {"rounds": [{}, {}]},
    }), encoding="utf-8")  # fmt: skip
    (done / ".figo" / "revisions.json").write_text(
        json.dumps({"revisions": [{}, {}, {}]}), encoding="utf-8"
    )
    cut.mkdir(parents=True)
    (cut / "pack.json").write_text(
        json.dumps({"sessions": [{"phase": "spec", "elapsed_s": 200}]}),
        encoding="utf-8",
    )
    study.record(
        "test_1", {"pack": str(done), "wall_s": 2400.0, "ended_by": "figo exited"}
    )
    study.record("test_2", {"pack": str(cut), "wall_s": 900.0, "ended_by": "timeout"})
    judged = {"results": {"figo": {"scores": {"overall": 62.5}}}}
    batch.judged_path(study, "test_1", "judge-x").write_text(
        json.dumps(judged), encoding="utf-8"
    )

    rows = batch.report(study, "judge-x")
    first, second = rows
    assert (first.status, first.refusals, first.review_rounds, first.revisions) == (
        "passed",
        2,
        2,
        3,
    )
    assert (first.agent_s, first.cost_usd, first.score) == (1800, 4.0, 62.5)
    assert second.status == "stopped after spec (timeout)" and second.score is None
    totals = batch.summary(rows)
    assert (totals["runs"], totals["passed"], totals["with_result"]) == (2, 1, 1)
    assert totals["mean_score"] == 62.5
    assert "test_2" in batch.table(rows)
