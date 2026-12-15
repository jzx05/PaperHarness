"""A stand-in for ``pi --mode rpc``, for the web server's tests.

Usage: ``python fake_pi.py <scenario.json>``. It reads JSONL commands on
stdin. For each command it writes the scenario's records listed under the
command's ``type`` (for a ``prompt``, under ``"prompt:<message>"`` when that
key exists, else ``"prompt"``), then a ``response`` carrying the command's
``id``, as pi does. An ``extension_ui_response`` gets no response record
(pi's rpc.md: it "does not produce a normal command response"); the
scenario's ``"answer"`` records follow it instead. ``"start"`` records are
written once at startup. A response carries ``"data:<type>"`` as its data;
``"fail:<type>"`` makes it a failure with that error. Every command it reads is appended to the file
named by ``$FAKE_PI_LOG``, so a test can see what reached pi. A command of
type ``"exit"`` makes it exit at once.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def main() -> None:
    scenario = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    log = os.environ.get("FAKE_PI_LOG")
    out = sys.stdout.buffer

    def write(records: list[dict]) -> None:
        for record in records:
            out.write(json.dumps(record, ensure_ascii=False).encode() + b"\n")
        out.flush()

    write(scenario.get("start", []))
    for line in sys.stdin.buffer:
        command = json.loads(line)
        if log:
            with Path(log).open("a", encoding="utf-8") as file:
                file.write(json.dumps(command, ensure_ascii=False) + "\n")
        kind = command.get("type")
        if kind == "exit":
            return
        if kind == "extension_ui_response":
            write(scenario.get("answer", []))
            continue
        key = f"prompt:{command.get('message')}" if kind == "prompt" else kind
        write(scenario.get(key, scenario.get(kind, [])))
        response = {"type": "response", "id": command.get("id"), "command": kind,
                    "success": True}  # fmt: skip
        if f"data:{kind}" in scenario:
            response["data"] = scenario[f"data:{kind}"]
        if f"fail:{kind}" in scenario:
            response.update(success=False, error=scenario[f"fail:{kind}"])
        write([response])


if __name__ == "__main__":
    main()
