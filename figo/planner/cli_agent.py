"""An external agent CLI (Codex, DSH, WorkBuddy) as the planner backend.

The pipeline stays in Python: this planner starts the CLI as a subprocess,
gives it figo's toolkit as a stdio MCP server (:mod:`figo.planner.mcp`), and
waits for it to end its turn. The CLI is the model loop; every tool call goes
back to this process's toolkit, so validation, observation, revisions, the gate
and the ``finish`` protocol are exactly the ones pi uses.

There are no host hooks here (``hooked_file_tools`` is false): figo's own file
tools enforce the path policy, and ``Toolkit.before_stop`` is called by this
planner when the CLI ends a turn without an accepted ``finish``. When it
refuses, the same session is resumed with the gate's message (or, for a CLI
that cannot resume, a fresh session is given the message again).

One adapter per CLI (``figo.planner.agents``): each knows how to pass the
prompt and the system instructions, where to put the MCP server, and how to
read its event stream.
"""

from __future__ import annotations

import json
import subprocess
import threading
from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from figo.planner.base import Consult, Planner, PlannerResult
from figo.planner.mcp import McpBridge
from figo.planner.transcript import TranscriptWriter, recorded_session
from figo.tools.toolkit import Toolkit
from figo.utils.logging import get_logger

logger = get_logger("cli-agent")


@dataclass
class Turn:
    """What one CLI invocation reported: its session, model, text, usage."""

    thread: str | None = None
    model: str | None = None
    final_text: str = ""
    usage: dict[str, Any] = field(default_factory=dict)
    error: str | None = None


class CliAgent(ABC):
    """How to run one external agent CLI against figo's MCP server."""

    #: Backend name; recorded as ``planner`` in ``result.json``.
    name = "cli"
    #: Whether the CLI can continue the same session for a follow-up message.
    resumable = True

    @abstractmethod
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
        """The command line for one turn.

        ``thread`` is the session to resume, or ``None`` for the first turn
        (which delivers ``system_prompt`` too, when the CLI has no channel of
        its own for it). ``mcp`` is the argv of the MCP server the CLI should
        start (:meth:`McpBridge.command`).
        """

    def parse(self, line: str) -> dict[str, Any] | None:
        """One line of the CLI's stdout as an event dict, or ``None`` to skip it."""
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            return {"type": "text", "text": line}
        return event if isinstance(event, dict) else {"type": "text", "text": line}

    def observe(self, event: dict[str, Any], turn: Turn) -> None:
        """Update ``turn`` from one parsed event."""
        if event.get("type") == "text":
            text = str(event.get("text", "")).strip()
            if text:
                turn.final_text = text

    @abstractmethod
    def consult(self, prompt: str, files: Mapping[str, bytes]) -> str:
        """Ask a fresh, tool-less session of this agent one question."""


class CliAgentPlanner(Planner):
    """Run each agent session as a subprocess of an external agent CLI."""

    hooked_file_tools = False

    def __init__(
        self,
        agent: CliAgent,
        *,
        cwd: Path,
        phase: str,
        transcript_path: Path,
        allow_bash: bool,
        allow_web: bool = False,
    ) -> None:
        self._agent = agent
        self.name = agent.name
        self._cwd = cwd
        self._phase = phase
        self._transcript_path = transcript_path
        self._allow_bash = allow_bash
        self._allow_web = allow_web

    def consultant(self) -> Consult:
        """A fresh, tool-less session of the same CLI about some files."""
        agent = self._agent

        def consult(
            prompt: str, files: Mapping[str, bytes], *, title: str | None = None
        ) -> str:
            return agent.consult(prompt, files)

        return consult

    def solve(
        self,
        *,
        system_prompt: str,
        user_message: str,
        toolkit: Toolkit,
        events: Callable[[str, Any], None] | None = None,
    ) -> PlannerResult:
        agent = self._agent
        recorder = _Recorder(self._transcript_path, agent.name)
        run_dir = self._transcript_path.parent

        def run() -> None:
            with McpBridge(toolkit, run_dir).serving() as mcp:
                thread: str | None = None
                message = user_message
                while True:
                    argv = agent.argv(
                        prompt=message,
                        system_prompt=system_prompt,
                        mcp=mcp.command(),
                        cwd=self._cwd,
                        thread=thread,
                        allow_bash=self._allow_bash,
                        allow_web=self._allow_web,
                    )
                    turn = self._turn(argv, agent, recorder)
                    recorder.turns += 1
                    if turn.thread:
                        thread = turn.thread
                    if turn.model:
                        recorder.model = turn.model
                    if turn.usage:
                        recorder.usage = turn.usage
                    if toolkit.finish_result is not None:
                        return
                    if turn.error is not None:
                        recorder.error = turn.error
                        return
                    reason = toolkit.before_stop()
                    if not reason:
                        return
                    if agent.resumable and thread is not None:
                        message = reason
                    else:
                        # No session to continue: start over with the gate's
                        # message and the task; the pack on disk carries what
                        # the last session did.
                        thread = None
                        message = f"{reason}\n\n---\n\n{user_message}"

        return recorded_session(
            backend=agent.name,
            toolkit=toolkit,
            recorder=recorder,
            transcript_path=self._transcript_path,
            run=run,
            phase=self._phase,
        )

    def _turn(self, argv: list[str], agent: CliAgent, recorder: _Recorder) -> Turn:
        """Run one CLI invocation, recording its events; its outcome."""
        turn = Turn()
        recorder.writer.write("turn", {"command": argv[0], "cwd": str(self._cwd)})
        try:
            process = subprocess.Popen(
                argv,
                cwd=self._cwd,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
        except OSError as exc:
            turn.error = f"could not start {agent.name}: {exc}"
            return turn
        stderr: list[str] = []

        def drain() -> None:
            assert process.stderr is not None
            stderr.extend(process.stderr)

        drainer = threading.Thread(target=drain, daemon=True)
        drainer.start()
        assert process.stdout is not None
        try:
            for raw in process.stdout:
                line = raw.strip()
                if not line:
                    continue
                event = agent.parse(line)
                if event is None:
                    continue
                recorder.writer.write("event", event)
                agent.observe(event, turn)
        except KeyboardInterrupt:
            process.terminate()
            raise
        finally:
            code = process.wait()
            drainer.join(timeout=5)
        if stderr:
            recorder.writer.write("stderr", "".join(stderr)[-4000:])
        if code != 0 and turn.error is None:
            tail = "".join(stderr).strip().splitlines()[-3:]
            turn.error = f"{agent.name} exited with {code}" + (
                f": {' / '.join(tail)}" if tail else ""
            )
        return turn


class _Recorder:
    """The session's record: every CLI event, its stderr, and the summary."""

    def __init__(self, path: Path, backend: str) -> None:
        self.writer = TranscriptWriter(path)
        self._backend = backend
        self.turns = 0
        self.model: str | None = None
        self.usage: dict[str, Any] = {}
        self.error: str | None = None

    def stats(self) -> dict[str, Any]:
        return {"turns": self.turns, "model": self.model, "usage": self.usage}

    def close(self) -> None:
        self.writer.write(
            "session",
            {
                "backend": self._backend,
                "turns": self.turns,
                "model": self.model,
                "usage": self.usage,
                "error": self.error,
            },
        )
        self.writer.close()
