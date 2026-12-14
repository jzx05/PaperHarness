"""Which figures are method overviews, decided from the caption and the image shape.

The pipeline keeps a figure only when its caption plainly says it shows the
method: a framework, pipeline, architecture or workflow, or an overview of the
approach. A caption that is empty, a fragment (``GM2``, ``$h_1(x)$``), or about
results, ablations, examples or distributions is dropped, not guessed at: an
unclear caption is a reason to leave the figure out, and the reviewer sees only
figures the pipeline can defend.

The rules are deliberately plain words, so a reviewer can read why a figure
was kept or dropped from the ``reason`` the verdict carries.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

#: A caption shorter than this cannot say what a figure shows.
MIN_CAPTION_CHARS = 30
#: Figures thinner than this, or smaller on a side, are plots or crops, not diagrams.
MIN_SIDE = 150
MIN_RATIO, MAX_RATIO = 0.7, 5.0

#: The caption names the method itself; these keep a figure unless a hard block applies.
STRONG = re.compile(
    r"\b(framework|pipeline|architecture|workflow|schematic|inference design|"
    r"proposed (method|approach|model|algorithm|system)|method overview|"
    r"overall (design|structure|procedure|process))\b",
    re.IGNORECASE,
)
#: Weaker cues; they keep a figure only when no block of any kind applies.
WEAK = re.compile(
    r"\b(overview of|illustration of|illustrates|depicts|diagram of)\b", re.IGNORECASE
)
#: The figure is about evidence, not the method: always dropped.
HARD_BLOCK = re.compile(
    r"\b(ablation|results?|accuracy|performance|speedup|runtime|wall-clock|throughput|"
    r"auc|auroc|f1|mae|rmse|loss|average|mean|error|score|"
    r"learning curves?|p-values?|histogram|box plot|heatmap|scatter|word clouds?|"
    r"qualitative|more examples|screenshot|system prompt|configuration|simulations?|we show)\b",
    re.IGNORECASE,
)
#: Subjects that make a bare "overview" a data or benchmark figure, not a method.
SOFT_BLOCK = re.compile(
    r"\b(dataset|benchmark|distribution|comparison|compared?|versus|vs\.?|example)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Verdict:
    keep: bool
    reason: str


def judge(caption: str, width: float, height: float) -> Verdict:
    """Whether a figure is a method overview, and the plain reason why."""
    text = " ".join(caption.split())
    if len(text) < MIN_CAPTION_CHARS:
        return Verdict(
            False, "caption missing or too short to say what the figure shows"
        )
    if width and height:
        if min(width, height) < MIN_SIDE:
            return Verdict(False, "image too small to be a diagram")
        ratio = width / height
        if not MIN_RATIO <= ratio <= MAX_RATIO:
            return Verdict(False, f"aspect ratio {ratio:.2f} is not a diagram's")
    if found := HARD_BLOCK.search(text):
        return Verdict(False, f"caption is about evidence ({found.group(0).lower()})")
    if found := STRONG.search(text):
        return Verdict(True, f"caption names the method ({found.group(0).lower()})")
    if found := WEAK.search(text):
        if blocked := SOFT_BLOCK.search(text):
            return Verdict(
                False, f"overview of something else ({blocked.group(0).lower()})"
            )
        return Verdict(True, f"caption says overview ({found.group(0).lower()})")
    return Verdict(False, "caption does not say the figure shows the method")
