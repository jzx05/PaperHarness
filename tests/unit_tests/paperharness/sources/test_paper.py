"""Paper loading and the workspace's frozen extraction."""

from __future__ import annotations

import re
from pathlib import Path

from paperharness.session.runner import prepare_workspace
from paperharness.sources.paper import load_paper
from paperharness.tasks import get_task_spec
from tests.unit_tests.helpers import TOY_PAPER, UnsetArgs


def test_section_ids_survive_reopening_the_workspace(tmp_path: Path) -> None:
    spec = get_task_spec("figure")
    options = spec.parse_options(UnsetArgs(), {})
    root = tmp_path / "ws"
    _, attached = prepare_workspace(spec, root, options=options, paper_file=TOY_PAPER)
    _, reopened = prepare_workspace(spec, root, options=options, paper_file=None)
    original = load_paper(TOY_PAPER)
    assert attached is not None and reopened is not None
    assert reopened.title == attached.title == original.title
    assert reopened.outline() == attached.outline() == original.outline()
    # The Markdown view labels each heading with the IDs the paper tools use.
    markdown = (root / "paper" / "paper.md").read_text(encoding="utf-8")
    labels = re.findall(r"^#+ \[(\w+)\] ", markdown, flags=re.MULTILINE)
    assert labels == [section["id"] for section in original.outline()]


def test_only_markdown_takes_its_title_from_a_top_heading(tmp_path: Path) -> None:
    tex = tmp_path / "draft.TEX"
    tex.write_text("\\section{Introduction}\nLoops.\n", encoding="utf-8")
    markdown = tmp_path / "draft.md"
    markdown.write_text("# TinyLoop\n\nLoops.\n", encoding="utf-8")
    assert load_paper(tex).title == "draft"
    assert [section.title for section in load_paper(tex).sections] == ["Introduction"]
    assert load_paper(markdown).title == "TinyLoop"
