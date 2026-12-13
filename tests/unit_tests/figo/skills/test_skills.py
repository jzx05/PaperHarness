"""Skills: the catalog every session lists and ``read_skill``, the same on every backend."""

from __future__ import annotations

from pathlib import Path

import pytest

from figo.figure.prompts import SKILLS_DIR, phase_skills, with_skills
from figo.skills import CATALOG_CHARS, SHARED_DIR, SkillTools, catalog, load_skills
from tests.unit_tests.helpers import GOOD


def _skill(root: Path, name: str, phases: str, body: str = "Body.") -> None:
    folder = root / name
    (folder / "references").mkdir(parents=True)
    (folder / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: Use it for {name}.\nmetadata:\n"
        f"  phases: {phases}\n---\n\n{body}\n",
        encoding="utf-8",
    )
    (folder / "references" / "more.md").write_text("More.", encoding="utf-8")


def test_a_phase_lists_its_skills_by_name_and_description(tmp_path: Path) -> None:
    _skill(tmp_path, "layout-rows", "spec, draw")
    _skill(tmp_path, "style-vision", "spec")
    assert [s.name for s in load_skills(tmp_path, "draw")] == ["layout-rows"]
    listed = catalog(load_skills(tmp_path, "spec"))
    assert "- `layout-rows`: Use it for layout-rows." in listed
    assert "read_skill" in listed and "Body." not in listed  # bodies load on demand
    assert catalog([]) == ""


def test_an_oversized_catalog_keeps_the_names(tmp_path: Path) -> None:
    for n in range(CATALOG_CHARS // 20):
        _skill(tmp_path, f"skill-{n:04d}", "spec")
    listed = catalog(load_skills(tmp_path, "spec"))
    assert "- `skill-0000`\n" in listed and "Use it for" not in listed
    assert "Descriptions are omitted" in listed
    assert "each with what it is for" not in listed


def test_read_skill_reads_a_skill_and_its_files_only(tmp_path: Path) -> None:
    _skill(tmp_path, "layout-rows", "spec")
    (tmp_path / "secret.md").write_text("no", encoding="utf-8")
    tools = SkillTools(load_skills(tmp_path))
    assert "Body." in tools.read_skill("layout-rows").data["text"]
    assert tools.read_skill("layout-rows", "references/more.md").data["text"] == "More."
    assert tools.read_skill("layout-rows", "../secret.md").is_error
    assert tools.read_skill("layout-rows", "/etc/passwd").is_error
    assert tools.read_skill("nope").is_error
    (tmp_path / "layout-rows" / "references" / "image.png").write_bytes(b"\x89PNG")
    binary = tools.read_skill("layout-rows", "references/image.png")
    assert binary.data["error"]["code"] == "not_text"


def test_a_path_outside_the_skill_points_to_the_file_tool(tmp_path: Path) -> None:
    # Agents guess that the guides next to the skills folder are skill files
    # (``../../guides/svg_conventions.md``); the error must say where to go.
    _skill(tmp_path, "trace", "draw")
    tools = SkillTools(load_skills(tmp_path, "draw"))
    escaped = tools.read_skill("trace", "../../guides/svg_conventions.md")
    assert escaped.is_error and "outside_skill" in str(escaped.data)
    assert "file tool" in str(escaped.data)
    missing = tools.read_skill("trace", "references/none.md")
    assert missing.is_error and "no_file" in str(missing.data)


def test_duplicate_skill_names_are_rejected(tmp_path: Path, monkeypatch) -> None:
    import figo.skills as skills

    shared, task = tmp_path / "shared", tmp_path / "task"
    shared.mkdir()
    task.mkdir()
    _skill(shared, "same", "spec")
    _skill(task, "same", "spec")
    monkeypatch.setattr(skills, "SHARED_DIR", shared)
    with pytest.raises(ValueError, match="duplicate skill names"):
        skills.phase_skills(task, "spec")


def test_the_figure_skills_are_listed_in_their_sessions(
    make_pack, figure_toolkit
) -> None:
    from figo.figure.spec_tools import SpecTools

    every = load_skills(SKILLS_DIR) + load_skills(SHARED_DIR)
    # Each skill names itself, says what it is for, and belongs to a session.
    for skill in every:
        assert skill.name == skill.path.name and skill.description
        assert skill.phases and set(skill.phases) <= {
            "spec",
            "style",
            "draw",
            "reconstruct",
        }, skill.name
    assert {s.name for s in phase_skills("spec")} >= {
        "intent",
        "image-prompt",
        "layout-pipeline-inset",
        "layout-stacked-rows",
        "layout-stage-panels",
    }
    # Method-shaped is not a direction the spec may write; tracing still uses it.
    assert "layout-method-shaped" not in {s.name for s in phase_skills("spec")}
    assert [s.name for s in phase_skills("style")] == [
        "induce-style",
        "read-exemplar",
        "web-research",
    ]
    assert {"trace-blueprint", "place-icons"} <= {s.name for s in phase_skills("draw")}
    # One mechanism for every backend: the catalog in the prompt, read_skill to load.
    assert "- `trace-blueprint`:" in with_skills("SYSTEM", "draw")
    pack = make_pack()
    assert "read_skill" in SpecTools(pack=pack, paper=pack.paper()).tool_names()
    assert "read_skill" in figure_toolkit(GOOD).tool_names()


def test_the_intent_skill_requires_a_source_for_every_spec_field() -> None:
    intent = next(s for s in load_skills(SKILLS_DIR) if s.name == "intent")
    text = (intent.path / "SKILL.md").read_text(encoding="utf-8")
    assert "coverage table" in text
    assert "**Assumptions**" in text


def test_the_icon_skill_reads_the_concepts_it_searches_by() -> None:
    from figo.skills import SkillTools

    tools = SkillTools(phase_skills("draw"))
    concepts = tools.read_skill("place-icons", "references/concepts.md").data["text"]
    assert "| frozen | frozen, snowflake" in concepts


def test_the_edit_skills_are_listed_in_its_own_sessions() -> None:
    from figo.edit import SKILLS_DIR as EDIT_SKILLS
    from figo.edit.reconstruct import session as reconstruct
    from figo.edit.revise import session as plan

    every = load_skills(EDIT_SKILLS)
    assert {s.name: s.phases for s in every} == {
        "edit-plan": (plan.PHASE,),
        "reconstruct-figure": (reconstruct.PHASE,),
    }
    assert all(s.description for s in every)
    # Apart from the figure's: no figure session lists them.
    assert not {s.name for s in load_skills(SKILLS_DIR)} & {s.name for s in every}
    # A reconstruction lists its own skill and the shared ones: tracing,
    # icons, and the layout families; a name lives in one folder only.
    assert {s.name for s in reconstruct.skills()} == {
        "reconstruct-figure", "trace-blueprint", "place-icons",
        "layout-method-shaped", "layout-pipeline-inset", "layout-stacked-rows",
        "layout-stage-panels",
    }  # fmt: skip
    names = [
        s.name
        for d in (SKILLS_DIR, SHARED_DIR, EDIT_SKILLS)
        for s in load_skills(d)
    ]
    assert len(names) == len(set(names))


def test_the_poster_skills_are_listed_in_their_sessions() -> None:
    from figo.poster.brief.toolkit import PHASE as BRIEF
    from figo.poster.fill.toolkit import PHASE, SKILLS
    from figo.poster.style.toolkit import PHASE as STYLE
    from figo.skills import phase_skills as skills_for

    every = load_skills(SKILLS)
    assert {s.name: s.phases for s in every} == {
        "poster-brief": (BRIEF,),
        "poster-fill": (PHASE,),
        "poster-style": (STYLE,),
        "poster-writing": (PHASE,),
        "read-poster": (STYLE,),
    }
    assert all(s.description for s in every)
    assert {s.name for s in skills_for(SKILLS, PHASE)} == {
        "poster-fill",
        "poster-writing",
    }
    assert {s.name for s in skills_for(SKILLS, BRIEF)} == {"poster-brief"}
    assert {s.name for s in skills_for(SKILLS, STYLE)} == {
        "poster-style",
        "read-poster",
    }
    names = [s.name for d in (SKILLS_DIR, SHARED_DIR, SKILLS) for s in load_skills(d)]
    assert len(names) == len(set(names))
