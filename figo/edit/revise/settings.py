"""The image models of the revise stage: ``[[edit.models]]`` in ``config.toml``.

Only gpt-image takes an image to edit at a given size, so every entry is ``api = "openai"`` (the
default here). Entries with ``enabled = false`` stay configured; ``figo
editer use`` switches between them. The candidates of one round are drawn by
the enabled models in turn.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from figo.imagegen import ImageModel, parse_model
from figo.utils.config import load_config

TABLE = "edit.models"


@dataclass
class EditSettings:
    models: list[ImageModel] = field(default_factory=list)

    @classmethod
    def from_config(
        cls,
        config: Mapping[str, Any] | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> EditSettings:
        """Settings from the ``[edit]`` table.

        Raises:
            ValueError: If no entry is configured or enabled, an entry lacks a
                field or a key, or names an API other than gpt-image's.
        """
        table = (load_config() if config is None else config).get("edit", {})
        environ = os.environ if environ is None else environ
        entries = list(enumerate(table.get("models") or []))
        if not entries:
            raise ValueError(
                "no edit model configured: add an [[edit.models]] table to "
                "config.toml (base_url, model, api_key of a gpt-image model); "
                "see docs/edit.md"
            )
        enabled = [(i, e) for i, e in entries if e.get("enabled", True)]
        if not enabled:
            raise ValueError(
                "every [[edit.models]] entry has enabled = false; "
                "choose one with `figo editer use`"
            )
        models = [
            parse_model({"api": "openai", **e}, i, environ, table=TABLE)
            for i, e in enabled
        ]
        if other := [m.model for m in models if m.api != "openai"]:
            raise ValueError(
                f'[[{TABLE}]]: only gpt-image (api = "openai") edits images; '
                f"{', '.join(other)} cannot"
            )
        return cls(models)
