"""DSH (DeepSeek Harness) as figo's agent: ``dsh --profile headless``.

The headless profile runs one task and exits, printing the agent's last text
to stdout; it has no JSON event stream and no resume, so a refused turn starts
a fresh headless session with the gate's message. The MCP server is added
with an overlay patch (``--patch``) that mounts ``@deepseek-ai/dsh-mcp-client``
for figo's stdio server; DSH names the tools ``mcp__figo__<name>``.

DSH's model, provider, and API key come from the user's own DSH settings.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from collections.abc import Mapping
from pathlib import Path

from figo.planner.cli_agent import CliAgent


class DshAgent(CliAgent):
    name = "dsh"
    resumable = False

    def binary(self) -> str:
        chosen = os.environ.get("FIGO_DSH")
        if chosen:
            return chosen
        # which() finds the .cmd launcher npm installs on Windows.
        return shutil.which("dsh") or "dsh"

    def argv(
        self,
        *,
        prompt: str,
        system_prompt: str,
        mcp: list[str],
        cwd: Path,
        thread: str | None,
        allow_bash: bool,
        allow_web: bool,
    ) -> list[str]:
        patch = _patch_file(cwd, mcp)
        task = prompt if thread is not None else f"{system_prompt}\n\n---\n\n{prompt}"
        # The task is the remaining arguments after the launcher flags.
        return [self.binary(), "--profile", "headless", "--patch", str(patch), task]

    def consult(self, prompt: str, files: Mapping[str, bytes]) -> str:
        """One headless session with the files written to a temp folder."""
        with tempfile.TemporaryDirectory(prefix="figo-consult-") as folder:
            directory = Path(folder)
            notes = [prompt]
            for name, data in files.items():
                path = directory / Path(name).name
                path.write_bytes(data)
                if path.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
                    notes.append(f"Image file: {path}")
                else:
                    notes.append(f"--- {name} ---\n{data.decode('utf-8', 'replace')}")
            result = subprocess.run(
                [self.binary(), "--profile", "headless", "\n\n".join(notes)],
                cwd=directory,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=900,
            )
        text = result.stdout.strip()
        if result.returncode != 0 or not text:
            raise RuntimeError(
                f"dsh consult failed (exit {result.returncode}): "
                f"{result.stderr.strip()[-300:]}"
            )
        return text


def _patch_file(run_dir: Path, mcp: list[str]) -> Path:
    """Write the DSH overlay patch that mounts figo's MCP server for this run."""
    path = run_dir / "dsh-patch.yml"
    if not path.parent.is_dir():
        path.parent.mkdir(parents=True, exist_ok=True)
    # YAML is a superset of JSON; quoting every string with json.dumps keeps
    # paths and args with colons, spaces, or non-ASCII intact.
    # A DSH overlay patch is a list of patch entries; ``insert`` appends new
    # entries to the profile's composed list (a patch naming an existing id
    # replaces fields on that entry instead).
    lines = [
        "- insert:",
        "    - id: figo-mcp",
        "      name: '@deepseek-ai/dsh-mcp-client'",
        "      config:",
        "        serverName: figo",
        "        transport: stdio",
        f"        command: {json.dumps(mcp[0], ensure_ascii=False)}",
        f"        args: {json.dumps(mcp[1:], ensure_ascii=False)}",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path
