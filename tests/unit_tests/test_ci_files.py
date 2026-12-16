"""The workflows and the Dockerfile, read as files: properties a YAML lint
cannot see and Docker is not here to try.

GitHub runs a step's ``run:`` as ``bash -e {0}`` unless the job or the step
names a shell, and plain ``bash -e`` does not fail a pipeline whose first
command fails: ``pytest ... | tee log`` exits with tee's status. A check
that pipes its output would then pass whatever the checks found.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.yml"))


def _shell(workflow: dict, job: dict, step: dict) -> str | None:
    for scope in (step, job, workflow):
        shell = scope.get("shell") or (scope.get("defaults") or {}).get("run", {}).get(
            "shell"
        )
        if shell:
            return shell
    return None


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda p: p.name)
def test_a_piped_step_fails_when_its_command_fails(path: Path) -> None:
    workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
    for name, job in workflow["jobs"].items():
        for step in job.get("steps", []):
            script = step.get("run", "")
            if "|" not in script.replace("||", ""):
                continue
            # `shell: bash` makes GitHub add -o pipefail; so does setting it.
            if _shell(workflow, job, step) == "bash" or "set -o pipefail" in script:
                continue
            raise AssertionError(
                f"{path.name}: job {name}, step {step.get('name', script[:40])!r} pipes "
                "a command without pipefail, so its failure would pass"
            )


def _stages() -> dict[str, tuple[str, list[str]]]:
    """Each Dockerfile stage by name: its parent image and its instruction
    lines (comments dropped)."""
    stages: dict[str, tuple[str, list[str]]] = {}
    current = None
    for line in (ROOT / "Dockerfile").read_text(encoding="utf-8").splitlines():
        if line.startswith("FROM "):
            words = line.split()
            current = words[-1]
            stages[current] = (words[1], [])
        elif current and not line.lstrip().startswith("#"):
            stages[current][1].append(line)
    return stages


def _lines_of(target: str) -> list[str]:
    """Every line that builds ``target``, its parent stages' first."""
    stages = _stages()
    chain = []
    while target in stages:
        chain.append(target)
        target = stages[target][0]
    return [line for name in reversed(chain) for line in stages[name][1]]


def test_the_full_image_keeps_tex_out_of_the_source_layer() -> None:
    """TeX and the font downloads must come before ``COPY . .``: a layer
    after it is rebuilt on every commit, re-installing TeX and re-fetching
    the fonts from the mirror each time."""
    lines = _lines_of("full")
    copy_at = next(i for i, line in enumerate(lines) if line.startswith("COPY . ."))
    tex_at = next(i for i, line in enumerate(lines) if "texlive-xetex" in line)
    fonts_at = next(i for i, line in enumerate(lines) if "formula-fonts.sh" in line)
    assert tex_at < copy_at and fonts_at < copy_at


def test_the_blueprint_image_has_no_tex() -> None:
    assert not any("texlive" in line for line in _lines_of("blueprint"))


def test_the_full_image_is_the_default_target() -> None:
    """A plain ``docker build .`` builds the last stage: keep it the full one."""
    assert list(_stages())[-1] == "full"


def test_the_dev_container_builds_the_full_image() -> None:
    """A newcomer opening the repository in VS Code gets the full image, with
    the checkout at /work as the Dockerfile expects, and no keys baked in."""
    path = ROOT / ".devcontainer" / "devcontainer.json"
    config = json.loads(path.read_text(encoding="utf-8"))
    build = config["build"]
    assert build["dockerfile"] == "../Dockerfile" and build["context"] == ".."
    assert build["target"] == "full" and build["target"] in _stages()
    assert config["workspaceFolder"] == "/work"
    assert "target=/work" in config["workspaceMount"]
    secret = ("KEY", "TOKEN", "SECRET", "PASSWORD")
    names = [*config.get("containerEnv", {}), *config.get("remoteEnv", {})]
    assert not [n for n in names if any(word in n.upper() for word in secret)]


def test_the_dev_container_leaves_the_hosts_node_modules_alone() -> None:
    """The image runs as root, and the checkout is the host's: an npm install
    into /work/pi/node_modules would replace the host's copy with a
    root-owned one, and the host's next npm ci would fail. The container's
    packages live in a volume of their own."""
    config = json.loads(
        (ROOT / ".devcontainer" / "devcontainer.json").read_text(encoding="utf-8")
    )
    volumes = [m for m in config.get("mounts", []) if "type=volume" in m]
    assert any("target=/work/pi/node_modules" in m for m in volumes)
