"""Which bench figures a reconstruction study runs on (``docs/edit.md``)."""

from __future__ import annotations

import random
from pathlib import Path

from figo.utils.config import home_dir
from figo.utils.io import read_json

#: The benches, by the prefix of their items' names.
BENCHES = {
    "paperbanana": Path("devset") / "paperbanana",
    "figurebench": Path("devset") / "figurebench",
}


def image_of(item_id: str) -> Path:
    """The original figure of ``item_id``.

    Raises:
        ValueError: If the bench or the id is unknown.
    """
    bench, _, name = item_id.partition("/")
    if bench not in BENCHES:
        raise ValueError(
            f"{item_id!r}: name items <bench>/<id>, bench one of {sorted(BENCHES)}"
        )
    root = home_dir() / BENCHES[bench]
    meta = {m["id"]: m for m in read_json(root / "test_meta.json")}
    if name not in meta:
        raise ValueError(f"{name!r} is not in {bench}'s test split")
    # PaperBanana's metadata names the figure by its paper (images/<title>.jpg),
    # but the checkout keeps it as gt/<id>.<ext>; FigureBench's names gt/ already.
    given = root / meta[name]["path_to_gt_image"]
    kept = sorted((root / "gt").glob(f"{name}.*"))
    if given.is_file():
        return given
    if kept:
        return kept[0]
    raise ValueError(f"{item_id}: no figure at {given} or {root / 'gt'}/{name}.*")


def sample(per_bench: int, seed: int = 0) -> list[str]:
    """``per_bench`` items of each bench: PaperBanana's spread over its topics,
    FigureBench's at random; the same seed gives the same items."""
    rng = random.Random(seed)
    items = []
    paperbanana = read_json(home_dir() / BENCHES["paperbanana"] / "test_meta.json")
    topics: dict[str, list[str]] = {}
    for m in paperbanana:
        topics.setdefault(m["category"], []).append(m["id"])
    for ids in topics.values():
        rng.shuffle(ids)
    # Round-robin over the topics, so each holds about a quarter.
    queues = [topics[t] for t in sorted(topics)]
    while len(items) < per_bench and any(queues):
        for queue in queues:
            if queue and len(items) < per_bench:
                items.append(f"paperbanana/{queue.pop()}")
    figurebench = [
        m["id"]
        for m in read_json(home_dir() / BENCHES["figurebench"] / "test_meta.json")
    ]
    items += [f"figurebench/{i}" for i in rng.sample(figurebench, per_bench)]
    return items
