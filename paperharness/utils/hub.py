"""Pinned files from Hugging Face datasets, downloaded once and checked by hash.

A file is named by its dataset, commit, and path, and checked by its
SHA-256, so every run reads exactly the same bytes. It downloads from
``HF_ENDPOINT`` (Hugging Face's own variable, e.g. a mirror), else
huggingface.co, and is kept under ``<home>/cache/hub/``.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import NamedTuple

import httpx

from paperharness.utils.config import home_dir
from paperharness.utils.io import write_bytes_atomic


class Pinned(NamedTuple):
    dataset: str
    revision: str
    name: str
    sha256: str


def hub_file(pinned: Pinned, transport: httpx.BaseTransport | None = None) -> bytes:
    """The pinned file, from the cache or the Hub.

    Raises:
        RuntimeError: If it cannot be downloaded intact.
    """
    dataset, revision, name, digest = pinned
    cache = home_dir() / "cache" / "hub" / f"{digest[:16]}-{Path(name).name}"
    if cache.is_file() and _sha256(cache.read_bytes()) == digest:
        return cache.read_bytes()
    endpoint = os.environ.get("HF_ENDPOINT", "https://huggingface.co").rstrip("/")
    url = f"{endpoint}/datasets/{dataset}/resolve/{revision}/{name}"
    try:
        with httpx.Client(
            timeout=600, transport=transport, follow_redirects=True
        ) as client:
            response = client.get(url)
            response.raise_for_status()
    except httpx.HTTPError as exc:
        raise RuntimeError(
            f"cannot download {url}: {exc}; set HF_ENDPOINT to a mirror"
        ) from exc
    if _sha256(response.content) != digest:
        raise RuntimeError(f"{url} does not match the pinned file")
    write_bytes_atomic(cache, response.content)
    return response.content


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
