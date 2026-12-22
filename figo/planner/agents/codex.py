"""Codex CLI as figo's agent: ``codex exec --json`` with figo's MCP server.

Codex reads ``~/.codex/config.toml`` for its model and auth; figo only adds
the per-turn overrides: the MCP server ``figo`` (stdio, ``figo mcp serve``),
the developer instructions (the phase's system prompt), and a read-only
sandbox so the agent's own shell and patch tools cannot write files — every
write goes through figo's tools and its revision history. ``allow_bash``
widens the sandbox to the workspace, as ``--allow-bash`` says.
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

#: PNG/JPEG attachments codex accepts with ``-i``.
IMAGES = (".png", ".jpg", ".jpeg", ".webp")


class CodexAgent(CliAgent):
    name = "codex"
    resumable = True

    def binary(self) -> str:
        chosen = os.environ.get("FIGO_CODEX")
        if chosen:
            return chosen
        found = shutil.which("codex")
        if not found:
            return "codex"
        return _native_launcher(found)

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
        sandbox = "workspace-write" if allow_bash else "read-only"
        overrides = [
            "-c", f"sandbox_mode={json.dumps(sandbox)}",
            # `codex exec` has no one to answer an approval prompt, and its
            # default cancels every MCP call: approve them without asking.
            "-c", 'approval_policy="never"',
            "-c", f"mcp_servers.figo.command={json.dumps(mcp[0])}",
            "-c", f"mcp_servers.figo.args={_toml_array(mcp[1:])}",
            # Codex starts MCP servers with a filtered environment (PYTHONPATH
            # is dropped), so the packaged Windows build's interpreter cannot
            # import figo without forwarding it.
            "-c",
            "mcp_servers.figo.env_vars=" + _toml_array(["PYTHONPATH", "PYTHONUTF8"]),
            "-c", 'mcp_servers.figo.default_tools_approval_mode="approve"',
        ]  # fmt: skip
        if thread is None:
            overrides += [
                "-c",
                f"developer_instructions={json.dumps(system_prompt)}",
            ]
        common = ["--json", "--skip-git-repo-check", *overrides]
        if thread is not None:
            return [self.binary(), "exec", "resume", thread, *common, "--", prompt]
        return [self.binary(), "exec", *common, "--", prompt]

    def parse(self, line: str) -> dict[str, Any] | None:
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            return {"type": "text", "text": line}
        return event if isinstance(event, dict) else {"type": "text", "text": line}

    def observe(self, event: dict[str, Any], turn: Turn) -> None:
        kind = event.get("type")
        if kind == "thread.started":
            turn.thread = event.get("thread_id") or turn.thread
        elif kind == "item.completed":
            item = event.get("item") or {}
            if item.get("type") == "agent_message" and item.get("text"):
                turn.final_text = str(item["text"])
        elif kind == "turn.completed":
            if isinstance(event.get("usage"), dict):
                turn.usage = dict(event["usage"])
        elif kind == "turn.failed":
            error = event.get("error") or {}
            turn.error = str(error.get("message") or error or "turn failed")
        elif kind == "error":
            turn.error = str(event.get("message") or "codex error")

    def consult(self, prompt: str, files: Mapping[str, bytes]) -> str:
        """One ephemeral, tool-less codex session; images attach with ``-i``."""
        with tempfile.TemporaryDirectory(prefix="figo-consult-") as folder:
            directory = Path(folder)
            images: list[str] = []
            notes: list[str] = []
            for name, data in files.items():
                path = directory / Path(name).name
                path.write_bytes(data)
                if path.suffix.lower() in IMAGES:
                    images.append(str(path))
                else:
                    notes.append(f"--- {name} ---\n{data.decode('utf-8', 'replace')}")
            argv = [
                self.binary(),
                "exec",
                "--json",
                "--skip-git-repo-check",
                "--ephemeral",
                "-c",
                'sandbox_mode="read-only"',
                *[arg for image in images for arg in ("-i", image)],
                "--",
                "\n\n".join([prompt, *notes]),
            ]
            result = subprocess.run(
                argv,
                cwd=directory,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=900,
            )
        turn = Turn()
        for line in result.stdout.splitlines():
            event = self.parse(line)
            if event is not None:
                self.observe(event, turn)
        if turn.error and not turn.final_text:
            raise RuntimeError(f"codex consult failed: {turn.error}")
        if not turn.final_text:
            raise RuntimeError(
                f"codex consult returned nothing (exit {result.returncode}): "
                f"{result.stderr.strip()[-300:]}"
            )
        return turn.final_text


def _native_launcher(path: str) -> str:
    """The native codex binary behind npm's .cmd shim, when there is one.

    cmd.exe strips quotes from the ``-c`` overrides when it runs a .cmd shim,
    which breaks the TOML/JSON values (MCP server args, instructions). The
    npm package ships the real codex.exe, so run that directly on Windows.
    """
    if os.name != "nt" or not path.lower().endswith((".cmd", ".bat")):
        return path
    package = Path(path).parent / "node_modules" / "@openai" / "codex"
    pattern = "node_modules/@openai/codex-win32-*/vendor/*/bin/codex.exe"
    found = sorted(package.glob(pattern))
    return str(found[0]) if found else path


def _toml_array(items: list[str]) -> str:
    """A TOML array of strings; JSON string literals are valid TOML."""
    return "[" + ", ".join(json.dumps(item) for item in items) + "]"
