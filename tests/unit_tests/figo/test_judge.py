"""The judge: its configuration and both routes, over a mock transport."""

from __future__ import annotations

import io
import json

import httpx
import pytest
from PIL import Image

from figo import judge as judge_module
from figo.judge import Judge, mime_type


def _png() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (20, 10), "white").save(buffer, format="PNG")
    return buffer.getvalue()


def _consult(judge: Judge, handler, monkeypatch) -> str:
    """``judge.consult`` with its client routed to ``handler``."""
    real = httpx.Client

    def client(**kwargs):
        return real(transport=httpx.MockTransport(handler), **kwargs)

    monkeypatch.setattr(judge_module.httpx, "Client", client)
    return judge.consult("Which layout?", {"a.png": _png()})


def test_the_judge_comes_from_the_config() -> None:
    config = {"judges": [
        {"api": "openai", "base_url": "https://a/v1/", "model": "first", "api_key": "k1"},
        {"api": "gemini", "base_url": "https://b", "model": "second", "key_env": "JUDGE_KEY"},
    ]}  # fmt: skip
    first = Judge.from_config(config=config, environ={})
    assert (first.model, first.base_url) == ("first", "https://a/v1")
    assert "k1" not in repr(first)
    assert Judge.from_config("second", config, {"JUDGE_KEY": "k2"}).api_key == "k2"
    with pytest.raises(ValueError, match="no key"):
        Judge.from_config("second", config, {})
    with pytest.raises(ValueError, match="no judge configured"):
        Judge.from_config(config={}, environ={})
    # The key from before evaluation left the product is named, not ignored.
    with pytest.raises(ValueError, match=r"rename the \[\[eval\.judges\]\]"):
        Judge.from_config(config={"eval": config}, environ={})


def test_the_openai_route_sends_each_file_after_its_name(monkeypatch) -> None:
    def openai(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/chat/completions"
        assert request.headers["Authorization"] == "Bearer k"
        content = json.loads(request.content)["messages"][1]["content"]
        assert [part["type"] for part in content] == ["text", "text", "image_url"]
        assert content[1]["text"] == "File a.png:"
        assert content[2]["image_url"]["url"].startswith("data:image/png;base64,")
        return httpx.Response(200, json={"choices": [{"message": {"content": "rows"}}]})

    judge = Judge("openai", "m", "https://relay/v1", "k")
    assert _consult(judge, openai, monkeypatch) == "rows"


def test_the_gemini_route_reads_the_answer_without_its_thoughts(monkeypatch) -> None:
    def gemini(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/models/g:generateContent")
        assert request.headers["x-goog-api-key"] == "k"
        parts = [{"text": "thinking", "thought": True}, {"text": "columns"}]
        return httpx.Response(200, json={"candidates": [{"content": {"parts": parts}}]})

    judge = Judge("gemini", "g", "https://relay/v1beta", "k")
    assert _consult(judge, gemini, monkeypatch) == "columns"


def test_only_png_and_jpeg_are_sent() -> None:
    assert mime_type(_png()) == "image/png"
    with pytest.raises(ValueError, match="PNG or JPEG"):
        mime_type(b"GIF89a")
