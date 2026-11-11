"""The pack: one directory per figure task, holding its inputs and results.

Layout (``docs/architecture.md``)::

    <packs>/<YYYYMMDD>-<name>/
      input/            the user's inputs: paper.pdf or idea.md, sketch.png
      extracted/        frozen extraction: sections.json, paper.md, pages/pNN.png
      figure_spec.json  the figure spec; frozen once submitted
      draft/            the image model's quick version: draft.png, draft.json
      figure.svg        the editable source of truth
      assets/           images the SVG references
      notes/            the agent's own notes and plans
      exports/          figure.pdf, figure.png
      report.md         the final report
      pack.json         metadata: inputs, options, spec hash, stage results, the decision
      .paperharness/    harness-owned: revisions/, runs/<stamp>-<phase>/, paperharness.log

The pack is the agent's working directory. Everything except ``figure.svg``,
``assets/``, ``notes/``, and the spec before it is frozen is read-only to the
agent (:meth:`Pack.protected_paths`).
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import asdict, dataclass
from functools import cached_property
from pathlib import Path
from typing import Any

from paperharness import __version__
from paperharness.session.history import RevisionHistory, sha256
from paperharness.sources.paper import Paper
from paperharness.utils.config import run_stamp
from paperharness.utils.io import write_json_atomic, write_text_atomic

STATE_DIR_NAME = ".paperharness"
META_NAME = "pack.json"
SOURCE_NAME = "figure.svg"
SPEC_NAME = "figure_spec.json"

#: Statuses of a pack, in the order a run moves through them.
STATUSES = (
    "new",  # created; the spec has not been frozen yet
    "spec_ready",  # the spec is frozen; drawing has not finished
    "passed",  # the gate passed on the final figure
    "needs_decision",  # the gate still failed when the session ended
    "accepted",  # the user accepted the figure
    "rejected",  # the user rejected the figure
)


@dataclass(frozen=True)
class FigureOptions:
    """What the user asked for; stored in ``pack.json`` and read by every stage."""

    #: Printed width in centimeters; text must print at 6 pt or more at this
    #: width. The default is the full text width of a two-column paper.
    width_cm: float = 17.5
    #: Canvas width / height; ``None`` lets the agent propose one in the spec.
    aspect_ratio: float | None = None
    #: One line about the wanted style.
    style: str = ""
    #: Make the quick version with the image model.
    draft: bool = True
    #: Where the figure goes in the paper project once it passes or is
    #: accepted; the suffix picks the file (``.pdf``, ``.png``, or ``.svg``).
    copy_to: str | None = None
    #: Font set name for formulas (``paperharness.fonts``); ``None`` is the default set.
    font: str | None = None

    @property
    def print_width_pt(self) -> float:
        return self.width_cm / 2.54 * 72


class Pack:
    """Paths, metadata, and source access for one figure task."""

    def __init__(self, root: Path, meta: dict[str, Any]) -> None:
        self.root = root.resolve()
        self.meta = meta

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------

    @property
    def input_dir(self) -> Path:
        return self.root / "input"

    @property
    def extracted_dir(self) -> Path:
        return self.root / "extracted"

    @property
    def pages_dir(self) -> Path:
        return self.extracted_dir / "pages"

    @property
    def draft_dir(self) -> Path:
        return self.root / "draft"

    @property
    def assets_dir(self) -> Path:
        return self.root / "assets"

    @property
    def notes_dir(self) -> Path:
        """Scratch space for the agent's own notes and plans."""
        return self.root / "notes"

    @property
    def exports_dir(self) -> Path:
        return self.root / "exports"

    @property
    def state_dir(self) -> Path:
        return self.root / STATE_DIR_NAME

    @property
    def runs_dir(self) -> Path:
        return self.state_dir / "runs"

    @property
    def pdf_path(self) -> Path:
        """The paper the agent reads; with a mask, the redacted copy."""
        return self.input_dir / "paper.pdf"

    @property
    def idea_path(self) -> Path:
        return self.input_dir / "idea.md"

    @property
    def sections_path(self) -> Path:
        """The frozen extraction: the paper's sections and page count."""
        return self.extracted_dir / "sections.json"

    @property
    def paper_path(self) -> Path:
        """The same sections as Markdown with section IDs, for file tools."""
        return self.extracted_dir / "paper.md"

    @property
    def draft_path(self) -> Path:
        return self.draft_dir / "draft.png"

    @property
    def source_name(self) -> str:
        return SOURCE_NAME

    @property
    def source_path(self) -> Path:
        return self.root / SOURCE_NAME

    @property
    def spec_path(self) -> Path:
        return self.root / SPEC_NAME

    @property
    def sketch_path(self) -> Path:
        return self.input_dir / "sketch.png"

    @property
    def questions_path(self) -> Path:
        """The spec session's clarifying questions, written before asking them."""
        return self.notes_dir / "questions.json"

    @property
    def brief_path(self) -> Path:
        """The answers, one appended per answer so an interrupted run resumes."""
        return self.input_dir / "brief.json"

    @property
    def report_path(self) -> Path:
        return self.root / "report.md"

    @property
    def meta_path(self) -> Path:
        return self.root / META_NAME

    @cached_property
    def history(self) -> RevisionHistory:
        """The pack's revision history, loaded once per instance."""
        return RevisionHistory(self.state_dir)

    def protected_paths(self) -> tuple[Path, ...]:
        """Paths the agent may not write: inputs, harness outputs, harness state.

        The spec joins them once it is frozen, so no code path lets the agent
        change it while drawing.
        """
        paths = [
            self.input_dir,
            self.extracted_dir,
            self.draft_dir,
            self.exports_dir,
            self.state_dir,
            self.report_path,
            self.meta_path,
        ]
        if self.spec_frozen:
            paths.append(self.spec_path)
        return tuple(paths)

    # ------------------------------------------------------------------
    # Source
    # ------------------------------------------------------------------

    def read_source(self) -> str:
        return self.source_path.read_text(encoding="utf-8")

    def source_bytes(self) -> bytes:
        """Raw source bytes; revisions snapshot and hash these, not decoded text."""
        return self.source_path.read_bytes()

    def write_source(self, text: str) -> None:
        """Write the source as UTF-8, atomically, so readers never see a partial file."""
        write_text_atomic(self.source_path, text)

    def source_sha256(self) -> str:
        """Hash compared with the latest revision to tell whether the source changed."""
        return sha256(self.source_bytes())

    # ------------------------------------------------------------------
    # Metadata and status
    # ------------------------------------------------------------------

    @property
    def options(self) -> FigureOptions:
        return FigureOptions(**self.meta["options"])

    @property
    def sketch(self) -> dict[str, Any] | None:
        """Where the sketch comes from: ``kind`` is ``image`` (a file the user
        gave) or ``paper_figure`` (a figure in the paper; ``hint`` says which,
        and ``page`` and ``box`` are set once the agent has cropped it)."""
        return self.meta["inputs"].get("sketch")

    @property
    def spec_frozen(self) -> bool:
        return self.meta.get("spec") is not None

    def freeze_spec(self, *, by: str) -> str:
        """Record the spec's hash; from now on the file is read-only to the agent.

        Args:
            by: Who wrote the spec: ``agent`` or ``user``.

        Returns:
            The hash, which the gate compares with the file on every verdict.
        """
        digest = sha256(self.spec_path.read_bytes())
        self.update(spec={"sha256": digest, "by": by, "frozen_at": _now()})
        return digest

    def paper(self) -> Paper:
        """The extraction made when the pack was created."""
        return Paper.from_dict(
            json.loads(self.sections_path.read_text(encoding="utf-8"))
        )

    def new_run_dir(self, phase: str) -> Path:
        """A fresh ``.paperharness/runs/<stamp>-<phase>/`` for one agent session."""
        directory = _fresh_dir(self.runs_dir, f"{run_stamp()}-{phase}")
        directory.mkdir(parents=True)
        return directory

    @property
    def status(self) -> str:
        """Where the task stands; one of :data:`STATUSES`."""
        if decision := self.meta.get("decision"):
            return "accepted" if decision["choice"] == "accept" else "rejected"
        if result := self.meta.get("result"):
            return result["status"]
        return "spec_ready" if self.spec_frozen else "new"

    def update(self, **fields: Any) -> None:
        """Set top-level metadata fields and write ``pack.json``."""
        self.meta.update(fields)
        self.save()

    def save(self) -> None:
        """Write ``pack.json``. Its first write makes the directory a pack."""
        write_json_atomic(self.meta_path, self.meta)

    # ------------------------------------------------------------------
    # Creation
    # ------------------------------------------------------------------

    @staticmethod
    def is_pack(root: Path) -> bool:
        """Whether ``root`` holds a pack; ``pack.json`` marks one."""
        return (root / META_NAME).is_file()

    @classmethod
    def open(cls, root: Path) -> Pack:
        """Open an existing pack."""
        meta_path = root / META_NAME
        if not meta_path.is_file():
            raise FileNotFoundError(f"not a PaperHarness pack (missing {meta_path})")
        return cls(root, json.loads(meta_path.read_text(encoding="utf-8")))

    @classmethod
    def create(
        cls, root: Path, *, inputs: dict[str, Any], options: FigureOptions
    ) -> Pack:
        """Lay out a new pack; the caller fills ``input/`` and ``extracted/``, then saves.

        ``pack.json`` is written by the first :meth:`save`, so a creation that
        fails halfway leaves a directory that is not a pack and can be reused.

        Raises:
            FileExistsError: If ``root`` already holds a pack.
        """
        if cls.is_pack(root):
            raise FileExistsError(f"already a pack: {root}")
        meta = {
            "paperharness": __version__,
            "created_at": _now(),
            "inputs": inputs,
            "options": asdict(options),
            # Filled as the run moves on: the frozen spec's hash, the quick
            # version, one summary per agent session, the delivered result,
            # and the user's decision.
            "spec": None,
            "draft": None,
            "sessions": [],
            "result": None,
            "decision": None,
        }
        pack = cls(root, meta)
        for directory in (
            pack.input_dir,
            pack.extracted_dir,
            pack.assets_dir,
            pack.notes_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)
        return pack


def new_pack_dir(parent: Path, name: str) -> Path:
    """A fresh ``<YYYYMMDD>-<slug>`` directory under ``parent``.

    The slug keeps ASCII letters, digits, and dashes.
    """
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:48].strip("-")
    return _fresh_dir(parent, f"{time.strftime('%Y%m%d')}-{slug or 'figure'}")


def _fresh_dir(parent: Path, base: str) -> Path:
    """``parent / base``, with a numeric suffix if that already exists."""
    candidate, index = parent / base, 2
    while candidate.exists():
        candidate, index = parent / f"{base}-{index}", index + 1
    return candidate


def _now() -> str:
    """Local time with UTC offset (ISO 8601), as stored in ``pack.json``."""
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")
