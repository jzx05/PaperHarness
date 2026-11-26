"""Unattended batches of real runs in pi.

A study is a named folder under ``evaluations/`` (committed): ``batch.json``
holds its conditions (pi's model and thinking level, the image settings
without keys, pi's version, figo's commit) and one entry per run; the packs
themselves stay in ``packs/`` (ignored). Each run is one fresh pi in RPC mode,
started on the checkout, that is sent ``/figo-paper <idea> --no-ask --aspect
<ratio> --pack <pack>`` and closed once figo exits: the same run a person
starts by hand, with the recommended answers and the best-screened blueprint.

Items are PaperBanana-Bench ``test`` items: their idea files are written when
missing, and the original's ratio comes from ``test_meta.json``. While a batch
runs, its study holds the process id (``run.pid``), so it can be found and
stopped from another process. The report (:mod:`figo.evaluation.report`)
reads each pack's record (status, gate, refusals, time, cost, revisions) and,
when asked, has the judge compare the exported PNG with the original
(:func:`figo.evaluation.paperbanana.compare`).
"""

from __future__ import annotations

import json
import os
import queue
import signal
import subprocess
import threading
import time
from collections.abc import Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from figo.utils.clock import now
from figo.utils.config import CHECKOUT, home_dir, load_config, packs_dir
from figo.utils.io import read_json, write_json_atomic, write_text_atomic
from figo.utils.logging import get_logger

logger = get_logger("batch")

MANIFEST = "batch.json"
SUMMARY = "summary.json"
#: How pi is started; tests point it at a stand-in.
PI = ["pi"]
#: The longest one run may take before its pi is closed (a dense figure takes
#: 20-40 minutes; image models alone can take 6).
RUN_TIMEOUT_S = 3 * 3600
#: Where the bench's idea files and metadata live; missing ideas are written
#: from the pinned split (:func:`figo.evaluation.paperbanana.write_ideas`).
BENCH = Path("devset") / "paperbanana"
#: The running batch's process id, in its study folder, while it runs.
PID = "run.pid"
#: Set when the batch is told to stop (SIGTERM): no new run starts, and the
#: running ones close their pi, which stops figo with it.
STOP = threading.Event()


@dataclass(frozen=True)
class Item:
    """One run: a PaperBanana idea drawn as a figure, or (with ``image``) a
    test figure reconstructed as SVG (:mod:`figo.evaluation.fidelity`)."""

    id: str
    idea: Path | None = None
    #: The original's ratio, e.g. ``16:9``, passed as ``--aspect``.
    aspect: str = ""
    #: The figure ``/figo-edit --svg-only`` reconstructs.
    image: Path | None = None


def reconstruction_items(ids: Sequence[str]) -> list[Item]:
    """Items that reconstruct the named test figures (``<bench>/<id>``).

    Raises:
        ValueError: If a name is not a test figure of a bench.
    """
    from figo.evaluation.items import image_of

    return [Item(item_id, image=image_of(item_id)) for item_id in ids]


def bench_items(ids: Sequence[str]) -> list[Item]:
    """The bench items to run, in order; idea files missing are written first.

    Raises:
        ValueError: If an id is not in the test split's metadata.
    """
    root = home_dir() / BENCH
    meta = {m["id"]: m for m in read_json(root / "test_meta.json")}
    if absent := [
        i for i in ids if i in meta and not (root / "ideas" / f"{i}.md").is_file()
    ]:
        from figo.evaluation.paperbanana import write_ideas

        write_ideas(root / "ideas", absent)
    items, missing = [], []
    for item_id in ids:
        idea = root / "ideas" / f"{item_id}.md"
        if item_id not in meta or not idea.is_file():
            missing.append(item_id)
            continue
        items.append(Item(item_id, idea, meta[item_id]["rounded_ratio"]))
    if missing:
        raise ValueError(f"not in PaperBanana-Bench's test split: {missing}")
    return items


def _redacted(value: Any) -> Any:
    """``value`` without its keys: a study records settings, never secrets."""
    if isinstance(value, dict):
        return {k: _redacted(v) for k, v in value.items() if "key" not in k.lower()}
    if isinstance(value, list):
        return [_redacted(v) for v in value]
    return value


def _output(command: list[str]) -> str | None:
    try:
        done = subprocess.run(command, capture_output=True, text=True, check=False)
    except OSError:
        return None
    return done.stdout.strip() or None


def conditions(model: str, thinking: str) -> dict[str, Any]:
    """What every run of a study shares, as recorded in its manifest."""
    return {
        "pi_model": model,
        "thinking": thinking,
        "pi": _output([*PI, "--version"]),
        "figo_commit": _output(["git", "-C", str(CHECKOUT), "rev-parse", "HEAD"]),
        "image": _redacted(load_config().get("image", {})),
    }


class Study:
    """One study's folder and manifest; safe to update from several runs."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.root = home_dir() / "evaluations" / name
        self._lock = threading.Lock()

    @property
    def manifest(self) -> dict[str, Any]:
        path = self.root / MANIFEST
        return read_json(path) if path.is_file() else {"conditions": None, "runs": {}}

    def start(self, conditions: dict[str, Any]) -> None:
        """Record the conditions; a study keeps them for all its runs.

        Raises:
            ValueError: If the study already ran under other conditions.
        """
        with self._lock:
            manifest = self.manifest
            kept = manifest["conditions"]
            if kept is not None:
                differ = sorted(
                    k
                    for k in ("pi_model", "thinking", "image")
                    if kept[k] != conditions[k]
                )
                if differ:
                    raise ValueError(
                        f"study {self.name} ran with other {', '.join(differ)}; "
                        "start a new study to compare"
                    )
            else:
                manifest["conditions"] = conditions
            write_json_atomic(self.root / MANIFEST, manifest)

    def record(self, item_id: str, run: dict[str, Any]) -> None:
        with self._lock:
            manifest = self.manifest
            manifest["runs"][item_id] = run
            write_json_atomic(self.root / MANIFEST, manifest)

    def pack(self, item_id: str, kind: str = "paper") -> Path:
        name = f"{self.name}-{item_id.replace('/', '-')}"
        path = packs_dir(kind) / name
        legacy = packs_dir() / name
        # Studies made before the task folders keep their runs at the root.
        return path if path.exists() or not legacy.exists() else legacy


def figure_pack(pack: Path) -> Path:
    """Where a run's figure is: the pack itself, or an edit pack's latest
    reconstruction (which may not exist yet)."""
    if (pack / "edit.json").is_file():
        from figo.evaluation.reconstruct import svg_pack_of

        return svg_pack_of(pack) or pack / "svg" / "v0"
    return pack


def finished(pack: Path) -> bool:
    """Whether a run reached its result (passed, or left for the user to decide)."""
    path = figure_pack(pack) / "pack.json"
    return path.is_file() and read_json(path).get("result") is not None


def running_pid(study: Study) -> int | None:
    """The process id of ``study``'s batch if it is running, else ``None``."""
    path = study.root / PID
    try:
        pid = int(path.read_text(encoding="utf-8"))
        os.kill(pid, 0)
    except (OSError, ValueError):
        return None
    return pid


def run_study(
    study: Study, items: Sequence[Item], model: str, thinking: str, jobs: int = 1
) -> list[str]:
    """Run each item not yet finished, ``jobs`` at a time; returns the items run.

    The study holds this process's id while it runs, so ``figo batch stop``
    (and pi's ``/figo-stop``) can find it; SIGTERM stops it between runs and
    closes the runs in flight.
    """
    if (pid := running_pid(study)) is not None:
        raise ValueError(f"study {study.name} is running already (process {pid})")
    STOP.clear()
    previous = signal.signal(signal.SIGTERM, lambda *_: STOP.set())
    write_text_atomic(study.root / PID, str(os.getpid()))
    done: list[str] = []

    def one(item: Item) -> None:
        pack = study.pack(item.id, "edit" if item.image is not None else "paper")
        if STOP.is_set() or finished(pack):
            return
        run = run_in_pi(item, pack, model, thinking)
        study.record(item.id, run)
        done.append(item.id)
        logger.info("%s: %s after %.0f s", item.id, run["ended_by"], run["wall_s"])

    try:
        with ThreadPoolExecutor(max(1, jobs)) as pool:
            list(pool.map(one, items))
    finally:
        (study.root / PID).unlink(missing_ok=True)
        signal.signal(signal.SIGTERM, previous)
    return done


def stop(study: Study) -> int:
    """Tell ``study``'s running batch to stop; returns its process id.

    Raises:
        ValueError: If the study is not running.
    """
    pid = running_pid(study)
    if pid is None:
        raise ValueError(f"study {study.name} is not running")
    os.kill(pid, signal.SIGTERM)
    return pid


def _lines(stream: Any, sink: queue.Queue[str | None]) -> None:
    for line in stream:
        sink.put(line)
    sink.put(None)


def _events(
    process: subprocess.Popen[str], deadline: float
) -> Iterator[dict[str, Any]]:
    """pi's events until it exits or the deadline passes; a reader thread keeps
    a silent pi (a long image request) from blocking the deadline."""
    lines: queue.Queue[str | None] = queue.Queue()
    threading.Thread(target=_lines, args=(process.stdout, lines), daemon=True).start()
    while (left := deadline - time.monotonic()) > 0 and not STOP.is_set():
        try:
            line = lines.get(timeout=min(left, 5.0))
        except queue.Empty:
            continue
        if line is None:
            return
        try:
            yield json.loads(line)
        except json.JSONDecodeError:
            continue


def run_in_pi(item: Item, pack: Path, model: str, thinking: str) -> dict[str, Any]:
    """One run of ``item`` in a fresh pi; returns its manifest entry.

    A pack that exists already is resumed (``/figo-paper <pack>``), so a batch cut
    off midway goes on from where each run stood.
    """
    if item.image is not None:
        # A reconstruction asks nothing: --svg-only, in an edit pack of its own.
        # Paths are quoted: the extension splits the command on spaces.
        target = [f'"{pack}"'] if (pack / "edit.json").is_file() else [
            f'"{item.image}"', "--pack", f'"{pack}"'
        ]  # fmt: skip
        message = " ".join(["/figo-edit", *target, "--svg-only"])
    else:
        target = [str(pack)] if (pack / "pack.json").is_file() else [
            str(item.idea), "--aspect", item.aspect, "--pack", str(pack)
        ]  # fmt: skip
        message = " ".join(["/figo-paper", *target, "--no-ask"])
    command = [*PI, "--mode", "rpc", "--model", model, "--thinking", thinking]
    started, clock = now(), time.monotonic()
    process = subprocess.Popen(
        command, cwd=CHECKOUT, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, text=True, encoding="utf-8",
    )  # fmt: skip

    def send(value: dict[str, Any]) -> None:
        assert process.stdin is not None
        process.stdin.write(json.dumps(value) + "\n")
        process.stdin.flush()

    send({"id": "paper", "type": "prompt", "message": message})
    ended_by = "timeout"
    try:
        for event in _events(process, clock + RUN_TIMEOUT_S):
            if event.get("type") != "extension_ui_request":
                continue
            if event.get("method") in ("select", "confirm", "input", "editor"):
                # --no-ask leaves nothing to ask; anything else (a trust
                # prompt) is declined rather than left waiting.
                send(
                    {
                        "type": "extension_ui_response",
                        "id": event["id"],
                        "cancelled": True,
                    }
                )
            elif (
                event.get("method") == "setStatus"
                and event.get("statusKey") == "figo"
                and "statusText" not in event
            ):
                # The extension clears its status line once figo has exited.
                ended_by = "figo exited"
                break
        else:
            if STOP.is_set():
                ended_by = "stopped"
            else:
                ended_by = "pi exited" if process.poll() is not None else "timeout"
    finally:
        if process.stdin is not None:
            process.stdin.close()
        process.terminate()
        try:
            process.wait(timeout=60)
        except subprocess.TimeoutExpired:
            process.kill()
    return {
        "pack": str(pack),
        "message": message,
        "started": started,
        "wall_s": round(time.monotonic() - clock, 1),
        "ended_by": ended_by,
    }


def judged_path(study: Study, item_id: str, judge_model: str) -> Path:
    # Item and model names may hold "/" (figurebench/..., openai/gpt-...): one file each.
    return (
        study.root / f"{item_id.replace('/', '-')}.{judge_model.replace('/', '-')}.json"
    )


def judge_runs(study: Study, judge: Any, repeats: int = 3) -> list[str]:
    """Compare each exported figure not yet judged by ``judge`` with its
    original; returns the items judged now. A run without a PNG is skipped."""
    from figo.evaluation.fidelity import judge_fidelity
    from figo.evaluation.items import image_of
    from figo.evaluation.paperbanana import bench_items as originals
    from figo.evaluation.paperbanana import compare, record
    from figo.evaluation.reconstruct import is_reconstruction

    todo = {
        item_id: figure_pack(Path(run["pack"])) / "exports" / "figure.png"
        for item_id, run in study.manifest["runs"].items()
        if (figure_pack(Path(run["pack"])) / "exports" / "figure.png").is_file()
        and not judged_path(study, item_id, judge.model).is_file()
    }
    if not todo:
        return []
    if is_reconstruction(list(todo)):
        for item_id, png in todo.items():
            judged = judge_fidelity(
                judge, image_of(item_id).read_bytes(), png.read_bytes(), repeats=repeats
            )
            write_json_atomic(
                judged_path(study, item_id, judge.model),
                {"judge": judge.model, "repeats": repeats, **judged},
            )
            logger.info("%s judged: %s", item_id, judged["score"])
        return sorted(todo)
    for item_id, item in originals(todo).items():
        images = {"figo": todo[item_id]}
        results = compare(
            judge, item, {"figo": todo[item_id].read_bytes()}, repeats=repeats
        )
        write_json_atomic(
            judged_path(study, item_id, judge.model),
            record(judge, item, images, results, repeats),
        )
        logger.info("%s judged: %s", item_id, results["figo"].scores.get("overall"))
    return sorted(todo)
