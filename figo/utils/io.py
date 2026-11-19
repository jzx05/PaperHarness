"""JSON reads, and atomic file writes: write a sibling temporary file, then rename over the target.

A reader sees the old file or the new one, never a partial write. The
temporary file sits in the target's directory because a rename is atomic only
within one volume; ``os.replace`` (unlike ``os.rename``) also overwrites an
existing target on Windows. On Windows the replace fails with
``PermissionError`` while another handle has the target open, and the target
keeps its old content. The temporary name is fixed per target, so callers must
serialize concurrent writes to the same path.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


def write_bytes_atomic(path: Path, data: bytes) -> Path:
    """Write ``data`` to ``path`` atomically and return ``path``."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    try:
        temporary.write_bytes(data)
        os.replace(temporary, path)
    finally:
        # Only does something on failure; the target is then left untouched.
        temporary.unlink(missing_ok=True)
    return path


def write_text_atomic(path: Path, text: str) -> Path:
    """Write UTF-8 ``text`` to ``path`` atomically and return ``path``."""
    return write_bytes_atomic(path, text.encode("utf-8"))


def write_json_atomic(path: Path, value: Any) -> Path:
    """Write ``value`` as indented UTF-8 JSON atomically and return ``path``."""
    text = json.dumps(value, indent=2, ensure_ascii=False, default=str) + "\n"
    return write_text_atomic(path, text)


def read_json(path: Path) -> Any:
    """Read a UTF-8 JSON file, the counterpart of :func:`write_json_atomic`."""
    return json.loads(path.read_text(encoding="utf-8"))
