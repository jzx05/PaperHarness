"""Measuring the library search (``docs/retrieval.md``).

Every registered retriever (:data:`RETRIEVERS`) is measured the same way, so
a new one is compared with the old on the same footing:

* **structure precision**: of the top :data:`TOP` for each query, the share
  of the structure the query asks for. Automatic.
* **topic precision**: leave one out. A sample of library figures each
  queries with its own caption and method text, without naming its topic;
  the share of the top :data:`SET` that share its primary topic. Automatic.
* **usable precision**: of the top :data:`TOP`, the share you marked usable
  as a style reference for the query. Your labels are pooled: a figure is
  labeled once per query, whichever retriever found it, and the sheets
  never say which one did, so the labels stay blind and serve every
  retriever to come.

The queries are the ones agents really sent (``queries.json``, from the
style sessions' traces). Everything lives in
``<home>/evaluations/retrieval/``: the queries, ``labels.json``, and, while
labels are wanted, ``pending.json``, ``sheets/<query>.png``, and
``answers.md``.
"""

from __future__ import annotations

import random
import re
from collections.abc import Callable
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any

from figo.library import look
from figo.library.search import contact_sheet, search
from figo.library.store import Exemplar, Library
from figo.utils.config import home_dir
from figo.utils.io import (
    read_json,
    write_bytes_atomic,
    write_json_atomic,
    write_text_atomic,
)

#: Results judged per query: one contact sheet of the search, as an agent sees it.
TOP = 12
#: Results judged per figure in the topic measure: one set of exemplars.
SET = 6
#: Figures that query in the topic measure, drawn once with a fixed seed: the
#: whole library would take minutes per retriever.
SAMPLE = 100


@dataclass(frozen=True)
class Query:
    id: str
    #: The structure asked for, as ``find_exemplars`` takes it.
    structure: str
    #: What the agent searched with: the figure and the look it wants.
    text: str
    topic: str | None = None
    #: Ids of the query's own paper's figures, which never count.
    exclude: tuple[str, ...] = field(default=())


#: ``(library, query, limit) -> ranked figures``.
Retriever = Callable[[Library, Query, int], list[Exemplar]]


def _bm25(library: Library, query: Query, limit: int) -> list[Exemplar]:
    """Today's search (:func:`figo.library.search.search`)."""
    return search(
        library, query.text, topic=query.topic, structure=query.structure, limit=limit
    )


def _bm25_liked(library: Library, query: Query, limit: int) -> list[Exemplar]:
    """What ``find_exemplars`` runs: the text ranking fused with the palettes of
    the pictures the user likes (``preferences/liked/``)."""
    return search(library, query.text, topic=query.topic, structure=query.structure,
                  liked=look.liked_palettes(), limit=limit)  # fmt: skip


RETRIEVERS: dict[str, Retriever] = {"bm25": _bm25, "bm25+liked": _bm25_liked}


def folder() -> Path:
    return home_dir() / "evaluations" / "retrieval"


def load_queries(root: Path) -> list[Query]:
    """``queries.json``; a query may also say where it came from (``source``)."""
    known = {f.name for f in fields(Query)}
    return [
        Query(
            **{k: v for k, v in q.items() if k in known}
            | {"exclude": tuple(q.get("exclude", ()))}
        )
        for q in read_json(root / "queries.json")
    ]


def ranked(library: Library, retriever: Retriever, query: Query, k: int) -> list[str]:
    """The top ``k`` ids, without the query's own paper."""
    found = retriever(library, query, k + len(query.exclude))
    return [e.id for e in found if e.id not in query.exclude][:k]


# ---------------------------------------------------------------------------
# Measures
# ---------------------------------------------------------------------------


def structure_precision(
    library: Library, retriever: Retriever, queries: list[Query]
) -> float:
    shares = [
        _share(
            [library.get(i).structure == q.structure for i in ranked(library, retriever, q, TOP)]
        )
        for q in queries
    ]  # fmt: skip
    return _mean(shares)


def topic_precision(library: Library, retriever: Retriever) -> float:
    pool = [e for e in library.usable() if e.topics]
    sample = random.Random(0).sample(pool, min(SAMPLE, len(pool)))
    shares = []
    for figure in sample:
        query = Query(figure.id, figure.structure, f"{figure.caption} {figure.text}",
                      exclude=(figure.id,))  # fmt: skip
        found = ranked(library, retriever, query, SET)
        shares.append(
            _share([figure.topic in library.get(i).topics[:1] for i in found])
        )
    return _mean(shares)


def usable_precision(
    library: Library, retriever: Retriever, queries: list[Query], labels: dict
) -> tuple[float | None, int]:
    """The share labeled usable, and how many results still lack a label;
    ``None`` until every result has one."""
    marks, unlabeled = [], 0
    for q in queries:
        given = labels.get(q.id, {})
        for i in ranked(library, retriever, q, TOP):
            if i in given:
                marks.append(given[i])
            else:
                unlabeled += 1
    return (None if unlabeled else _share(marks)), unlabeled


def report(library: Library, root: Path) -> list[dict[str, Any]]:
    """One row per retriever, with its three measures."""
    queries = load_queries(root)
    labels = _labels(root)
    rows = []
    for name, retriever in RETRIEVERS.items():
        usable, unlabeled = usable_precision(library, retriever, queries, labels)
        rows.append({
            "retriever": name,
            "structure": round(structure_precision(library, retriever, queries), 3),
            "topic": round(topic_precision(library, retriever), 3),
            "usable": None if usable is None else round(usable, 3),
            "unlabeled": unlabeled,
        })  # fmt: skip
    return rows


# ---------------------------------------------------------------------------
# Labels
# ---------------------------------------------------------------------------

ANSWERS_HEAD = """# Usable figures

Each query's sheet (`sheets/<query>.png`) numbers the figures the searches
found. After each query, list the numbers you would keep as a style
reference for it, e.g. `- q03: 2 5 7`, or `-` for none. A line left empty
stays to be labeled. Then run `figo library eval` again.
"""


def write_sheets(library: Library, root: Path) -> int:
    """Pool every retriever's unlabeled results, shuffled so no sheet says
    which retriever found what; returns how many figures await a label."""
    labels = _labels(root)
    pending: dict[str, list[str]] = {}
    for q in load_queries(root):
        found = {
            i for r in RETRIEVERS.values() for i in ranked(library, r, q, TOP)
        } - set(labels.get(q.id, {}))
        if found:
            order = sorted(found)
            random.Random(q.id).shuffle(order)
            pending[q.id] = order
    sheets = root / "sheets"
    for old in sheets.glob("*.png") if sheets.is_dir() else ():
        old.unlink()
    if not pending:
        # Everything is labeled: nothing is left to answer.
        for done in ("pending.json", "answers.md"):
            (root / done).unlink(missing_ok=True)
        if sheets.is_dir():
            sheets.rmdir()
        return 0
    queries = {q.id: q for q in load_queries(root)}
    lines = [ANSWERS_HEAD]
    for qid, ids in pending.items():
        write_bytes_atomic(
            sheets / f"{qid}.png", contact_sheet(library, [library.get(i) for i in ids])
        )
        q = queries[qid]
        lines += [f"\n`{q.structure}`: {q.text}\n", f"- {qid}: "]
    write_json_atomic(root / "pending.json", pending)
    write_text_atomic(root / "answers.md", "\n".join(lines) + "\n")
    return sum(map(len, pending.values()))


def ingest(root: Path) -> int:
    """Merge the answered lines of ``answers.md`` into ``labels.json``;
    returns how many figures were labeled."""
    path = root / "pending.json"
    if not path.is_file():
        return 0
    pending = read_json(path)
    text = (root / "answers.md").read_text(encoding="utf-8")
    labels, done = _labels(root), 0
    for qid, answer in re.findall(r"^- (\S+): *(.*)$", text, flags=re.MULTILINE):
        answer = answer.strip()
        if qid not in pending or not answer:
            continue
        kept = {int(n) for n in re.findall(r"\d+", answer)}
        ids = pending[qid]
        if bad := sorted(n for n in kept if not 1 <= n <= len(ids)):
            raise ValueError(f"{qid}: no figure numbered {bad} on its sheet")
        given = labels.setdefault(qid, {})
        for number, exemplar_id in enumerate(ids, 1):
            given[exemplar_id] = number in kept
        done += len(ids)
    write_json_atomic(root / "labels.json", labels)
    return done


def _labels(root: Path) -> dict[str, dict[str, bool]]:
    path = root / "labels.json"
    return read_json(path) if path.is_file() else {}


def _share(marks: list[bool]) -> float:
    return sum(marks) / len(marks) if marks else 0.0


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0
