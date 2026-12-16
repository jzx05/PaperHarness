"""Turn one real ``/figo-paper`` pi session into a replay for the showcase site.

Usage::

    python examples/scripts/site/extract_session.py --session <pi session .jsonl> \
        --questions <figure pack>/notes/questions.json \
        --command "/figo-paper 2509.17186" --out <site repository>

Writes ``data/session.json``: the lines the terminal showed, in order, each with
its time in seconds from the start of the session, so the page can replay the
run at its real pace (compressed) and say how long it really took. Only what
figo showed the user is kept: the phases, the questions with their options and
the answer given, the gate facts, the candidates, and the summary. The agent's
own tool calls, the paper's text and every local path are left out.
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime
from pathlib import Path

# An answer note reads "↳ <answer>" or "↳ auto: <answer> (<the question>)".
_ANSWER = re.compile(r"^↳ (auto: )?(.*?)(?: \((?:[^()]|\([^()]*\))*\))?$", re.DOTALL)
_PATH = re.compile(r"/(?:home|tmp|Users)/\S+")


def _seconds(stamp: str) -> float:
    return datetime.fromisoformat(stamp).timestamp()


def extract_session(session: Path, questions: Path, command: str, out: Path) -> dict:
    """The replay of ``session``, written to ``out/data/session.json``."""
    rows = [
        json.loads(line) for line in session.read_text("utf-8").splitlines() if line
    ]
    asked = {
        q["id"]: q
        for q in json.loads(questions.read_text(encoding="utf-8"))["questions"]
    }
    start = _seconds(rows[0]["timestamp"])
    lines: list[dict] = [{"kind": "command", "text": command, "at": 0}]
    pending: dict | None = None  # the question waiting for its answer note

    def add(line: dict, row: dict) -> None:
        line["at"] = round(_seconds(row["timestamp"]) - start)
        lines.append(line)

    for row in rows:
        kind = row.get("type")
        if kind == "custom_message" and row.get("customType") == "figo-phase":
            title = (
                row["content"].split("\n- ", 2)[1] if "\n- " in row["content"] else ""
            )
            add({"kind": "phase", "text": title.strip()}, row)
        elif kind == "message" and row["message"].get("role") == "assistant":
            for part in row["message"].get("content") or []:
                if part.get("type") == "toolCall" and part.get("name") == "ask_user":
                    q = asked.get(part["arguments"].get("question_id"))
                    if q is not None:
                        pending = {
                            "kind": "question",
                            "text": q["question"],
                            "options": list(q["options"]),
                        }
                        add(pending, row)
        elif kind == "custom" and row.get("customType") == "figo-note":
            note = row["data"]
            title = note.get("title", "")
            match = _ANSWER.match(title) if title.startswith("↳") else None
            if match:
                answer = match.group(2).strip()
                if pending is not None and "answer" not in pending:
                    # The option the answer chose, as the question offered it.
                    chosen = [
                        o for o in pending["options"] if o.startswith(answer[:40])
                    ]
                    pending["answer"] = chosen[0] if chosen else answer
                add(
                    {"kind": "answer", "text": answer, "auto": bool(match.group(1))},
                    row,
                )
            elif note.get("kind") == "summary":
                facts = dict(note.get("facts") or [])
                add({"kind": "done", "text": f"{title} · {facts.get('time', '')}"}, row)
            elif note.get("lines"):
                add({"kind": "title", "text": title}, row)
                for text in note["lines"]:
                    add({"kind": "item", "text": text}, row)
            elif note.get("facts"):
                add({"kind": "title", "text": title}, row)
                for name, value in note["facts"]:
                    add({"kind": "fact", "text": f"{name} {value}"}, row)
            elif title and note.get("tone") != "quiet":
                add({"kind": "title", "text": title}, row)

    # Local paths (the user's home, the pack's folder) never reach a public page.
    for line in lines:
        for key in ("text", "answer"):
            if isinstance(line.get(key), str):
                line[key] = _PATH.sub("…", line[key])
    replay = {
        "command": command,
        "duration": round(_seconds(rows[-1]["timestamp"]) - start),
        "lines": lines,
    }
    (out / "data").mkdir(parents=True, exist_ok=True)
    (out / "data" / "session.json").write_text(
        json.dumps(replay, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    return replay


def main() -> None:
    parser = argparse.ArgumentParser(description="Replay a /figo-paper session.")
    parser.add_argument("--session", type=Path, required=True)
    parser.add_argument("--questions", type=Path, required=True)
    parser.add_argument("--command", required=True, help="the command as typed")
    parser.add_argument("--out", type=Path, required=True, help="the site repository")
    args = parser.parse_args()
    replay = extract_session(args.session, args.questions, args.command, args.out)
    print(
        f"{len(replay['lines'])} lines, {replay['duration']} s, written to {args.out}"
    )


if __name__ == "__main__":
    main()
