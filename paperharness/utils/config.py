"""User-level locations, the user's ``config.toml``, and run stamps."""

from __future__ import annotations

import os
import time
import tomllib
from pathlib import Path
from typing import Any

#: The source checkout this package runs from (an editable install).
CHECKOUT = Path(__file__).resolve().parents[2]


def home_dir() -> Path:
    """Root of the user's PaperHarness data: packs, preferences, styles, dev set.

    The data lives in the checkout, next to the code, in directories git
    ignores (see ``.gitignore``). ``PAPERHARNESS_HOME`` overrides it, for
    example to keep the data on another drive.
    """
    env = os.environ.get("PAPERHARNESS_HOME")
    return Path(env).expanduser().resolve() if env else CHECKOUT


def packs_dir() -> Path:
    """Directory that holds one pack per task."""
    return home_dir() / "packs"


def run_stamp() -> str:
    """Sortable local timestamp such as ``20261110-213000``."""
    return time.strftime("%Y%m%d-%H%M%S")


def load_config() -> dict[str, Any]:
    """The user's ``<home>/config.toml`` (``docs/design.md`` §16); empty if absent.

    Raises:
        ValueError: If the file is not valid TOML.
    """
    path = home_dir() / "config.toml"
    if not path.is_file():
        return {}
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise ValueError(f"{path} is not valid TOML: {exc}") from exc


def get_font_set_name(config: dict[str, Any] | None = None) -> str | None:
    """The font set named in the ``[font]`` table of ``config.toml`` (``set = "..."``).

    Returns:
        The set's name, or ``None`` if the config does not name one.
    """
    if config is None:
        config = load_config()
    return config.get("font", {}).get("set")

