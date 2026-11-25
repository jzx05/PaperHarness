"""The poster spec and the gate's check of card fragments against it."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from figo.poster.gate import spec_findings
from figo.poster.spec import load_spec

SPEC = {
    "sections": [
        {
            "id": "results",
            "claims": [
                {
                    "id": "acc",
                    "text": "Best top-1 among spiking ResNets",
                    "numbers": ["73.2%"],
                },
                {"id": "mem", "text": "7x less memory", "numbers": ["85.7"]},
            ],
            "figures": ["fig3.png"],
            "words": [10, 30],
            "bullets_max": 2,
        },
        {"id": "takeaway", "claims": [], "figures": [], "words": [8, 40]},
    ]
}


def _spec(tmp_path: Path, data: dict = SPEC):
    path = tmp_path / "poster_spec.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return load_spec(path)


def test_a_card_that_says_what_was_agreed_passes(tmp_path: Path) -> None:
    cards = {
        "results": '<ul><li data-spec-id="acc">T-RevSNN reaches <b>73.2%</b> top-1,'
        " the best spiking ResNet.</li>"
        '<li data-spec-id="mem">It trains with 85.7 MB per image.</li></ul>'
        '<figure><img src="figures/fig3.png"></figure>',
        "takeaway": "<p>Keep temporal dynamics only at the few key neurons.</p>",
    }
    assert spec_findings(_spec(tmp_path), cards) == []


def test_missing_claims_numbers_figures_and_words_are_named(tmp_path: Path) -> None:
    cards = {
        "results": '<ul><li data-spec-id="acc">T-RevSNN is the most accurate.</li>'
        "<li>a</li><li>b</li></ul>"
        '<p data-spec-id="speed">Twice as fast.</p>',
        "takeaway": "<p>Keep key neurons.</p>",
    }
    findings = spec_findings(_spec(tmp_path), cards)
    assert findings == [
        "card 'results' has 3 bullets; the spec allows 2",
        "card 'results''s claim 'acc' lacks 73.2% (the spec's numbers, verbatim)",
        "card 'results' does not make claim 'mem' (\"7x less memory\"): mark the "
        'element that makes it with data-spec-id="mem"',
        "card 'results' does not show figures/fig3.png, which the spec puts there",
        "card 'results' marks data-spec-id=\"speed\", which is not one of its claims "
        "(acc, mem)",
        "card 'takeaway' has 3 words; the spec asks for at least 8 (add 5)",
    ]


def test_too_many_words_are_counted_with_captions(tmp_path: Path) -> None:
    caption = " ".join(["word"] * 40)
    cards = {
        "results": '<p data-spec-id="acc">73.2%</p><p data-spec-id="mem">85.7</p>'
        f'<figure><img src="figures/fig3.png"><figcaption>{caption}</figcaption></figure>',
        "takeaway": "<p>one two three four five six seven eight</p>",
    }
    assert spec_findings(_spec(tmp_path), cards) == [
        "card 'results' has 42 words; the spec allows at most 30 (cut 12)"
    ]


def test_a_spec_with_a_repeated_id_is_rejected(tmp_path: Path) -> None:
    data = {
        "sections": [{"id": "a", "claims": [{"id": "a", "text": "x"}], "words": [0, 9]}]
    }
    with pytest.raises(ValueError, match="'a' appears twice"):
        _spec(tmp_path, data)
