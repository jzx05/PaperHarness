"""Judging figures against PaperBanana-Bench originals: protocol, routes, and data."""

from __future__ import annotations

import base64
import hashlib
import io
import json
import threading

import httpx
import pytest
from PIL import Image

from figo.evaluation import paperbanana
from figo.evaluation.judge import Judge
from figo.evaluation.paperbanana import BenchItem, compare, idea_markdown, overall


def _png(width: int) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (width, 50), "white").save(buffer, format="PNG")
    return buffer.getvalue()


ITEM = BenchItem("test_1", "We denoise.", "Figure 2: the pipeline", _png(300))
OURS = _png(200)
JUDGE = Judge("openai", "judge-m", "https://relay/v1", "k")


@pytest.fixture(autouse=True)
def _no_backoff(monkeypatch) -> None:
    monkeypatch.setattr(paperbanana, "BACKOFF_S", 0.0)


@pytest.mark.parametrize(
    ("run", "expected"),
    [
        ({"faithfulness": "Model", "readability": "Both are good"}, "Model"),
        ({"faithfulness": "Model", "readability": "Human"}, "Tie"),
        ({"faithfulness": "Both are bad", "readability": "Both are good",
          "conciseness": "Human", "aesthetics": "Human"}, "Human"),
        ({"faithfulness": "Both are bad", "readability": "Both are good",
          "conciseness": "Model", "aesthetics": "Human"}, "Tie"),
        ({"faithfulness": "Error", "readability": "Model"}, "Error"),
    ],
)  # fmt: skip
def test_the_overall_winner_follows_the_tier_rule(run, expected) -> None:
    full = {"conciseness": "Both are good", "aesthetics": "Both are good", **run}
    assert overall(full) == expected


def test_each_dimension_is_asked_with_the_original_first_and_scored() -> None:
    asked: list[dict] = []
    winners = {"FAITHFULNESS": "Model", "READABILITY": "Both are good",
               "CONCISENESS": "Human", "AESTHETICS": "Human"}  # fmt: skip
    malformed = {"aesthetics": 1}  # one answer without a verdict, asked again
    lock = threading.Lock()  # the questions run in parallel

    def relay(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        system = body["messages"][0]["content"]
        dimension = next(d for d in winners if f"**{d.title()}**" in system)
        with lock:
            asked.append(body)
            retry = dimension == "AESTHETICS" and malformed["aesthetics"] > 0
            malformed["aesthetics"] -= retry
        if retry:
            return httpx.Response(
                200, json={"choices": [{"message": {"content": "hmm"}}]}
            )
        answer = f'I compared them, "winner": "Human" was tempting.\n{{"winner": "{winners[dimension]}"}}'
        return httpx.Response(200, json={"choices": [{"message": {"content": answer}}]})

    results = compare(JUDGE, ITEM, {"ours": OURS}, repeats=2,
                      transport=httpx.MockTransport(relay))  # fmt: skip
    assert len(asked) == 4 * 2 + 1
    first = asked[0]["messages"][1]["content"]  # any question: all show both
    # The paper's figure comes before the generated one, both sent unchanged.
    urls = [p["image_url"]["url"] for p in first if p["type"] == "image_url"]
    assert urls == [f"data:image/png;base64,{base64.b64encode(png).decode()}"
                    for png in (ITEM.image, OURS)]  # fmt: skip
    with_method = [b for b in asked if "Methodology Section: We denoise." in
                   b["messages"][1]["content"][0]["text"]]  # fmt: skip
    assert len(with_method) == 2 * 2  # faithfulness and conciseness only
    ours = results["ours"]
    assert ours.runs[0]["overall"] == "Model"  # faithfulness won, readability even
    assert ours.scores == {"faithfulness": 100, "conciseness": 0, "readability": 50,
                           "aesthetics": 0, "overall": 100}  # fmt: skip


def test_the_gemini_route_reads_the_answer_without_its_thoughts() -> None:
    def gemini(request: httpx.Request) -> httpx.Response:
        assert request.url.path.endswith("/models/g:generateContent")
        assert request.headers["x-goog-api-key"] == "k"
        body = json.loads(request.content)
        assert body["systemInstruction"]["parts"][0]["text"].startswith("\n# Role")
        parts = [{"text": '{"winner": "Model"}', "thought": True},
                 {"text": '{"winner": "Both are bad"}'}]  # fmt: skip
        return httpx.Response(200, json={"candidates": [{"content": {"parts": parts}}]})

    judge = Judge("gemini", "g", "https://relay/v1beta", "k")
    result = compare(judge, ITEM, {"x": _png(100)}, repeats=1,
                     transport=httpx.MockTransport(gemini))["x"]  # fmt: skip
    assert set(result.runs[0].values()) == {"Both are bad", "Tie"}


def test_an_image_the_judge_cannot_take_stops_before_any_question() -> None:
    never = httpx.MockTransport(lambda request: pytest.fail("asked"))
    with pytest.raises(ValueError, match="PNG or JPEG"):
        compare(JUDGE, ITEM, {"x": b"GIF89a"}, transport=never)


def test_a_refusal_stops_the_evaluation_at_once() -> None:
    no_quota = httpx.MockTransport(
        lambda request: httpx.Response(
            403, json={"error": {"code": "insufficient_user_quota"}}
        )
    )
    with pytest.raises(paperbanana.JudgeRefused, match=r"403.*insufficient_user_quota"):
        compare(JUDGE, ITEM, {"x": _png(100)}, repeats=1, transport=no_quota)


def test_a_question_never_answered_counts_as_an_error_not_a_score() -> None:
    calls = []

    def down(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(503)

    result = compare(JUDGE, ITEM, {"x": _png(100)}, repeats=1,
                     transport=httpx.MockTransport(down))["x"]  # fmt: skip
    assert len(calls) == 4 * paperbanana.ATTEMPTS  # each question tried in full
    assert result.runs[0]["overall"] == "Error"
    assert result.scores["overall"] is None


def test_the_judge_comes_from_the_config() -> None:
    config = {"eval": {"judges": [
        {"api": "openai", "base_url": "https://a/v1/", "model": "first", "api_key": "k1"},
        {"api": "gemini", "base_url": "https://b", "model": "second", "key_env": "JUDGE_KEY"},
    ]}}  # fmt: skip
    first = Judge.from_config(config=config, environ={})
    assert (first.model, first.base_url) == ("first", "https://a/v1")
    assert "k1" not in repr(first)
    assert Judge.from_config("second", config, {"JUDGE_KEY": "k2"}).api_key == "k2"
    with pytest.raises(ValueError, match="no key"):
        Judge.from_config("second", config, {})
    with pytest.raises(ValueError, match="no judge configured"):
        Judge.from_config(config={}, environ={})


def test_bench_items_come_from_the_pinned_test_split(monkeypatch) -> None:
    pa = pytest.importorskip("pyarrow")
    import pyarrow.parquet as pq

    rows = [{"id": f"test_{n}", "content": f"method {n}", "visual_intent": f"Figure {n}",
             "image": {"bytes": _png(10 + n), "path": "x.jpg"}} for n in range(3)]  # fmt: skip
    buffer = io.BytesIO()
    pq.write_table(pa.Table.from_pylist(rows), buffer)
    data = buffer.getvalue()
    monkeypatch.setattr(paperbanana, "PAPERBANANA_TEST",
                        paperbanana.PAPERBANANA_TEST._replace(sha256=hashlib.sha256(data).hexdigest()))  # fmt: skip
    hub = httpx.MockTransport(lambda request: httpx.Response(200, content=data))
    items = paperbanana.bench_items(["test_2"], transport=hub)
    assert (
        items["test_2"].caption == "Figure 2" and items["test_2"].content == "method 2"
    )
    with pytest.raises(ValueError, match="test_9"):
        paperbanana.bench_items(["test_9"], transport=hub)


def test_an_idea_keeps_the_method_without_its_picture_links() -> None:
    content = "We denoise.\n\n![](images/a.jpg)  \n\n# 3.1 Encoder\nIt encodes.\n"
    idea = idea_markdown("3 Method", "Figure 2: the pipeline. ", content)
    assert idea == (
        "# 3 Method\n\n## Figure caption (what the figure must convey)\n\n"
        "Figure 2: the pipeline.\n\n## Method section\n\n"
        "We denoise.\n\n# 3.1 Encoder\nIt encodes.\n"
    )
