"""The labels exemplars are filed under: a topic and a structure.

**Topics** are PaperBanana-Bench's four categories for now, which its data
already carries, so importing it needs no topic labeling. A finer set of 17,
unifying the tracks of the CCF-A AI conferences, is drafted in
``research/ccf_a_tracks_2026-11.md``; it replaces these once retrieval by
topic shows it pays off.

**Structures** say how a figure is composed. PaperBanana found that matching
a figure's visual structure helps more than matching its topic, so retrieval
ranks by structure within a topic (:mod:`paperharness.library.search`). The
ids come from a study of PaperBanana's 298 reference figures
(``research/ref_layouts_2026-11.md``); the first four, which compose 82% of
them, are the layout directions a blueprint is drawn in (the
``image-prompt`` skill), so a direction's exemplars are searched by its id.
"""

from __future__ import annotations

from typing import Literal, get_args

#: Topic and structure ids as types: a tool taking one publishes its choices
#: in its schema (an enum), so an agent never guesses a name.
Topic = Literal[
    "agent_reasoning",
    "vision_perception",
    "generative_learning",
    "science_applications",
]
Structure = Literal[
    "stage_panels", "stacked_rows", "pipeline_with_inset", "method_shaped",
    "linear_pipeline", "comparison", "hierarchy", "other",
]  # fmt: skip

#: Topic id -> Chinese name: PaperBanana-Bench's categories.
TOPICS = {
    "agent_reasoning": "智能体与推理",
    "vision_perception": "视觉感知",
    "generative_learning": "生成与学习",
    "science_applications": "科学应用",
}

#: Structure id -> what the composition looks like, as the labeler and the
#: agent read it. Shares of the reference figures in brackets.
STRUCTURES = {
    "stage_panels": "side-by-side framed panels, one per stage or part, read in order (28%)",
    "stacked_rows": "horizontal bands stacked top to bottom, e.g. training above inference (26%)",
    "pipeline_with_inset": "a main flow plus a zoomed-in breakout of one module (14%)",
    "method_shaped": "drawn in the method's own shape: a closed loop, parallel branches that fork or merge, or a hub with spokes (16%)",
    "linear_pipeline": "one row of stages without panels or an inset (5%)",
    "comparison": "prior methods and ours, or conditions, side by side (9%)",
    "hierarchy": "levels or a tree, coarse to fine (2%)",
    "other": "none of the above",
}


# The types and the tables name the same ids.
assert set(get_args(Topic)) == set(TOPICS) and set(get_args(Structure)) == set(
    STRUCTURES
)
