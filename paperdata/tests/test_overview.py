"""The overview filter: what it keeps, and the reason it gives for what it drops."""

from __future__ import annotations

import pytest
from paperdata.overview import judge

KEPT = [
    "Overview of the proposed Janus-LoRA framework in continual learning.",
    "The overall framework of CalMRL. Observed unimodal content is first encoded.",
    "The pipeline architecture. Phase 1 extracts structured data from commits.",
    "DFlash Inference Design. Hidden context features are fused and injected.",
    "Illustration of PAC labeling. The procedure estimates an uncertainty threshold.",
]
DROPPED = [
    ("GM2", "too short"),
    ("", "too short"),
    ("Ablation study on the number of layers in the framework.", "evidence"),
    ("Average test AUC for the proposed method on all datasets.", "evidence"),
    (
        "Overview of the constructed DIR benchmark for MLLMs and its splits.",
        "something else",
    ),
    ("Examples of images and their captions from the collected data.", "does not say"),
]


@pytest.mark.parametrize("caption", KEPT)
def test_a_caption_that_names_the_method_is_kept(caption: str) -> None:
    verdict = judge(caption, 1600, 800)
    assert verdict.keep, verdict.reason


@pytest.mark.parametrize(("caption", "why"), DROPPED)
def test_an_unclear_or_evidence_caption_is_dropped_with_a_reason(
    caption: str, why: str
) -> None:
    verdict = judge(caption, 1600, 800)
    assert not verdict.keep and why in verdict.reason


def test_the_image_shape_can_drop_a_good_caption() -> None:
    caption = "Overview of the proposed framework and its three components."
    assert not judge(caption, 100, 80).keep  # too small
    assert not judge(caption, 3000, 300).keep  # a strip, not a diagram
    assert judge(caption, 0, 0).keep  # size unknown: the caption decides
