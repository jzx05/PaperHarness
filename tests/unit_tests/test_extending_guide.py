"""docs/extending.md, the guide to extending Figo, names real code.

The guide tells a newcomer which files and names to touch. A rename or a
deletion would leave it pointing at a name that does not exist (such as
``FIGURE_CHECKS`` or ``planner/runtime.py``); this test fails first. It
checks the guide's code spans that are repository paths or ``figo.``
dotted names, and leaves other code spans (commands, config values) alone.
"""

from __future__ import annotations

import importlib
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
GUIDES = [ROOT / "docs" / "extending.md", ROOT / "docs" / "extending.zh-CN.md"]
#: What a code span must end with to be read as a repository path.
PATH_ENDINGS = (".py", ".md", ".toml", ".ts", ".json", ".tsv", ".sh", "/")


def references(text: str) -> list[str]:
    """The guide's code spans that name a repository path or a figo name."""
    found = []
    for span in re.findall(r"(?<!`)`([^`\n]+)`(?!`)", text):
        span = span.strip().removesuffix("()")
        if " " in span:
            continue
        if span.startswith("figo.") or ("/" in span and span.endswith(PATH_ENDINGS)):
            found.append(span)
    return found


def resolves(ref: str) -> bool:
    """A path exists in the checkout; a dotted name is a module or an
    attribute of the module named before its last part."""
    if not ref.startswith("figo."):
        return (ROOT / ref).exists()
    try:
        importlib.import_module(ref)
        return True
    except ImportError:
        pass
    module, _, name = ref.rpartition(".")
    try:
        owner = importlib.import_module(module)
    except ImportError:
        # A method on a class: figo.tools.toolkit.Toolkit.add_tools.
        parent, _, cls = module.rpartition(".")
        try:
            owner = getattr(importlib.import_module(parent), cls)
        except (ImportError, AttributeError):
            return False
    return hasattr(owner, name)


@pytest.mark.parametrize("guide", GUIDES, ids=lambda p: p.name)
def test_every_code_reference_exists(guide: Path) -> None:
    refs = references(guide.read_text(encoding="utf-8"))
    assert len(refs) >= 20, "the guide should name the code it is about"
    missing = [ref for ref in refs if not resolves(ref)]
    assert missing == []


def test_a_removed_name_is_caught() -> None:
    assert not resolves("figo.canvas.checks.FIGURE_CHECKS")
    assert not resolves("figo/planner/runtime.py")
    assert not resolves("figo.planner.base.Planner.from_context")
    assert resolves("figo.canvas.checks.SCENE_CHECKS")
    assert resolves("figo.tools.toolkit.Toolkit.add_tools")
    assert resolves("figo.planner.pi")
    assert resolves("figo/planner/pi.py")


def test_a_command_is_not_read_as_a_reference() -> None:
    text = 'Run `poe check`, set `api = "gemini"`, see `figo/fonts/sets.py`.'
    assert references(text) == ["figo/fonts/sets.py"]


def test_both_copies_name_the_same_code() -> None:
    english, chinese = (set(references(g.read_text(encoding="utf-8"))) for g in GUIDES)
    assert english == chinese
