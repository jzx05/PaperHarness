"""The labels exemplars are filed under: a topic and a structure.

**Topics** are PaperBanana-Bench's four categories for now, which its data
already carries, so importing it needs no topic labeling. A finer set of 17,
unifying the tracks of the CCF-A AI conferences, is drafted in
``research/ccf_a_tracks_2026-11.md``; it replaces these once retrieval by
topic shows it pays off.

**Structures** say how a figure is composed. PaperBanana found that matching
a figure's visual structure helps more than matching its topic, so retrieval
ranks by structure within a topic (:mod:`paperharness.library.search`).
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
    "pipeline", "multi_panel", "pipeline_with_inset", "encoder_decoder", "loop",
    "comparison", "hierarchy", "graph", "other",
]  # fmt: skip

#: Topic id -> Chinese name: PaperBanana-Bench's categories.
TOPICS = {
    "agent_reasoning": "智能体与推理",
    "vision_perception": "视觉感知",
    "generative_learning": "生成与学习",
    "science_applications": "科学应用",
}

#: Structure id -> what the composition looks like, as the labeler and the
#: agent read it.
STRUCTURES = {
    "pipeline": "one flow of stages in a row or column",
    "multi_panel": "separate panels per stage or part, side by side",
    "pipeline_with_inset": "a main flow plus a zoom-in inset of one module",
    "encoder_decoder": "an encoder, a latent or bottleneck, and a decoder",
    "loop": "a cycle: feedback, iteration, an agent and its environment",
    "comparison": "two or more methods side by side (ours versus prior)",
    "hierarchy": "levels or a tree: coarse to fine, a taxonomy",
    "graph": "nodes and edges in a network rather than a flow",
    "other": "none of the above",
}

# The types and the tables name the same ids.
assert set(get_args(Topic)) == set(TOPICS) and set(get_args(Structure)) == set(
    STRUCTURES
)
