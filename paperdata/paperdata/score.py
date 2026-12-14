"""A first sort of the figures, to make reviewing thousands of them possible.

This is a placeholder for the vision-model annotation that follows: caption
wording and the figure's place in the paper are weak evidence, but enough to
put the likely overview figures first. The labels reuse the figure task's
vocabulary (``structure``, ``topic``) so a later export needs no conversion.
"""

from __future__ import annotations

from dataclasses import dataclass

#: Caption phrases that name a method overview rather than a detail.
OVERVIEW = (
    "overview",
    "framework",
    "pipeline",
    "architecture",
    "workflow",
    "illustration of",
    "our method",
    "our approach",
    "overall",
    "schematic",
    "high-level",
    "conceptual",
)
#: Phrases that mark a figure as something else.
NOT_OVERVIEW = ("ablation", "hyperparameter", "runtime", "wall-clock", "throughput")

TOPICS = {
    "vision_perception": (
        "image",
        "video",
        "visual",
        "segmentation",
        "detection",
        "3d",
        "point cloud",
        "diffusion",
        "vision",
        "camera",
        "scene",
        "render",
    ),
    "agent_reasoning": (
        "agent",
        "reasoning",
        "llm",
        "language model",
        "prompt",
        "planning",
        "tool",
        "multi-agent",
        "chain-of-thought",
        "rlhf",
        "alignment",
    ),
    "generative_learning": (
        "generative",
        "diffusion",
        "flow",
        "gan",
        "vae",
        "sampling",
        "denoising",
        "autoregressive",
        "token",
        "language model",
    ),
    "science_applications": (
        "protein",
        "molecule",
        "genome",
        "climate",
        "physics",
        "biology",
        "medical",
        "drug",
        "material",
        "weather",
        "astro",
        "chemistry",
    ),
}

STRUCTURES = {
    "pipeline_with_inset": ("pipeline", "inset", "zoom", "detailed view", "close-up"),
    "stage_panels": ("stage", "panels", "stages", "phase"),
    "stacked_rows": ("rows", "stacked", "layers", "column"),
}


@dataclass
class Guess:
    score: int
    labels: list[str]
    structure: str
    topic: str


def guess(number: int, caption: str, title: str, width: int, height: int) -> Guess:
    """Rank one figure; higher means more likely a method overview."""
    text = f"{caption} {title}".lower()
    score, labels = 0, []
    if any(key in text for key in OVERVIEW):
        score += 3
        labels.append("overview-caption")
    if any(key in text for key in NOT_OVERVIEW):
        score -= 4
        labels.append("not-overview")
    if number <= 2:
        score += 2
        labels.append("early-figure")
    if len(caption) >= 120:
        score += 1
        labels.append("rich-caption")
    if width and height and 0.9 <= width / height <= 4.0:
        score += 1
    if width * height >= 900_000:
        score += 1
        labels.append("high-resolution")

    topic = "unknown"
    best = 0
    for name, keys in TOPICS.items():
        hits = sum(1 for key in keys if key in text)
        if hits > best:
            topic, best = name, hits

    structure = "unknown"
    for name, keys in STRUCTURES.items():
        if any(key in caption.lower() for key in keys):
            structure = name
            break
    return Guess(score=score, labels=labels, structure=structure, topic=topic)
