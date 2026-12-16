"""No doc or development skill names code that has been removed.

The extension guide's own test resolves every name in it; the other docs
name pack-relative paths and short module paths a resolver cannot check,
so for them this test bans the names known to be gone, each because a
newcomer following it would look for something that does not exist.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DOCS = sorted(
    [
        *ROOT.glob("*.md"),
        *(ROOT / "docs").glob("*.md"),
        *(ROOT / ".claude" / "skills").glob("*/SKILL.md"),
        *(ROOT / ".agents" / "skills").glob("*/SKILL.md"),
    ]
)
#: Removed names, and what replaced them.
GONE = {
    "FIGURE_CHECKS": "figo.edit.reconstruct.session.CHECKS (and SCENE_CHECKS)",
    "from_context": "Planner subclasses implement solve only",
    "runtime.TranscriptWriter": "figo.planner.transcript.TranscriptWriter",
    "planner/runtime.py": "figo/planner/transcript.py",
}


@pytest.mark.parametrize("doc", DOCS, ids=lambda p: str(p.relative_to(ROOT)))
def test_no_removed_name_is_named(doc: Path) -> None:
    text = doc.read_text(encoding="utf-8")
    found = {name: instead for name, instead in GONE.items() if name in text}
    assert found == {}


def test_the_guide_still_resolves_them_as_missing() -> None:
    """The names really are gone, so banning them is right."""
    from tests.unit_tests.test_extending_guide import resolves

    assert not resolves("figo.canvas.checks.FIGURE_CHECKS")
    assert not resolves("figo.planner.base.Planner.from_context")
    assert not resolves("figo/planner/runtime.py")
    assert resolves("figo.planner.transcript.TranscriptWriter")


#: A citation of a design.md section: "design.md §8", "design §18.3",
#: "[design.md](design.md) §9".
DESIGN_CITE = re.compile(
    r"design(?:\.md)?(?:`{1,2}|\]\(design\.md\))?\s+§(\d+(?:\.\d+)?)"
)


def _design_sections() -> set[str]:
    text = (ROOT / "docs" / "design.md").read_text(encoding="utf-8")
    return set(re.findall(r"^#{2,3} (\d+(?:\.\d+)?)[. ]", text, flags=re.MULTILINE))


def test_every_cited_design_section_exists() -> None:
    """Code and docs cite design.md by section number; a renumbered or
    removed section leaves the citation pointing at the wrong decision."""
    sections = _design_sections()
    files = [
        *DOCS,
        *(ROOT / "figo").rglob("*.py"),
        *(ROOT / "figo").rglob("*.md"),
        *(ROOT / "pi").glob("*/*.ts"),
    ]
    dangling = sorted(
        f"{path.relative_to(ROOT)}: §{number}"
        for path in files
        for number in DESIGN_CITE.findall(path.read_text(encoding="utf-8"))
        if number not in sections
    )
    assert len(sections) > 20 and dangling == []
