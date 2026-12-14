"""Fixtures for the end-to-end tests, which run the real pi.

pi reads its settings, installed packages, and extensions from its agent
directory (``~/.pi/agent`` by default). A test must not see the developer's:
an installed copy of figo's extension would load beside the one under test
and clash on its tool names, and their models and settings would change
what pi does. Each test gets an empty agent directory of its own.
"""

from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture(autouse=True)
def _own_pi_agent_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    agent = tmp_path / "pi-agent"
    agent.mkdir()
    monkeypatch.setenv("PI_CODING_AGENT_DIR", str(agent))
