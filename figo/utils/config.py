"""User-level locations, the user's ``config.toml``, and run stamps."""

from __future__ import annotations

import copy
import os
import time
import tomllib
from pathlib import Path
from typing import Any

#: The source checkout this package runs from (an editable install).
CHECKOUT = Path(__file__).resolve().parents[2]


def home_dir() -> Path:
    """Root of the user's Figo data: packs, preferences, styles, dev set.

    The data lives in the checkout, next to the code, in directories git
    ignores (see ``.gitignore``). ``FIGO_HOME`` overrides it, for
    example to keep the data on another drive.
    """
    env = os.environ.get("FIGO_HOME")
    return Path(env).expanduser().resolve() if env else CHECKOUT


#: The task folders under ``packs/``; old packs stay directly in ``packs/``.
PACK_KINDS = ("paper", "edit", "poster")


def packs_dir(kind: str | None = None) -> Path:
    """Directory that holds packs, by task kind (``paper``, ``edit``, ``poster``).

    New packs go in ``packs/<kind>/``; ``kind=None`` is the root, which still
    opens packs made before the task folders existed.
    """
    root = home_dir() / "packs"
    if kind is None:
        return root
    if kind not in PACK_KINDS:
        raise ValueError(f"unknown pack kind {kind!r}; choose from {PACK_KINDS}")
    return root / kind


def memory_dir() -> Path:
    """Verified execution memory (``figo/memory/``): committed with the checkout."""
    return home_dir() / "memory"


def cache_dir() -> Path:
    """Downloads kept between runs, such as arXiv papers (``docs/design.md`` §16)."""
    return home_dir() / "cache"


def run_stamp() -> str:
    """Sortable local timestamp such as ``20261110-213000``."""
    return time.strftime("%Y%m%d-%H%M%S")


#: The last parsed ``config.toml`` and the ``(path, mtime_ns, size)`` it was read at.
_CACHE: dict[str, Any] = {}


def load_config() -> dict[str, Any]:
    """The user's ``<home>/config.toml`` (``docs/design.md`` §16); empty if absent.

    Raises:
        ValueError: If the file is not valid TOML.
    """
    path = home_dir() / "config.toml"
    if not path.is_file():
        return {}
    # Parsed once per version of the file: a long-lived process reads it for
    # every task and still sees an edit at once. Callers get a copy to change freely.
    stat = path.stat()
    stamp = (path, stat.st_mtime_ns, stat.st_size)
    if _CACHE.get("stamp") != stamp:
        try:
            parsed = tomllib.loads(path.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as exc:
            raise ValueError(f"{path} is not valid TOML: {exc}") from exc
        _CACHE.update(stamp=stamp, config=parsed)
    return copy.deepcopy(_CACHE["config"])


def get_font_set_name(config: dict[str, Any] | None = None) -> str | None:
    """The font set named in the ``[font]`` table of ``config.toml`` (``set = "..."``).

    Returns:
        The set's name, or ``None`` if the config does not name one.
    """
    if config is None:
        config = load_config()
    return config.get("font", {}).get("set")
