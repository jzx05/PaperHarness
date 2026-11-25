"""Measuring the library search: automatic precisions and pooled, blind labels."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from figo.library import benchmark
from figo.library.benchmark import Query
from figo.library.store import Exemplar, Library
from tests.unit_tests.helpers import DEMO_DIR

PNG = (DEMO_DIR / "blueprint.png").read_bytes()


def _library(root: Path) -> Library:
    """Six figures: three stage-panel agents, three pipeline diffusions."""
    library = Library(root / "library")
    for n in range(1, 4):
        library.add(Exemplar(f"a/agent-{n}", f"Agent {n}", "agent planner tools loop",
                             topics=["agent_reasoning"], structure="stage_panels",
                             review="keep"), PNG)  # fmt: skip
        library.add(Exemplar(f"a/diff-{n}", f"Diff {n}", "diffusion denoising unet",
                             topics=["generative_learning"], structure="linear_pipeline",
                             review="keep"), PNG)  # fmt: skip
    library.save()
    return library


def _queries(root: Path) -> Path:
    folder = root / "eval"
    folder.mkdir()
    queries = [
        {"id": "q01", "structure": "stage_panels", "text": "agent planner",
         "source": "a test"},
        {"id": "q02", "structure": "linear_pipeline", "text": "diffusion unet",
         "exclude": ["a/diff-1"]},
    ]  # fmt: skip
    (folder / "queries.json").write_text(json.dumps(queries), encoding="utf-8")
    return folder


def _answer(folder: Path, picks: dict[str, str]) -> None:
    path = folder / "answers.md"
    text = path.read_text(encoding="utf-8")
    for qid, answer in picks.items():
        text = text.replace(f"- {qid}: ", f"- {qid}: {answer}")
    path.write_text(text, encoding="utf-8")


def test_the_automatic_precisions(tmp_path: Path) -> None:
    library = _library(tmp_path)
    folder = _queries(tmp_path)
    bm25 = benchmark.RETRIEVERS["bm25"]
    queries = benchmark.load_queries(folder)
    assert queries[1].exclude == ("a/diff-1",)
    # The query's own paper never counts.
    assert "a/diff-1" not in benchmark.ranked(library, bm25, queries[1], 12)
    # Six figures, three of each structure: today's search ranks the asked one
    # first but does not filter, so half the top twelve match.
    assert benchmark.structure_precision(library, bm25, queries) == pytest.approx(
        (3 / 6 + 2 / 5) / 2
    )
    # Leave one out: each figure's two topic mates are in its top six of five.
    assert benchmark.topic_precision(library, bm25) == pytest.approx(2 / 5)


def test_labels_are_pooled_blind_and_serve_every_retriever(
    tmp_path: Path, monkeypatch
) -> None:
    library = _library(tmp_path)
    folder = _queries(tmp_path)

    def agents_only(library: Library, query: Query, limit: int) -> list[Exemplar]:
        return [e for e in library.usable() if e.id.startswith("a/agent")][:limit]

    monkeypatch.setattr(
        benchmark,
        "RETRIEVERS",
        {"bm25": benchmark.RETRIEVERS["bm25"], "new": agents_only},
    )
    assert benchmark.write_sheets(library, folder) == 6 + 5
    pending = json.loads((folder / "pending.json").read_text(encoding="utf-8"))
    assert sorted(pending["q01"]) == sorted(e.id for e in library.usable())
    assert (folder / "sheets" / "q01.png").is_file()
    answers = (folder / "answers.md").read_text(encoding="utf-8")
    # Nothing says which retriever found a figure.
    assert "bm25" not in answers and "new" not in answers
    assert "`stage_panels`: agent planner" in answers

    # The agent figures are usable for q01; q02 is left for later.
    numbers = " ".join(
        str(n) for n, i in enumerate(pending["q01"], 1) if i.startswith("a/agent")
    )
    _answer(folder, {"q01": numbers})
    assert benchmark.ingest(folder) == 6
    rows = {r["retriever"]: r for r in benchmark.report(library, folder)}
    assert rows["new"]["unlabeled"] == 0 + 3 and rows["new"]["usable"] is None
    # Only what still lacks a label is asked again.
    assert benchmark.write_sheets(library, folder) == 5
    assert "- q01" not in (folder / "answers.md").read_text(encoding="utf-8")
    _answer(folder, {"q02": "-"})
    assert benchmark.ingest(folder) == 5
    rows = {r["retriever"]: r for r in benchmark.report(library, folder)}
    # q01: bm25 keeps 3 of 6; q02: none of 5; the new one: 3 of 3, then 3 agents
    # that q02 never wanted.
    assert rows["bm25"]["usable"] == pytest.approx(3 / 11, abs=1e-3)
    assert rows["new"]["usable"] == pytest.approx(3 / 6, abs=1e-3)
    assert benchmark.write_sheets(library, folder) == 0
    # With every result labeled, only the queries and the labels remain.
    assert sorted(p.name for p in folder.iterdir()) == ["labels.json", "queries.json"]


def test_a_number_not_on_the_sheet_is_refused(tmp_path: Path) -> None:
    library = _library(tmp_path)
    folder = _queries(tmp_path)
    benchmark.write_sheets(library, folder)
    _answer(folder, {"q01": "1 99"})
    with pytest.raises(ValueError, match=re.escape("q01: no figure numbered [99]")):
        benchmark.ingest(folder)
