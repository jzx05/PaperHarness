"""WorkBuddy (Tencent CodeBuddy Code) as figo's agent: ``codebuddy -p``.

CodeBuddy's CLI is Claude-Code-like: ``-p`` prints a non-interactive run,
``--output-format stream-json`` emits JSONL events, ``--mcp-config`` takes a
JSON file of MCP servers, ``--append-system-prompt`` adds instructions, and
``--resume <session>`` continues a session. figo passes its tools as the MCP
server ``figo`` (stdio, ``figo mcp serve``).

The CLI is looked up as ``codebuddy`` (or ``cbc``), or ``FIGO_WORKBUDDY``.
Its model, login, and settings come from the user's own CodeBuddy setup.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from figo.planner.cli_agent import CliAgent, Turn


class WorkBuddyAgent(CliAgent):
    name = "workbuddy"
    resumable = True

    def binary(self) -> str:
        chosen = os.environ.get("FIGO_WORKBUDDY")
        if chosen:
            return chosen
        return shutil.which("codebuddy") or shutil.which("cbc") or "codebuddy"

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
        config = _mcp_config(cwd, mcp)
        argv = [
            self.binary(),
            "-p",
            prompt,
            "--output-format",
            "stream-json",
            "--verbose",
            "--mcp-config",
            str(config),
            # All writes go through figo's MCP tools; its own file tools are
            # still available but the gate and revisions judge what matters.
            "--permission-mode",
            "bypassPermissions",
        ]
        if thread is None:
            argv += ["--append-system-prompt", system_prompt]
        else:
            argv += ["--resume", thread]
        return argv

    def observe(self, event: dict[str, Any], turn: Turn) -> None:
        kind = event.get("type")
        if kind == "system":
            turn.thread = event.get("session_id") or turn.thread
            turn.model = event.get("model") or turn.model
        elif kind == "assistant":
            message = event.get("message") or {}
            for block in message.get("content") or []:
                if isinstance(block, dict) and block.get("type") == "text":
                    turn.final_text = str(block.get("text", ""))
            turn.model = message.get("model") or turn.model
        elif kind == "result":
            turn.thread = event.get("session_id") or turn.thread
            if event.get("result"):
                turn.final_text = str(event["result"])
            if event.get("total_cost_usd") is not None:
                turn.usage = {"cost_usd": event["total_cost_usd"]}
            if event.get("is_error"):
                turn.error = str(event.get("result") or "workbuddy error")

    def consult(self, prompt: str, files: Mapping[str, bytes]) -> str:
        """One non-interactive session with the files written to a temp folder."""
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
                [
                    self.binary(),
                    "-p",
                    "\n\n".join(notes),
                    "--output-format",
                    "json",
                ],
                cwd=directory,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=900,
            )
        text = result.stdout.strip()
        try:
            payload = json.loads(text)
        except json.JSONDecodeError:
            payload = None
        if isinstance(payload, dict) and payload.get("result"):
            return str(payload["result"])
        if result.returncode != 0 or not text:
            raise RuntimeError(
                f"workbuddy consult failed (exit {result.returncode}): "
                f"{result.stderr.strip()[-300:]}"
            )
        return text


def _mcp_config(run_dir: Path, mcp: list[str]) -> Path:
    """Write the MCP config file CodeBuddy reads for this run."""
    path = run_dir / "workbuddy-mcp.json"
    if not path.parent.is_dir():
        path.parent.mkdir(parents=True, exist_ok=True)
    config = {"mcpServers": {"figo": {"command": mcp[0], "args": mcp[1:]}}}
    path.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    return path
