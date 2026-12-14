"""What the sample hands to a consumer: the export's shape and its ratios."""

from __future__ import annotations

from paperdata import export

MANIFEST = {
    "papers": [
        {
            "arxiv_id": "2501.00001v2",
            "title": "T",
            "method": "The method.",
            "arxiv_url": "https://arxiv.org/abs/2501.00001v2",
            "venue": "ICML 2026",
            "license": "CC BY 4.0",
        }
    ],
    "figures": [
        {
            "id": "icml2026/2501.00001v2/fig01",
            "image": "figures/2501.00001v2-fig01.png",
            "caption": "Overview.",
            "number": 1,
            "width": 1600,
            "height": 900,
            "topic": "vision_perception",
        }
    ],
}


def test_one_entry_per_figure_in_the_bench_shape() -> None:
    (entry,) = export.build(MANIFEST, None)
    assert entry["id"] == "icml2026/2501.00001v2/fig01"
    assert entry["content"] == "The method."
    assert entry["visual_intent"] == "Overview."
    assert entry["path_to_gt_image"] == "figures/2501.00001v2-fig01.png"
    assert (entry["width"], entry["height"]) == (1600, 900)
    assert entry["rounded_ratio"] == "16:9"
    assert entry["license"] == "CC BY 4.0"


def test_ratios_name_the_nearest_tier_and_fall_back_to_a_number() -> None:
    assert export._ratio(2100, 900) == "21:9"
    assert export._ratio(1200, 1600) == "3:4"
    assert export._ratio(1000, 0) == ""
    value = export._ratio(1000, 400)  # 2.5:1 is not a tier
    assert value.endswith(":1") and value.startswith("2.5")


def test_a_selection_keeps_only_the_picked_figures_and_their_papers(tmp_path) -> None:
    import json

    from paperdata.io import write_json

    from paperdata import cli

    write_json(tmp_path / "manifest.json", MANIFEST)
    write_json(tmp_path / "selection.json", {"kept": ["icml2026/2501.00001v2/fig01"]})
    cli.main(
        ["select", "--dir", str(tmp_path), "--file", str(tmp_path / "selection.json")]
    )
    selected = json.loads((tmp_path / "selected.json").read_text())
    assert [figure["id"] for figure in selected["figures"]] == [
        "icml2026/2501.00001v2/fig01"
    ]
    assert [paper["arxiv_id"] for paper in selected["papers"]] == ["2501.00001v2"]


def test_a_sample_keeps_the_papers_it_was_drawn_with(tmp_path, monkeypatch) -> None:
    import argparse

    from paperdata.io import write_json

    from paperdata import cli, match, roster

    entries = [roster.Entry(key=f"k{i}", title=f"Paper {i}") for i in range(3)]
    matches = {
        e.key: {
            "key": e.key,
            "arxiv_id": f"2501.0000{i}v1",
            "arxiv_title": e.title,
            "authors": [],
        }
        for i, e in enumerate(entries)
    }
    cache = tmp_path / "cache"
    write_json(cache / "matches.json", matches)
    monkeypatch.setattr(cli, "_cache", lambda: cache)
    monkeypatch.setattr(cli, "_entries", lambda limit: entries)
    monkeypatch.setattr(cli, "_frozen", lambda name: cache / "samples" / f"{name}.json")
    drawn = [(entries[0], match.Match(**matches["k0"]))]
    monkeypatch.setattr(cli, "_matched", lambda limit: drawn)

    args = argparse.Namespace(limit=1, name="s")
    assert [f.arxiv_id for _, f in cli._pairs(args)] == ["2501.00000v1"]
    # Later the draw would return other papers; the frozen list still wins.
    monkeypatch.setattr(
        cli, "_matched", lambda limit: [(entries[2], match.Match(**matches["k2"]))]
    )
    assert [f.arxiv_id for _, f in cli._pairs(args)] == ["2501.00000v1"]


def test_a_selection_names_ids_the_manifest_does_not_have(tmp_path, capsys) -> None:
    from paperdata.io import write_json

    from paperdata import cli

    write_json(tmp_path / "manifest.json", MANIFEST)
    write_json(tmp_path / "selection.json", {"kept": ["icml2026/gone/fig09"]})
    cli.main(
        ["select", "--dir", str(tmp_path), "--file", str(tmp_path / "selection.json")]
    )
    assert "not in the manifest" in capsys.readouterr().out
    assert (tmp_path / "selected.json").is_file()
