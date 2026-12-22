"""The image-model clients: sizes, endpoints, settings, and failures, over a mock transport."""

from __future__ import annotations

import base64
import io
import json
import re

import httpx
import pytest

from figo.imagegen import (
    ON_CANVAS,
    ImageModel,
    ImageSettings,
    gemini_aspect,
    generate_image,
    openai_size,
)
from tests.unit_tests.helpers import make_png

PNG = make_png(4, 2, (200, 100, 50))
OPENAI = ImageModel(
    api="openai", model="m", base_url="https://images.example/v1", quality="low",
    api_key="sk-secret",
)  # fmt: skip
GEMINI = ImageModel(
    api="gemini", model="gemini-3-pro-image",
    base_url="https://gemini.example/v1beta", api_key="g-secret", size="4K",
)  # fmt: skip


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


def test_openai_sizes_follow_the_aspect_ratio_within_the_api_rules() -> None:
    for size in ("1K", "2K", "4K"):
        for ratio in (1 / 3, 0.5, 1.0, 1.5, 2.5, 3.0, 5.0):
            width, height = openai_size(ratio, size)
            assert width % 16 == 0 and height % 16 == 0
            assert (
                max(width, height) <= 3 * min(width, height)
                and max(width, height) <= 3840
            )
            assert 655_360 <= width * height <= 8_294_400
            assert abs(width / height / min(max(ratio, 1 / 3), 3) - 1) < 0.02
    assert openai_size(1.0, "1K") == (1024, 1024)
    assert openai_size(1.0) == openai_size(1.0, "2K") == (2048, 2048)
    assert openai_size(3.0, "4K") == (3840, 1280)


def test_gemini_takes_the_closest_ratio_tier() -> None:
    assert gemini_aspect(1.0) == "1:1"
    assert gemini_aspect(2.5) == "21:9"
    assert gemini_aspect(1.7) == "16:9"
    assert gemini_aspect(0.6) == "9:16"


def _field(request: httpx.Request, name: str) -> str:
    """One text field of a multipart request."""
    match = re.search(
        rb'name="' + name.encode() + rb'"\r\n\r\n(.*?)\r\n--',
        request.content,
        re.DOTALL,
    )
    assert match, name
    return match.group(1).decode()


def test_a_prompt_alone_is_drawn_on_a_blank_canvas() -> None:
    from PIL import Image

    requests: list[httpx.Request] = []
    result = generate_image(
        "a diagram", aspect_ratio=2.5, model=OPENAI, transport=_transport(requests)
    )
    assert result.png == PNG and result.error is None
    request = requests[0]
    # Sent as an edit of a white canvas of the candidate's size (see blank_canvas).
    assert request.url == "https://images.example/v1/images/edits"
    assert request.headers["authorization"] == "Bearer sk-secret"
    assert _field(request, "prompt") == f"{ON_CANVAS}\n\na diagram"
    assert (
        _field(request, "size") == "3232x1296" and _field(request, "quality") == "low"
    )
    canvas = re.search(rb"\x89PNG.*?IEND\xaeB`\x82", request.content, re.DOTALL)
    assert canvas
    with Image.open(io.BytesIO(canvas.group(0))) as image:
        assert image.size == openai_size(2.5, "2K") and image.getpixel((5, 5)) == (
            255,
            255,
            255,
        )
    # The provenance keeps the prompt as given, and never the key.
    assert result.provenance["prompt"] == "a diagram" and result.provenance["canvas"]
    assert "sk-secret" not in json.dumps(result.provenance) + repr(OPENAI)


def test_input_images_use_the_edits_endpoint_as_multipart() -> None:
    requests: list[httpx.Request] = []
    result = generate_image(
        "redraw cleanly",
        aspect_ratio=1.0,
        model=OPENAI,
        images=[("sketch.png", PNG)],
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
        "x", aspect_ratio=1, model=OPENAI, transport=_transport(requests, body=body)
    )
    assert result.png == PNG
    assert "authorization" not in requests[1].headers
    assert "sig=abc" not in json.dumps(result.provenance)


def test_gemini_sends_the_ratio_tier_and_input_images_and_reads_inline_data() -> None:
    from PIL import Image

    # Gemini may answer in JPEG; the client hands back PNG.
    buffer = io.BytesIO()
    Image.new("RGB", (8, 4), (10, 20, 30)).save(buffer, format="JPEG")
    answer = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {"text": "here"},
                        {
                            "inlineData": {
                                "mimeType": "image/jpeg",
                                "data": base64.b64encode(buffer.getvalue()).decode(),
                            }
                        },
                    ]
                }
            }
        ],
        "usageMetadata": {"totalTokenCount": 9},
    }
    requests: list[httpx.Request] = []
    result = generate_image(
        "a diagram",
        aspect_ratio=2.5,
        model=GEMINI,
        images=[("sketch.png", PNG)],
        transport=_transport(requests, body=answer),
    )
    assert result.png is not None and result.png.startswith(b"\x89PNG")
    request = requests[0]
    assert request.url == (
        "https://gemini.example/v1beta/models/gemini-3-pro-image:generateContent"
    )
    assert request.headers["x-goog-api-key"] == "g-secret"
    body = json.loads(request.content)
    assert body["generationConfig"]["imageConfig"] == {
        "aspectRatio": "21:9",
        "imageSize": "4K",
    }
    parts = body["contents"][0]["parts"]
    assert parts[0] == {"text": "a diagram"} and "inline_data" in parts[1]
    assert result.provenance["aspect_ratio"] == "21:9"
    assert "g-secret" not in json.dumps(result.provenance)
    refused = generate_image(
        "x",
        aspect_ratio=1,
        model=GEMINI,
        transport=_transport([], body={"candidates": [{"finishReason": "SAFETY"}]}),
    )
    assert refused.png is None and "SAFETY" in str(refused.error)


def test_failures_come_back_in_the_result() -> None:
    error = generate_image(
        "x",
        aspect_ratio=1,
        model=OPENAI,
        transport=_transport([], status=400, body={"error": "bad size"}),
    )
    assert error.png is None and str(error.error).startswith("HTTP 400")
    assert error.provenance["size"] == "2048x2048"  # recorded even when it fails
    empty = generate_image(
        "x", aspect_ratio=1, model=OPENAI, transport=_transport([], body={"data": [{}]})
    )
    assert empty.png is None and "no image" in str(empty.error)

    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("offline")

    offline = generate_image(
        "x", aspect_ratio=1, model=OPENAI, transport=httpx.MockTransport(refuse)
    )
    assert offline.png is None and "ConnectError" in str(offline.error)


def test_settings_list_the_models_and_refuse_what_cannot_run() -> None:
    table = {
        "image": {
            "directions": 2,
            "models": [
                {
                    "api": "openai",
                    "base_url": "https://x/v1/",
                    "model": "a",
                    "api_key": "k1",
                },
                {"base_url": "https://g/v1beta", "model": "b", "key_env": "MY_KEY"},
            ],
        }
    }
    settings = ImageSettings.from_config(table, environ={"MY_KEY": "k2"})
    # An entry that names no api is Gemini, the default image model.
    assert [m.api for m in settings.models] == ["openai", "gemini"]
    assert settings.models[0].base_url == "https://x/v1"
    assert settings.models[1].api_key == "k2" and settings.candidates == 4
    assert settings.models[0].size == "2K"
    table["image"]["models"][0]["size"] = "8K"
    with pytest.raises(ValueError, match="size must be one of"):
        ImageSettings.from_config(table, environ={"MY_KEY": "k2"})
    table["image"]["models"][0]["size"] = "1k"
    assert (
        ImageSettings.from_config(table, environ={"MY_KEY": "k2"}).models[0].size
        == "1K"
    )
    with pytest.raises(ValueError, match="no image model"):
        ImageSettings.from_config({}, environ={})
    # A model and a key are enough: the endpoint defaults to the API's own.
    bare = {"image": {"models": [{"model": "b", "api_key": "k"}]}}
    assert ImageSettings.from_config(bare, environ={}).models[0].base_url == (
        "https://generativelanguage.googleapis.com/v1beta"
    )
    bare["image"]["models"][0]["api"] = "openai"
    assert ImageSettings.from_config(bare, environ={}).models[0].base_url == (
        "https://api.openai.com/v1"
    )
    with pytest.raises(ValueError, match="no key"):
        ImageSettings.from_config(table, environ={})
    table["image"]["directions"] = 4
    with pytest.raises(ValueError, match="at most 6"):
        ImageSettings.from_config(table, environ={"MY_KEY": "k2"})


def test_the_system_prompt_goes_where_each_api_takes_it() -> None:
    requests: list[httpx.Request] = []
    generate_image(
        "draw it",
        aspect_ratio=1,
        model=OPENAI,
        system="RULES",
        transport=_transport(requests),
    )
    assert _field(requests[0], "prompt") == f"RULES\n\n{ON_CANVAS}\n\ndraw it"
    answer = {
        "candidates": [
            {
                "content": {
                    "parts": [{"inlineData": {"data": base64.b64encode(PNG).decode()}}]
                }
            }
        ]
    }
    requests.clear()
    result = generate_image(
        "draw it",
        aspect_ratio=1,
        model=GEMINI,
        system="RULES",
        transport=_transport(requests, body=answer),
    )
    body = json.loads(requests[0].content)
    assert body["systemInstruction"] == {"parts": [{"text": "RULES"}]}
    assert body["contents"][0]["parts"][0] == {"text": "draw it"}
    assert (
        result.provenance["prompt"] == "draw it" and result.provenance["system"] is True
    )


def test_the_aspect_ratios_are_those_the_models_draw() -> None:
    gemini = {"api": "gemini", "base_url": "https://g", "model": "b", "api_key": "k"}
    openai = {"api": "openai", "base_url": "https://x", "model": "a", "api_key": "k"}
    # gpt-image alone draws any ratio up to 3:1; Gemini only its tiers.
    alone = ImageSettings.from_config({"image": {"models": [openai]}}, {})
    assert alone.aspect_problem(3.0) is None and alone.aspect_problem(4.0)
    settings = ImageSettings.from_config({"image": {"models": [gemini]}}, {})
    assert "21:9" in settings.aspects and settings.resolve_aspect(None) is None
    assert settings.aspect_problem(2.33) is None
    assert "21:9" in (settings.aspect_problem(3.0) or "")
    chosen = {"models": [gemini], "aspects": ["16:9", "21:9"], "aspect": "21:9"}
    settings = ImageSettings.from_config({"image": chosen}, {})
    assert settings.aspects == ("16:9", "21:9")
    assert settings.resolve_aspect(None) == pytest.approx(21 / 9)
    assert settings.resolve_aspect(16 / 9) == pytest.approx(16 / 9)
    with pytest.raises(ValueError, match="choose one of 16:9, 21:9"):
        settings.resolve_aspect(1.0)
    for bad, message in (
        ({"aspects": ["3:1"]}, "Gemini cannot draw 3:1"),
        ({"aspects": ["wide"]}, "not an aspect ratio"),
        ({"aspect": "1:1", "aspects": ["21:9"]}, "is not in aspects"),
    ):
        with pytest.raises(ValueError, match=message):
            ImageSettings.from_config({"image": {"models": [gemini], **bad}}, {})


def test_ratios_are_read_in_every_usual_form(isolated_home) -> None:
    from figo.imagegen import parse_ratio
    from figo.utils.config import load_config

    for text in ("21:9", "21/9", "2100x900", "21×9", " 21 : 9 "):
        assert parse_ratio(text) == pytest.approx(21 / 9), text
    assert parse_ratio("2.4") == 2.4
    for bad in ("wide", "16:0", "1.2.3:1", ""):
        with pytest.raises(ValueError, match="not an aspect ratio"):
            parse_ratio(bad)
    # config.toml is parsed once per version of the file, and every caller
    # gets its own copy.
    path = isolated_home / "config.toml"
    first = load_config()
    first["image"]["directions"] = 9
    assert load_config()["image"]["directions"] == 1
    path.write_text(path.read_text(encoding="utf-8") + '\n[extra]\nnote = "x"\n')
    assert load_config()["extra"]["note"] == "x"


def test_a_fallback_names_only_its_relay_and_inherits_the_rest() -> None:
    table = {
        "image": {
            "models": [
                {
                    "base_url": "https://main/v1beta",
                    "model": "gemini-3-pro-image-preview",
                    "size": "2K",
                    "api_key": "k1",
                }
            ],
            "fallbacks": [{"base_url": "https://other/v1beta/", "key_env": "OTHER"}],
        }
    }
    settings = ImageSettings.from_config(table, environ={"OTHER": "k2"})
    (main,) = settings.models
    (other,) = settings.fallbacks
    assert (other.api, other.model, other.size) == (main.api, main.model, main.size)
    assert other.base_url == "https://other/v1beta" and other.api_key == "k2"
    assert settings.endpoints(main) == [main, other]
    assert settings.candidates == 1  # a fallback draws no candidate of its own
    with pytest.raises(ValueError, match=r"\[\[image.fallbacks\]\] #1: no key"):
        ImageSettings.from_config(table, environ={})


def test_a_disabled_model_stays_configured_but_draws_nothing() -> None:
    models: list[dict[str, str | bool]] = [
        {"base_url": "https://g/v1beta", "model": "a", "api_key": "k1"},
        {"api": "openai", "base_url": "https://o/v1", "model": "b", "api_key": "k2"},
    ]
    table = {
        "image": {
            "models": models,
            "fallbacks": [{"base_url": "https://r", "api_key": "k3"}],
        }
    }
    models[0]["enabled"] = False
    settings = ImageSettings.from_config(table, environ={})
    assert [m.model for m in settings.models] == ["b"]
    # A fallback inherits from the first model that draws.
    assert settings.fallbacks[0].api == "openai" and settings.fallbacks[0].model == "b"
    # An error names the entry by its place in the file.
    del models[1]["api_key"]
    with pytest.raises(ValueError, match=r"\[\[image.models\]\] #2: no key"):
        ImageSettings.from_config(table, environ={})
    models[1]["enabled"] = False
    with pytest.raises(ValueError, match="enabled = false"):
        ImageSettings.from_config(table, environ={})
