"""The APIs Figo speaks are named once: the image models and the vision judge
accept the same ones, and reject any other with the same message."""

from __future__ import annotations

from typing import get_args

import pytest

from figo import imagegen, judge
from figo.utils.apis import APIS, Api


def test_the_apis_are_defined_once() -> None:
    assert imagegen.Api is Api and judge.Api is Api
    assert APIS == get_args(Api) == ("openai", "gemini")


def test_an_image_model_with_an_unknown_api_is_rejected() -> None:
    entry = {"api": "anthropic", "model": "m", "base_url": "https://x"}
    with pytest.raises(ValueError, match="api must be one of openai, gemini"):
        imagegen.parse_model(entry, 0, {})


def test_a_judge_with_an_unknown_api_is_rejected() -> None:
    config = {"judges": [{"api": "anthropic", "model": "m", "base_url": "https://x"}]}
    with pytest.raises(ValueError, match="api must be one of openai, gemini"):
        judge.Judge.from_config(config=config)
