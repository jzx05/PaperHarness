"""The figure spec and the gate's figure-specific checks: coverage, size, export."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from figo.figure.spec import FigureSpec, load_spec, spec_markdown
from tests.unit_tests.helpers import spec_data


def test_spec_ids_and_references_are_validated() -> None:
    FigureSpec.model_validate(spec_data())
    bad = [
        spec_data(
            components=[{"id": "encoder", "label": "E", "ref": "s1"}], relations=[]
        ),
        spec_data(
            components=[{"id": "node-a", "label": "E", "ref": "s1"}] * 2, relations=[]
        ),
        spec_data(relations=[{"source": "node-a", "target": "node-z", "ref": "s1"}]),
        # Structure belongs to the layout: a component names no group.
        spec_data(
            components=[
                {"id": "node-a", "label": "E", "group": "group-x", "ref": "s1"}
            ],
            relations=[],
        ),
        spec_data(aspect_ratio=5),
        spec_data(image_prompts=["too short"]),
        spec_data(colour="blue"),
    ]
    for data in bad:
        with pytest.raises(ValidationError):
            FigureSpec.model_validate(data)


def test_load_spec_lists_every_problem(tmp_path: Path) -> None:
    path = tmp_path / "figure_spec.json"
    path.write_text(json.dumps(spec_data(aspect_ratio=9, title="")), encoding="utf-8")
    with pytest.raises(ValueError, match="title:") as error:
        load_spec(path)
    lines = str(error.value).splitlines()
    assert any(line.startswith("title:") for line in lines)
    assert any(line.startswith("aspect_ratio:") for line in lines)
    path.write_text("{broken", encoding="utf-8")
    with pytest.raises(ValueError, match="not valid JSON"):
        load_spec(path)
    with pytest.raises(ValueError, match="does not exist"):
        load_spec(tmp_path / "missing.json")


def test_spec_markdown_keeps_table_cells_intact() -> None:
    spec = FigureSpec.model_validate(
        spec_data(
            components=[{"id": "node-a", "label": "A | B", "ref": "s1"}], relations=[]
        )
    )
    assert "A \\| B" in spec_markdown(spec)
