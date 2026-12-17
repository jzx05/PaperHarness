"""The READMEs, English and Chinese: every local link resolves, and the
showcase states the run's facts as ``docs/assets/showcase/run.json`` records
them."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
READMES = [ROOT / "README.md", ROOT / "README.zh-CN.md"]


@pytest.mark.parametrize("readme", READMES, ids=lambda p: p.name)
def test_every_relative_link_resolves(readme: Path) -> None:
    text = readme.read_text(encoding="utf-8")
    targets = re.findall(r"\]\(([^)#\s]+)", text) + re.findall(r'src="([^"]+)"', text)
    local = [t for t in targets if not re.match(r"[a-z]+:", t)]
    assert local, "the README links nothing local"
    for target in local:
        assert (ROOT / target).exists(), target


@pytest.mark.parametrize("readme", READMES, ids=lambda p: p.name)
def test_the_showcase_matches_the_run(readme: Path) -> None:
    run = json.loads(
        (ROOT / "docs/assets/showcase/run.json").read_text(encoding="utf-8")
    )
    text = readme.read_text(encoding="utf-8")
    assert run["url"] in text and run["model"] in text and run["short"] in text
    chosen = next(c for c in run["candidates"] if c["chosen"])
    assert "docs/assets/showcase/replay.gif" in text
    for c in run["candidates"]:
        assert f"docs/assets/showcase/{c['image']}" in text
    assert (
        f"{run['spec_minutes']} min" in text and f"{run['style_minutes']} min" in text
    )
    # The hero is the picked candidate, and it comes first.
    first = re.search(r"docs/assets/showcase/(c\d)\.jpg", text)
    assert first and first.group(1) == chosen["name"]
    assert "example-2212.09561" not in text and "texlive-fonts-extra" not in text
