"""The image-model client: sizes, endpoints, settings, and failures, over a mock transport."""

from __future__ import annotations

import base64
import json

import httpx

from paperharness.imagegen import ImageSettings, closest_size, generate_image

PNG = b"\x89PNG\r\n\x1a\n" + b"pixels"
SETTINGS = ImageSettings(
    base_url="https://images.example/v1", model="m", quality="low", api_key="sk-secret"
)


def _transport(
    requests: list[httpx.Request], status: int = 200, body: dict | None = None
) -> httpx.MockTransport:
    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.url.host == "files.example":
            return httpx.Response(200, content=PNG)
        payload = (
            body
            if body is not None
            else {"data": [{"b64_json": base64.b64encode(PNG).decode()}]}
        )
        return httpx.Response(status, json=payload)

    return httpx.MockTransport(handle)


def test_the_closest_supported_size_is_chosen() -> None:
    assert closest_size(1.0) == (1024, 1024)
    assert closest_size(3.0) == (1536, 1024)
    assert closest_size(0.4) == (1024, 1536)


def test_a_prompt_alone_uses_the_generations_endpoint() -> None:
    requests: list[httpx.Request] = []
    result = generate_image(
        "a diagram", aspect_ratio=2.4, settings=SETTINGS, transport=_transport(requests)
    )
    assert result.png == PNG and result.error is None
    request = requests[0]
    assert request.url == "https://images.example/v1/images/generations"
    assert request.headers["authorization"] == "Bearer sk-secret"
    assert json.loads(request.content) == {
        "model": "m",
        "prompt": "a diagram",
        "size": "1536x1024",
        "quality": "low",
        "n": 1,
    }
    # The key travels only in the header; the provenance is stored in the pack.
    assert "sk-secret" not in json.dumps(result.provenance) + repr(SETTINGS)


def test_input_images_use_the_edits_endpoint_as_multipart() -> None:
    requests: list[httpx.Request] = []
    result = generate_image(
        "redraw cleanly",
        aspect_ratio=1.0,
        images=[("sketch.png", PNG)],
        settings=SETTINGS,
        transport=_transport(requests),
    )
    assert result.png == PNG and result.provenance["endpoint"] == "edits"
    request = requests[0]
    assert request.url.path.endswith("/images/edits")
    assert request.headers["content-type"].startswith("multipart/form-data")
    assert b'name="image"; filename="sketch.png"' in request.content


def test_an_image_link_is_downloaded_without_the_key() -> None:
    requests: list[httpx.Request] = []
    body = {"data": [{"url": "https://files.example/signed/image.png?sig=abc"}]}
    result = generate_image(
        "x",
        aspect_ratio=1,
        settings=SETTINGS,
        transport=_transport(requests, body=body),
    )
    assert result.png == PNG
    assert "authorization" not in requests[1].headers
    assert "sig=abc" not in json.dumps(result.provenance)


def test_failures_come_back_in_the_result() -> None:
    error = generate_image(
        "x",
        aspect_ratio=1,
        settings=SETTINGS,
        transport=_transport([], status=400, body={"error": "bad size"}),
    )
    assert error.png is None and error.error.startswith("HTTP 400")
    empty = generate_image(
        "x",
        aspect_ratio=1,
        settings=SETTINGS,
        transport=_transport([], body={"data": [{}]}),
    )
    assert empty.png is None and "no PNG" in empty.error

    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("offline")

    offline = generate_image(
        "x", aspect_ratio=1, settings=SETTINGS, transport=httpx.MockTransport(refuse)
    )
    assert offline.png is None and "ConnectError" in offline.error
    keyless = ImageSettings(base_url="https://images.example/v1")
    missing = generate_image(
        "x", aspect_ratio=1, settings=keyless, transport=_transport([])
    )
    assert missing.png is None and "API key" in missing.error


def test_settings_come_from_the_config_table_and_the_environment() -> None:
    table = {
        "image": {
            "base_url": "https://x/v1/",
            "quality": "medium",
            "api_key": "from-config",
        }
    }
    settings = ImageSettings.from_config(table, environ={})
    assert settings.base_url == "https://x/v1" and settings.quality == "medium"
    assert settings.model == "gpt-image-2.5" and settings.api_key == "from-config"
    override = ImageSettings.from_config(
        table, environ={"PAPERHARNESS_IMAGE_API_KEY": "from-env"}
    )
    assert override.api_key == "from-env"
    assert ImageSettings.from_config({}, environ={}).api_key is None
