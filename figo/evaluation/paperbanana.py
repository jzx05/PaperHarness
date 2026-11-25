"""PaperBanana-Bench's referenced comparison: a generated figure against the paper's own.

The protocol follows PaperBanana (``utils/eval_toolkits.py`` @ 9ceea03):

- Four dimensions, each asked separately with its official prompt
  (:mod:`figo.evaluation.paperbanana_prompts`). The paper's figure
  ("Human") comes first, the generated one ("Model") second.
- Faithfulness and conciseness also see the method section; readability and
  aesthetics see the caption only.
- Each answer names a winner: Model, Human, Both are good, or Both are bad.
- Overall: faithfulness and readability decide; conciseness and aesthetics
  break their tie (:func:`overall`).
- Scores: Model 100, Human 0, anything else 50, averaged over repeats.

Only the ``test`` split is judged; the library holds ``ref``
(:mod:`figo.library.importers`). The split is read from the pinned
dataset file, so the method text, caption, and figure are the published ones.
:func:`write_ideas` turns its items into the idea files a run starts from.
"""

from __future__ import annotations

import io
import re
import time
from collections.abc import Iterable, Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

import httpx

from figo.evaluation import paperbanana_prompts
from figo.evaluation.judge import TIMEOUT_S, Judge, mime_type
from figo.utils.hub import Pinned, hub_file
from figo.utils.io import write_text_atomic
from figo.utils.logging import get_logger

logger = get_logger("evaluation")

PAPERBANANA_TEST = Pinned(
    "dwzhu/PaperBananaBench",
    "2ac62aa3e9118d0ea8d169d00a8c3b0f05b9cb09",
    "data/diagram/test-00000-of-00001.parquet",
    "c69e7e6eba4659345bbc5ab015a870dcedc075e77b91cf9b5f440b34843439b4",
)
DIMENSIONS = ("faithfulness", "conciseness", "readability", "aesthetics")
PROMPTS = {
    d: getattr(paperbanana_prompts, f"DIAGRAM_REFERENCED_COMPARISON_{d.upper()}_SYSTEM_PROMPT")
    for d in DIMENSIONS
}  # fmt: skip
#: Dimensions whose question includes the method section.
WITH_METHOD = ("faithfulness", "conciseness")
WINNERS = ("Model", "Human", "Both are good", "Both are bad")
#: ``Tie`` is an overall result; ``Error`` marks a question never answered.
SCORES = {"Model": 100, "Human": 0, "Both are good": 50, "Both are bad": 50, "Tie": 50}
#: Tries per question: a malformed or failed answer is asked again.
ATTEMPTS = 5
#: Seconds before the n-th retry: BACKOFF_S * 2**(n-1). Relays answer bursts of
#: large image requests with transient 429s and 5xxs.
BACKOFF_S = 10.0
#: Questions in flight at once. Each waits on the network, so threads suffice.
PARALLEL = 8


class JudgeRefused(RuntimeError):
    """The judge's service refused a question for a reason retrying cannot fix."""


@dataclass(frozen=True)
class BenchItem:
    id: str
    content: str
    caption: str
    #: The paper's own figure.
    image: bytes


@dataclass(frozen=True)
class Comparison:
    """One image's verdicts against the paper's figure."""

    #: Per repeat: dimension (and ``overall``) -> winner, ``Tie``, or ``Error``.
    runs: list[dict[str, str]]
    #: Per dimension (and ``overall``): mean score over answered repeats.
    scores: dict[str, float | None]


def bench_items(
    ids: Iterable[str], transport: httpx.BaseTransport | None = None
) -> dict[str, BenchItem]:
    """The named test items.

    Raises:
        ValueError: If an id is not in the test split.
    """
    import pyarrow.parquet as pq

    wanted = set(ids)
    # Filtered while reading: the split is ~120 MB of images.
    table = pq.read_table(
        io.BytesIO(hub_file(PAPERBANANA_TEST, transport)),
        filters=[("id", "in", sorted(wanted))],
    )
    items = {
        row["id"]: BenchItem(row["id"], row["content"], row["visual_intent"], row["image"]["bytes"])
        for row in table.to_pylist()
        if row["id"] in wanted
    }  # fmt: skip
    if missing := sorted(wanted - set(items)):
        raise ValueError(f"not in PaperBanana-Bench's test split: {missing}")
    return items


#: A line holding only a picture link, with the blank line after it: the
#: split ships the method text without its pictures.
_PICTURE = re.compile(r"[ \t]*!\[[^\]]*\]\([^)]*\)[ \t]*\n(?:[ \t]*\n)?")


def idea_markdown(title: str, caption: str, content: str) -> str:
    """One test item as an idea: what the figure must convey, then the method."""
    method = _PICTURE.sub("", content).strip()
    return (
        f"# {title}\n\n## Figure caption (what the figure must convey)\n\n"
        f"{caption.strip()}\n\n## Method section\n\n{method}\n"
    )


def write_ideas(
    out: Path,
    ids: Iterable[str] | None = None,
    transport: httpx.BaseTransport | None = None,
) -> list[Path]:
    """Write ``<id>.md`` idea files for the named test items (all without ids).

    Raises:
        ValueError: If an id is not in the test split.
    """
    import pyarrow.parquet as pq

    columns = ["id", "method_section_title", "visual_intent", "content"]
    rows = pq.read_table(
        io.BytesIO(hub_file(PAPERBANANA_TEST, transport)), columns=columns
    ).to_pylist()
    wanted = set(ids) if ids else {row["id"] for row in rows}
    if missing := sorted(wanted - {row["id"] for row in rows}):
        raise ValueError(f"not in PaperBanana-Bench's test split: {missing}")
    written = []
    for row in rows:
        if row["id"] in wanted:
            path = out / f"{row['id']}.md"
            write_text_atomic(path, idea_markdown(row["method_section_title"], row["visual_intent"], row["content"]))  # fmt: skip
            written.append(path)
    return written


def compare(
    judge: Judge,
    item: BenchItem,
    images: Mapping[str, bytes],
    *,
    repeats: int = 3,
    transport: httpx.BaseTransport | None = None,
) -> dict[str, Comparison]:
    """Each image in ``images`` judged against ``item``'s figure, ``repeats`` times.

    Raises:
        ValueError: If an image is neither PNG nor JPEG, before any question.
        JudgeRefused: If the service refuses a question (no quota, a bad key).
    """
    for image in (item.image, *images.values()):
        mime_type(image)
    jobs = [(name, d, k) for name in images for d in DIMENSIONS for k in range(repeats)]
    with (
        httpx.Client(timeout=TIMEOUT_S, transport=transport) as client,
        ThreadPoolExecutor(PARALLEL) as pool,
    ):
        answers = pool.map(
            lambda job: _ask(judge, item, job[1], images[job[0]], client), jobs
        )
        verdicts = dict(zip(jobs, answers, strict=True))
    results = {}
    for name in images:
        runs = []
        for k in range(repeats):
            run = {d: verdicts[(name, d, k)] for d in DIMENSIONS}
            runs.append({**run, "overall": overall(run)})
        scores = {
            key: _mean([SCORES[r[key]] for r in runs if r[key] in SCORES])
            for key in (*DIMENSIONS, "overall")
        }
        results[name] = Comparison(runs, scores)
    return results


def record(
    judge: Judge,
    item: BenchItem,
    images: Mapping[str, Path],
    results: Mapping[str, Comparison],
    repeats: int,
) -> dict[str, object]:
    """The committed record of one comparison (``evaluations/<study>/<item>.<judge>.json``):
    the benchmark revision, the protocol, the judge's model and route (never its
    key), and every verdict."""
    return {
        "benchmark": f"{PAPERBANANA_TEST.dataset}@{PAPERBANANA_TEST.revision[:7]} test",
        "protocol": "PaperBanana referenced comparison, official prompts, original first",
        "judge": {"api": judge.api, "model": judge.model, "base_url": judge.base_url},
        "item": item.id,
        "repeats": repeats,
        "images": {name: str(path) for name, path in images.items()},
        "results": {name: asdict(c) for name, c in results.items()},
    }


def overall(run: Mapping[str, str]) -> str:
    """The overall winner by PaperBanana's tier rule.

    Faithfulness and readability form the first tier: a side wins if it wins
    one and the other does not go against it. Otherwise conciseness and
    aesthetics decide the same way, and failing that it is a tie.
    """
    if "Error" in run.values():
        return "Error"
    first = _tier(run["faithfulness"], run["readability"])
    if first in ("Model", "Human"):
        return first
    return _tier(run["conciseness"], run["aesthetics"])


def _tier(a: str, b: str) -> str:
    for side in ("Model", "Human"):
        # A side wins the tier if it wins one dimension and the other is even.
        if side in (a, b) and {a, b} <= {side, "Both are good", "Both are bad"}:
            return side
    return "Tie"


def _ask(
    judge: Judge, item: BenchItem, dimension: str, image: bytes, client: httpx.Client
) -> str:
    """The winner of one question, or ``Error`` after :data:`ATTEMPTS` tries."""
    text = f"Diagram Caption: {item.caption}\nHuman-Drawn Diagram (Human): "
    if dimension in WITH_METHOD:
        text = f"Methodology Section: {item.content}\n{text}"
    parts = [text, item.image, "\nModel-Generated Diagram (Model): ", image]
    for attempt in range(1, ATTEMPTS + 1):
        try:
            answer = judge.ask(PROMPTS[dimension], parts, client)
        except httpx.HTTPStatusError as exc:
            response = exc.response
            # Only a rate limit or a server fault passes; a refusal such as no
            # quota or a bad key would fail every question alike, so stop.
            if response.status_code != 429 and response.status_code < 500:
                raise JudgeRefused(
                    f"{judge.model} refused ({response.status_code}): {response.text[:300]}"
                ) from exc
            _retry(item, dimension, attempt, str(response.status_code))
            continue
        except (httpx.TransportError, KeyError, IndexError, ValueError) as exc:
            # No answer in the response, or a body that is not JSON.
            _retry(item, dimension, attempt, type(exc).__name__)
            continue
        # The answer ends with a JSON object; its reasoning may quote "winner" earlier.
        found = re.findall(r'"winner"\s*:\s*"([^"]+)"', answer)
        if found and found[-1] in WINNERS:
            return found[-1]
        logger.warning(
            "%s %s try %d: no verdict in the answer", item.id, dimension, attempt
        )
    return "Error"


def _retry(item: BenchItem, dimension: str, attempt: int, why: str) -> None:
    """Log a failed try and wait before the next one."""
    logger.warning("%s %s try %d: %s", item.id, dimension, attempt, why)
    if attempt < ATTEMPTS:
        time.sleep(BACKOFF_S * 2 ** (attempt - 1))


def _mean(values: list[int]) -> float | None:
    return round(sum(values) / len(values), 1) if values else None
