"""The image model behind the quick version: gpt-image-2.5 through an OpenAI-compatible images API.

``generations`` draws from a prompt alone; ``edits`` also takes input images,
which is how the sketch reaches the model. A request takes up to a few minutes
and costs money, so callers make one attempt and record the outcome either
way. Tests pass a mock transport and never reach the network.

Settings come from the ``[image]`` table of the user's ``config.toml``
(``base_url``, ``model``, ``quality``, ``api_key``; ``docs/design.md`` §16).
``PAPERHARNESS_IMAGE_API_KEY`` overrides the key. The key travels only in the
``Authorization`` header and is never logged or stored with results.
"""

from __future__ import annotations

import base64
import math
import os
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

import httpx

from paperharness.utils.config import load_config
from paperharness.utils.logging import get_logger

logger = get_logger("imagegen")

BASE_URL = "https://api.openai.com/v1"
MODEL = "gpt-image-2.5"
KEY_ENV = "PAPERHARNESS_IMAGE_API_KEY"
#: Output sizes every gpt-image-2 endpoint accepts, as (width, height).
SIZES = ((1024, 1024), (1536, 1024), (1024, 1536))
#: A high-quality image can take minutes; the client waits this long.
TIMEOUT_S = 300.0
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


@dataclass
class ImageSettings:
    base_url: str = BASE_URL
    model: str = MODEL
    #: ``low``, ``medium``, or ``high``.
    quality: str = "high"
    #: Kept out of ``repr`` so that printing the settings never shows it.
    api_key: str | None = field(default=None, repr=False)

    @classmethod
    def from_config(
        cls,
        config: Mapping[str, Any] | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> ImageSettings:
        """Settings from the ``[image]`` table of ``config.toml`` over the defaults."""
        table = (load_config() if config is None else config).get("image", {})
        environ = os.environ if environ is None else environ
        key = environ.get(KEY_ENV, "").strip() or str(table.get("api_key", "")).strip()
        return cls(
            base_url=str(table.get("base_url", BASE_URL)).rstrip("/"),
            model=str(table.get("model", MODEL)),
            quality=str(table.get("quality", "high")),
            api_key=key or None,
        )


@dataclass
class ImageResult:
    """One generated image, or why there is none, with its provenance."""

    png: bytes | None
    #: What was asked and what came back: model, endpoint, size, quality,
    #: prompt, input images, time, usage, and any error.
    provenance: dict[str, Any] = field(default_factory=dict)

    @property
    def error(self) -> str | None:
        return self.provenance.get("error")


def closest_size(aspect_ratio: float) -> tuple[int, int]:
    """The supported size whose aspect ratio is closest on a log scale."""
    return min(SIZES, key=lambda size: abs(math.log(size[0] / size[1] / aspect_ratio)))


def generate_image(
    prompt: str,
    *,
    aspect_ratio: float,
    images: Sequence[tuple[str, bytes]] = (),
    settings: ImageSettings | None = None,
    transport: httpx.BaseTransport | None = None,
) -> ImageResult:
    """Generate one image; failures come back in the result, never raised.

    Args:
        prompt: The full prompt.
        aspect_ratio: Wanted width / height; the closest supported size is used.
        images: Input images as ``(file name, PNG bytes)``; with any, the
            ``edits`` endpoint is used.
        settings: Endpoint, model, quality, and key; defaults to ``config.toml``.
        transport: HTTP transport, for tests.
    """
    settings = settings or ImageSettings.from_config()
    width, height = closest_size(aspect_ratio)
    endpoint = "edits" if images else "generations"
    provenance: dict[str, Any] = {
        "model": settings.model,
        "endpoint": endpoint,
        "size": f"{width}x{height}",
        "quality": settings.quality,
        "prompt": prompt,
        "input_images": [name for name, _ in images],
    }
    if not settings.api_key:
        provenance["error"] = (
            f"no image API key: set api_key in the [image] table of config.toml or {KEY_ENV}"
        )
        return ImageResult(None, provenance)
    fields = {
        "model": settings.model,
        "prompt": prompt,
        "size": f"{width}x{height}",
        "quality": settings.quality,
        "n": 1,
    }
    url = f"{settings.base_url}/images/{endpoint}"
    started = time.perf_counter()
    try:
        with httpx.Client(
            timeout=TIMEOUT_S,
            transport=transport,
            headers={"Authorization": f"Bearer {settings.api_key}"},
        ) as client:
            if images:
                # The edits endpoint is multipart; ``image`` repeats once per input.
                response = client.post(
                    url,
                    data={name: str(value) for name, value in fields.items()},
                    files=[
                        ("image", (name, data, "image/png")) for name, data in images
                    ],
                )
            else:
                response = client.post(url, json=fields)
            if response.status_code != 200:
                provenance["elapsed_s"] = round(time.perf_counter() - started, 1)
                provenance["error"] = (
                    f"HTTP {response.status_code}: {response.text[:500]}"
                )
                return ImageResult(None, provenance)
            body = response.json()
            item = (body.get("data") or [{}])[0]
            if item.get("b64_json"):
                png = base64.b64decode(item["b64_json"])
            elif item.get("url"):
                # Some relays return a link instead of the image itself. It is
                # fetched without the key, which belongs to the API alone, and
                # not kept in the provenance because it may be signed.
                with httpx.Client(timeout=TIMEOUT_S, transport=transport) as plain:
                    png = plain.get(item["url"]).content
            else:
                png = b""
        provenance["elapsed_s"] = round(time.perf_counter() - started, 1)
        provenance.update(
            usage=body.get("usage"), revised_prompt=item.get("revised_prompt")
        )
    except (httpx.HTTPError, ValueError) as exc:
        provenance["elapsed_s"] = round(time.perf_counter() - started, 1)
        provenance["error"] = f"{type(exc).__name__}: {exc}"
        return ImageResult(None, provenance)
    if not png.startswith(PNG_MAGIC):
        provenance["error"] = "the response holds no PNG image"
        return ImageResult(None, provenance)
    logger.info(
        "%s image %s in %.0f s",
        settings.model,
        provenance["size"],
        provenance["elapsed_s"],
    )
    return ImageResult(png, provenance)
